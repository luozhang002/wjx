"use client";

import { useCallback, useEffect, useMemo, useState, type ReactNode } from "react";
import {
  API_CATALOG,
  buildRequestBody,
  missingRequiredFields,
  toDocsUrl,
  type ApiSpec,
} from "@/lib/api-catalog";
import { signGatewayHeaders } from "@/lib/gateway/browser-sign";

type ConfigStatus = {
  appIdConfigured: boolean;
  appSecretConfigured: boolean;
  defaults: {
    sid: string;
    sellerId: string;
    marketplaceId: string;
  };
  tokenCached: boolean;
  tokenExpiresAt?: number | null;
  docUrl: string;
};

type ApiResult = {
  ok?: boolean;
  error?: string;
  data?: unknown;
  result?: {
    ok: boolean;
    status: number;
    url: string;
    method: string;
    query: Record<string, string>;
    body: Record<string, unknown> | null;
    data: unknown;
  };
};

function pretty(value: unknown): string {
  if (typeof value === "string") return value;
  return JSON.stringify(value, null, 2);
}

const GATEWAY_KEY_STORAGE = "ads.gateway.apiKey";

function responseCode(result: ApiResult | undefined): string | null {
  if (!result) return null;
  if (typeof result === "object" && "code" in result && result.code != null) {
    return String(result.code);
  }
  const payload = result.result?.data ?? result.data;
  if (payload && typeof payload === "object" && "code" in payload) {
    return String((payload as { code?: unknown }).code);
  }
  if (result.error) return "ERR";
  if (result.result?.status) return String(result.result.status);
  return result.ok === false ? "ERR" : null;
}

function initialValues(spec: ApiSpec, status: ConfigStatus): Record<string, string> {
  const values: Record<string, string> = {};
  for (const field of spec.fields) {
    values[field.key] = field.defaultValue ?? "";
  }
  if (status.defaults.sid) {
    if ("sid" in values && !values.sid) values.sid = status.defaults.sid;
  }
  return values;
}

export function Tester({ initialStatus }: { initialStatus: ConfigStatus }) {
  const [status, setStatus] = useState<ConfigStatus>(initialStatus);
  const [gatewayKey, setGatewayKey] = useState("");
  const [keyword, setKeyword] = useState("");
  const [selectedId, setSelectedId] = useState(API_CATALOG[0].id);
  const [formValues, setFormValues] = useState<Record<string, Record<string, string>>>(() => {
    const next: Record<string, Record<string, string>> = {};
    for (const spec of API_CATALOG) next[spec.id] = initialValues(spec, initialStatus);
    return next;
  });
  const [loading, setLoading] = useState<string | null>(null);
  const [results, setResults] = useState<Record<string, ApiResult>>({});

  const ready = Boolean(status.appIdConfigured && status.appSecretConfigured && gatewayKey.trim());
  const selected = API_CATALOG.find((item) => item.id === selectedId) ?? API_CATALOG[0];
  const values = formValues[selected.id] ?? {};
  const currentResult = results[selectedId];

  const filtered = useMemo(() => {
    const q = keyword.trim().toLowerCase();
    return API_CATALOG.filter((api) => {
      if (!q) return true;
      return `${api.group} ${api.name} ${api.path} ${api.method}`.toLowerCase().includes(q);
    });
  }, [keyword]);

  const groups = useMemo(() => {
    const map = new Map<string, ApiSpec[]>();
    for (const api of filtered) {
      const list = map.get(api.group) ?? [];
      list.push(api);
      map.set(api.group, list);
    }
    return Array.from(map.entries());
  }, [filtered]);

  const loadStatus = useCallback(async () => {
    const response = await fetch("/api/lingxing/status");
    const data = (await response.json()) as ConfigStatus;
    setStatus(data);
  }, []);

  const persistGatewayKey = useCallback((value: string) => {
    setGatewayKey(value);
    window.sessionStorage.setItem(GATEWAY_KEY_STORAGE, value);
  }, []);

  useEffect(() => {
    persistGatewayKey(window.sessionStorage.getItem(GATEWAY_KEY_STORAGE) ?? "");
  }, [persistGatewayKey]);

  function setField(key: string, value: string) {
    setFormValues((current) => ({
      ...current,
      [selected.id]: {
        ...(current[selected.id] ?? {}),
        [key]: value,
      },
    }));
  }

  function fillFieldAcross(keys: string[], value: string) {
    if (!value) return;
    setFormValues((current) => {
      const next = { ...current };
      for (const spec of API_CATALOG) {
        const vals = { ...(next[spec.id] ?? {}) };
        let changed = false;
        for (const key of keys) {
          if (spec.fields.some((field) => field.key === key) && !vals[key]) {
            vals[key] = value;
            changed = true;
          }
        }
        if (changed) next[spec.id] = vals;
      }
      return next;
    });
  }

  async function run(apiId: string, request: () => Promise<Response>) {
    setLoading(apiId);
    try {
      const response = await request();
      const data = (await response.json()) as ApiResult;
      setResults((current) => ({ ...current, [apiId]: data }));
      if (apiId === "SellerLists") fillFromList(data, ["sid"]);
      if (apiId === "dspAccountList") fillFromList(data, ["profile_id", "profileId", "sid"]);
      await loadStatus();
    } catch (error) {
      setResults((current) => ({
        ...current,
        [apiId]: {
          ok: false,
          error: error instanceof Error ? error.message : "请求失败",
        },
      }));
    } finally {
      setLoading(null);
    }
  }

  function fillFromList(payload: ApiResult, keys: string[]) {
    const data = payload.data;
    const rows = Array.isArray(data)
      ? data
      : data && typeof data === "object" && Array.isArray((data as { data?: unknown }).data)
        ? ((data as { data: unknown[] }).data)
        : null;
    if (!rows || rows.length === 0) return;
    const preferred =
      rows.find(
        (item) =>
          item &&
          typeof item === "object" &&
          Number((item as { status?: unknown }).status) === 1,
      ) ?? rows[0];
    if (!preferred || typeof preferred !== "object") return;
    const row = preferred as Record<string, unknown>;
    for (const key of keys) {
      const sourceKey = key === "profileId" ? "profile_id" : key;
      if (row[sourceKey] != null) fillFieldAcross([key], String(row[sourceKey]));
    }
  }

  async function signedFetch(path: string, body: string, method = "POST") {
    const headers = await signGatewayHeaders({
      apiKey: gatewayKey.trim(),
      method,
      path,
      body,
    });
    return fetch(path, {
      method,
      headers: {
        ...headers,
        ...(body ? { "Content-Type": "application/json" } : {}),
      },
      body: method === "GET" ? undefined : body || undefined,
    });
  }

  function sendSelected() {
    if (!gatewayKey.trim()) {
      setResults((current) => ({
        ...current,
        [selected.id]: { ok: false, error: "请先填写网关 API Key" },
      }));
      return;
    }

    if (selected.id === "generic") {
      const method = values._method === "GET" ? "GET" : "POST";
      const path = (values._path ?? "").trim();
      const rawBody = (values._body ?? "").trim();
      if (!path) {
        setResults((current) => ({
          ...current,
          generic: { ok: false, error: "请填写 path" },
        }));
        return;
      }
      let body = "";
      if (method !== "GET") {
        if (rawBody) {
          try {
            JSON.parse(rawBody);
            body = rawBody;
          } catch {
            setResults((current) => ({
              ...current,
              generic: { ok: false, error: "Body JSON 格式不正确" },
            }));
            return;
          }
        } else {
          body = "{}";
        }
      }
      void run("generic", () => signedFetch(path, body, method));
      return;
    }

    const missing = missingRequiredFields(selected, values);
    if (missing.length > 0) {
      setResults((current) => ({
        ...current,
        [selected.id]: { ok: false, error: `请填写必填参数：${missing.join("、")}` },
      }));
      return;
    }

    if (selected.kind === "token") {
      void run("token", () => signedFetch("/api/auth-server/oauth/access-token", ""));
      return;
    }
    if (selected.kind === "refresh") {
      void run("refresh", () => signedFetch("/api/auth-server/oauth/refresh", ""));
      return;
    }

    let params: Record<string, unknown>;
    try {
      params = buildRequestBody(selected, values);
    } catch {
      setResults((current) => ({
        ...current,
        [selected.id]: { ok: false, error: "JSON 参数格式不正确，数组/对象请填合法 JSON" },
      }));
      return;
    }

    const method = selected.method;
    const body = method === "GET" ? "" : JSON.stringify(params);
    void run(selected.id, () => signedFetch(selected.path, body, method));
  }

  return (
    <div className="flex h-full min-h-0 flex-col bg-slate-50 text-slate-900">
      <header className="border-b border-slate-200 bg-white px-5 py-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="text-xs font-medium tracking-wide text-orange-600">Lingxing OpenAPI</p>
            <h1 className="text-xl font-semibold text-slate-900">领星网关转发</h1>
            <div className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs">
              <span className="text-slate-500">原 path / method / body 透传 · 读写都开放</span>
              <DocLink href={toDocsUrl(status.docUrl)}>领星文档</DocLink>
            </div>
          </div>
          <div className="flex flex-wrap items-center gap-2 text-xs">
            <Chip ok={status.appIdConfigured}>APP_ID {status.appIdConfigured ? "已配置" : "未配置"}</Chip>
            <Chip ok={status.appSecretConfigured}>
              SECRET {status.appSecretConfigured ? "已配置" : "未配置"}
            </Chip>
            <Chip ok={status.tokenCached}>领星 Token {status.tokenCached ? "已缓存" : "未缓存"}</Chip>
            <label className="flex items-center gap-2 text-slate-500">
              API Key
              <input
                type="password"
                value={gatewayKey}
                onChange={(event) => persistGatewayKey(event.target.value)}
                placeholder="adp_live_…"
                className="w-56 rounded-md border border-slate-200 bg-white px-2 py-1 font-mono text-[11px] text-slate-800"
              />
            </label>
            <span className="text-slate-400">{API_CATALOG.length} 个接口</span>
            <button
              type="button"
              onClick={() => void loadStatus()}
              className="rounded-md border border-slate-200 bg-white px-2 py-1 text-slate-600 hover:border-slate-300 hover:bg-slate-50"
            >
              刷新状态
            </button>
          </div>
        </div>
      </header>

      <div className="grid min-h-0 flex-1 lg:grid-cols-[320px_minmax(0,1fr)]">
        <aside className="flex min-h-0 flex-col border-b border-slate-200 bg-white lg:border-r lg:border-b-0">
          <div className="border-b border-slate-200 p-3">
            <input
              value={keyword}
              onChange={(event) => setKeyword(event.target.value)}
              placeholder="搜索接口名称 / 路径"
              className="w-full rounded-md border border-slate-200 px-3 py-2 text-sm outline-none placeholder:text-slate-400 focus:border-orange-400"
            />
          </div>
          <div className="min-h-0 flex-1 overflow-auto p-3">
            {groups.map(([group, apis]) => (
              <div key={group} className="mb-4">
                <p className="px-2 pb-1 text-[11px] font-medium tracking-wider text-slate-400">
                  {group}
                </p>
                <div className="flex flex-col gap-1">
                  {apis.map((api) => {
                    const code = responseCode(results[api.id]);
                    const active = api.id === selectedId;
                    return (
                      <button
                        key={api.id}
                        type="button"
                        onClick={() => setSelectedId(api.id)}
                        className={`rounded-lg px-3 py-2 text-left ${
                          active
                            ? "bg-orange-50 text-orange-700 ring-1 ring-orange-200"
                            : "text-slate-700 hover:bg-slate-50"
                        }`}
                      >
                        <span className="flex items-center justify-between gap-2">
                          <span className="text-sm font-medium">{api.name}</span>
                          {code ? (
                            <span
                              className={`rounded px-1.5 py-0.5 font-mono text-[10px] ${
                                code === "0" || code === "200"
                                  ? "bg-emerald-50 text-emerald-700"
                                  : "bg-red-50 text-red-600"
                              }`}
                            >
                              {code}
                            </span>
                          ) : null}
                        </span>
                        <span className="mt-0.5 block truncate font-mono text-[11px] text-slate-400">
                          {api.method} {api.path || "自定义路径"}
                        </span>
                      </button>
                    );
                  })}
                </div>
              </div>
            ))}
          </div>
        </aside>

        <section className="grid min-h-0 grid-rows-[auto_minmax(0,1fr)]">
          <div className="border-b border-slate-200 bg-white p-5">
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div>
                <h2 className="text-base font-medium text-slate-900">{selected.name}</h2>
                <p className="mt-1 text-xs leading-5 text-slate-500">{selected.desc}</p>
                <p className="mt-2 flex flex-wrap items-center gap-3 font-mono text-[11px] text-slate-400">
                  <span>
                    {selected.id === "generic"
                      ? `${values._method || "POST"} ${values._path || "未填写路径"}`
                      : `${selected.method} ${selected.path}`}
                  </span>
                  {selected.docPath ? (
                    <DocLink href={toDocsUrl(status.docUrl, selected.docPath)}>打开官方文档</DocLink>
                  ) : null}
                </p>
              </div>
              <button
                type="button"
                onClick={sendSelected}
                disabled={!ready || Boolean(loading)}
                className="rounded-lg bg-orange-500 px-5 py-2 text-sm font-medium text-white hover:bg-orange-600 disabled:bg-slate-200 disabled:text-slate-400"
              >
                {loading === selected.id ? "请求中…" : "发送请求"}
              </button>
            </div>

            <div className="mt-4">
              {selected.fields.length === 0 ? (
                <p className="text-xs text-slate-500">这个接口没有业务请求参数，配好环境变量后直接发送即可。</p>
              ) : (
                <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
                  {selected.fields.map((field) => (
                    <label
                      key={field.key}
                      className={
                        field.type === "json"
                          ? "block text-xs text-slate-500 sm:col-span-2 xl:col-span-3"
                          : "block text-xs text-slate-500"
                      }
                    >
                      {field.label}
                      {field.required ? <span className="text-orange-500"> *</span> : null}
                      {field.type === "select" ? (
                        <select
                          value={values[field.key] ?? ""}
                          onChange={(event) => setField(field.key, event.target.value)}
                          className="mt-1 w-full rounded-md border border-slate-200 bg-white px-3 py-2 text-sm text-slate-900"
                        >
                          {(field.options ?? []).map((option) => (
                            <option key={option.value} value={option.value}>
                              {option.label}
                            </option>
                          ))}
                        </select>
                      ) : field.type === "json" ? (
                        <textarea
                          value={values[field.key] ?? ""}
                          onChange={(event) => setField(field.key, event.target.value)}
                          placeholder={field.placeholder}
                          rows={6}
                          className="mt-1 w-full rounded-md border border-slate-200 bg-white px-3 py-2 font-mono text-xs text-slate-800"
                        />
                      ) : (
                        <input
                          value={values[field.key] ?? ""}
                          onChange={(event) => setField(field.key, event.target.value)}
                          placeholder={field.placeholder}
                          className="mt-1 w-full rounded-md border border-slate-200 bg-white px-3 py-2 text-sm text-slate-900 outline-none placeholder:text-slate-400 focus:border-orange-400"
                        />
                      )}
                      {field.hint ? <span className="mt-1 block text-[11px] leading-4 text-slate-400">{field.hint}</span> : null}
                    </label>
                  ))}
                </div>
              )}
            </div>
          </div>

          <div className="min-h-0 overflow-auto bg-slate-50 p-5">
            <div className="mb-3 flex items-center justify-between">
              <h3 className="text-sm font-medium text-slate-900">响应结果</h3>
              {currentResult?.result?.status ? (
                <span className="font-mono text-xs text-slate-500">HTTP {currentResult.result.status}</span>
              ) : null}
            </div>
            {currentResult?.error ? (
              <p className="mb-3 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">
                {currentResult.error}
              </p>
            ) : null}
            <pre className="whitespace-pre-wrap break-all rounded-lg border border-slate-200 bg-white p-4 font-mono text-xs leading-6 text-slate-800">
              {currentResult
                ? pretty(currentResult.data ?? currentResult)
                : "填好网关 API Key 和参数后点发送。领星 Token 不会返回。"}
            </pre>
          </div>
        </section>
      </div>
    </div>
  );
}

function DocLink({ href, children }: { href: string; children: ReactNode }) {
  return (
    <a
      href={href}
      target="_blank"
      rel="noreferrer"
      className="font-medium text-orange-600 hover:underline"
    >
      {children}
    </a>
  );
}

function Chip({ children, ok }: { children: ReactNode; ok?: boolean }) {
  return (
    <span
      className={`rounded-full border px-2 py-1 ${
        ok === false
          ? "border-red-200 bg-red-50 text-red-600"
          : ok
            ? "border-emerald-200 bg-emerald-50 text-emerald-700"
            : "border-slate-200 bg-slate-50 text-slate-500"
      }`}
    >
      {children}
    </span>
  );
}
