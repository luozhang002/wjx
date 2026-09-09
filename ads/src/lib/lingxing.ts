import { createCipheriv, createHash } from "node:crypto";

const DEFAULT_BASE_URL = "https://openapi.lingxing.com";
const TOKEN_REFRESH_BUFFER_MS = 60_000;

type TokenCache = {
  accessToken: string;
  refreshToken: string;
  expiresAt: number;
};

export type LingxingConfig = {
  appId: string;
  appSecret: string;
  baseUrl: string;
  sid: string;
  sellerId: string;
  marketplaceId: string;
};

export type LingxingAuthData = {
  access_token: string;
  refresh_token: string;
  expires_in: number | string;
};

export type LingxingResponse = {
  code?: number | string;
  msg?: string;
  message?: string;
  data?: unknown;
  [key: string]: unknown;
};

export type SignedRequestResult = {
  ok: boolean;
  status: number;
  url: string;
  method: string;
  query: Record<string, string>;
  body: Record<string, unknown> | null;
  data: unknown;
};

let tokenCache: TokenCache | null = null;

function trimEnv(value: string | undefined): string {
  return value?.trim() ?? "";
}

export function getLingxingConfig(): LingxingConfig {
  return {
    appId: trimEnv(process.env.LINGXING_APP_ID),
    appSecret: trimEnv(process.env.LINGXING_APP_SECRET),
    baseUrl: trimEnv(process.env.LINGXING_BASE_URL) || DEFAULT_BASE_URL,
    sid: trimEnv(process.env.LINGXING_SID),
    sellerId: trimEnv(process.env.LINGXING_SELLER_ID),
    marketplaceId: trimEnv(process.env.LINGXING_MARKETPLACE_ID),
  };
}

export function getPublicConfigStatus() {
  const config = getLingxingConfig();
  return {
    baseUrl: config.baseUrl,
    appIdConfigured: Boolean(config.appId),
    appSecretConfigured: Boolean(config.appSecret),
    defaults: {
      sid: config.sid,
      sellerId: config.sellerId,
      marketplaceId: config.marketplaceId,
    },
    tokenCached: Boolean(tokenCache),
    tokenExpiresAt: tokenCache?.expiresAt ?? null,
    docUrl: trimEnv(process.env.LINGXING_DOC_URL) || "https://apidoc.lingxing.com",
  };
}

export function assertCredentials() {
  const config = getLingxingConfig();
  if (!config.appId || !config.appSecret) {
    throw new Error("请先在 .env.local 中配置 LINGXING_APP_ID 和 LINGXING_APP_SECRET");
  }
  return config;
}

function aesAlgorithm(keyLength: number): string {
  if (keyLength === 16) return "aes-128-ecb";
  if (keyLength === 24) return "aes-192-ecb";
  if (keyLength === 32) return "aes-256-ecb";
  throw new Error(
    `LINGXING_APP_ID 长度必须是 16/24/32 字节，当前为 ${keyLength}。请确认填的是开放后台的 AppID。`,
  );
}

function serializeSignValue(value: unknown): string {
  if (typeof value === "object") {
    return JSON.stringify(value);
  }
  return String(value);
}

export function generateSign(
  params: Record<string, unknown>,
  appId: string,
): string {
  const items: string[] = [];
  for (const key of Object.keys(params).sort()) {
    const value = params[key];
    if (value === null || value === undefined || value === "") continue;
    items.push(`${key}=${serializeSignValue(value)}`);
  }

  const canonical = items.join("&");
  const md5hex = createHash("md5").update(canonical, "utf8").digest("hex").toUpperCase();
  const key = Buffer.from(appId, "utf8");
  const cipher = createCipheriv(aesAlgorithm(key.length), key, null);
  const encrypted = Buffer.concat([cipher.update(md5hex, "utf8"), cipher.final()]);
  return encrypted.toString("base64");
}

function joinUrl(baseUrl: string, path: string): string {
  const normalizedBase = baseUrl.replace(/\/+$/, "");
  const normalizedPath = path.startsWith("/") ? path : `/${path}`;
  return `${normalizedBase}${normalizedPath}`;
}

function withQuery(url: string, query: Record<string, string>): string {
  const search = new URLSearchParams(query);
  return `${url}?${search.toString()}`;
}

function isSuccessAuthCode(code: unknown): boolean {
  return Number(code) === 200;
}

function parseExpiresIn(expiresIn: number | string | undefined): number {
  const seconds = Number(expiresIn);
  if (Number.isFinite(seconds) && seconds > 0) return seconds * 1000;
  return 30 * 60 * 1000;
}

function updateTokenCache(data: LingxingAuthData) {
  tokenCache = {
    accessToken: data.access_token,
    refreshToken: data.refresh_token,
    expiresAt: Date.now() + parseExpiresIn(data.expires_in),
  };
}

async function postAuth(
  path: string,
  formFields: Record<string, string>,
): Promise<LingxingResponse> {
  const config = assertCredentials();
  const form = new FormData();
  for (const [key, value] of Object.entries(formFields)) {
    form.append(key, value);
  }

  const response = await fetch(joinUrl(config.baseUrl, path), {
    method: "POST",
    body: form,
  });

  const text = await response.text();
  let data: LingxingResponse;
  try {
    data = JSON.parse(text) as LingxingResponse;
  } catch {
    throw new Error(`鉴权接口返回了非 JSON 内容（HTTP ${response.status}）：${text.slice(0, 300)}`);
  }

  if (!response.ok) {
    throw new Error(
      `鉴权接口 HTTP ${response.status}：${data.msg || data.message || text.slice(0, 300)}`,
    );
  }

  return data;
}

export async function requestAccessToken(): Promise<LingxingResponse> {
  const config = assertCredentials();
  const data = await postAuth("/api/auth-server/oauth/access-token", {
    appId: config.appId,
    appSecret: config.appSecret,
  });

  if (!isSuccessAuthCode(data.code) || !isAuthData(data.data)) {
    throw new Error(data.msg || data.message || `获取 Token 失败，code=${String(data.code)}`);
  }

  updateTokenCache(data.data);
  return data;
}

export async function requestRefreshToken(): Promise<LingxingResponse> {
  const config = assertCredentials();
  if (!tokenCache?.refreshToken) {
    return requestAccessToken();
  }

  const data = await postAuth("/api/auth-server/oauth/refresh", {
    appId: config.appId,
    refreshToken: tokenCache.refreshToken,
  });

  if (!isSuccessAuthCode(data.code) || !isAuthData(data.data)) {
    return requestAccessToken();
  }

  updateTokenCache(data.data);
  return data;
}

function isAuthData(value: unknown): value is LingxingAuthData {
  if (!value || typeof value !== "object") return false;
  const data = value as LingxingAuthData;
  return Boolean(data.access_token);
}

export async function ensureAccessToken(force = false): Promise<string> {
  if (
    !force &&
    tokenCache &&
    Date.now() < tokenCache.expiresAt - TOKEN_REFRESH_BUFFER_MS
  ) {
    return tokenCache.accessToken;
  }

  if (!force && tokenCache?.refreshToken) {
    await requestRefreshToken();
    if (tokenCache?.accessToken) return tokenCache.accessToken;
  }

  await requestAccessToken();
  if (!tokenCache?.accessToken) {
    throw new Error("未能获取 access_token");
  }
  return tokenCache.accessToken;
}

export async function callBusinessApi(options: {
  path: string;
  method?: "GET" | "POST" | "PUT" | "DELETE";
  body?: Record<string, unknown> | null;
  extraQuery?: Record<string, unknown>;
  headers?: Record<string, string>;
}): Promise<SignedRequestResult> {
  const config = assertCredentials();
  const method = options.method ?? "POST";
  const body = options.body && Object.keys(options.body).length > 0 ? options.body : null;
  const accessToken = await ensureAccessToken();

  const queryBase: Record<string, string> = {
    app_key: config.appId,
    access_token: accessToken,
    timestamp: String(Math.round(Date.now() / 1000)),
  };

  if (options.extraQuery) {
    for (const [key, value] of Object.entries(options.extraQuery)) {
      if (value === null || value === undefined || value === "") continue;
      queryBase[key] = String(value);
    }
  }

  const signParams: Record<string, unknown> = { ...queryBase };
  if (body) Object.assign(signParams, body);
  queryBase.sign = generateSign(signParams, config.appId);

  const url = withQuery(joinUrl(config.baseUrl, options.path), queryBase);
  const hasJsonBody = method !== "GET" && body !== null;
  const response = await fetch(url, {
    method,
    headers: {
      ...(hasJsonBody ? { "Content-Type": "application/json" } : {}),
      ...options.headers,
    },
    body: hasJsonBody ? JSON.stringify(body) : undefined,
  });

  const text = await response.text();
  let data: unknown = text;
  try {
    data = JSON.parse(text);
  } catch {
    data = text;
  }

  return {
    ok: response.ok,
    status: response.status,
    url,
    method,
    query: queryBase,
    body,
    data,
  };
}
