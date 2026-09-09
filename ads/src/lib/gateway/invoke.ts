import { callBusinessApi, ensureAccessToken } from "@/lib/lingxing";
import {
  findSpecByPath,
  isAuthWarmupPath,
  isForwardablePath,
  normalizeGatewayPath,
  resolveGatewayOperation,
} from "./catalog";
import { stripSecretsFromUnknown } from "./redact";

function asObject(value: unknown): Record<string, unknown> | null {
  if (!value || typeof value !== "object" || Array.isArray(value)) return null;
  return value as Record<string, unknown>;
}

export async function warmupLingxingToken(force = false) {
  await ensureAccessToken(force);
  return {
    status: 200,
    body: {
      code: 0,
      msg: "OK",
      message: "领星 Token 已在服务器缓存，不会返回给调用方",
    },
  };
}

export async function forwardLingxing(options: {
  path: string;
  method: string;
  body?: unknown;
}) {
  const path = normalizeGatewayPath(options.path);
  const method = (options.method || "POST").toUpperCase() as "GET" | "POST" | "PUT" | "DELETE";

  if (isAuthWarmupPath(path)) {
    return warmupLingxingToken(path.includes("refresh"));
  }

  if (!isForwardablePath(path)) {
    return {
      status: 404,
      body: {
        ok: false,
        error: "unknown_path",
        message: `未开放转发的路径：${path}`,
      },
    };
  }

  const spec = findSpecByPath(path, method);
  const payload = asObject(options.body);
  const isGet = method === "GET";

  const result = await callBusinessApi({
    path,
    method,
    body: isGet ? null : payload,
    extraQuery: isGet ? payload ?? undefined : undefined,
    headers: spec?.headers,
  });

  return {
    status: result.ok ? 200 : result.status >= 400 ? result.status : 502,
    body: stripSecretsFromUnknown(result.data),
  };
}

export async function invokeGatewayOperation(
  operation: string,
  params: Record<string, unknown> | null | undefined,
) {
  const spec = resolveGatewayOperation(operation);
  if (!spec?.path) {
    return {
      status: 404,
      body: {
        ok: false,
        error: "unknown_operation",
        message: `未开放的 operation：${operation}`,
      },
    };
  }

  if (spec.kind === "token" || spec.kind === "refresh") {
    return warmupLingxingToken(spec.kind === "refresh");
  }

  return forwardLingxing({
    path: spec.path,
    method: spec.method,
    body: params ?? {},
  });
}
