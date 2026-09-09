import { authorizeGatewayRequest, clientIp, gatewayJson, requestPathname } from "@/lib/gateway/auth";
import { writeGatewayAudit } from "@/lib/gateway/audit";
import { invokeGatewayOperation } from "@/lib/gateway/invoke";
import { consumeRateLimit } from "@/lib/gateway/rate-limit";

export const runtime = "nodejs";

const MAX_BODY_BYTES = 256 * 1024;

export async function POST(request: Request) {
  const started = Date.now();
  const rawBody = await request.text();
  if (Buffer.byteLength(rawBody, "utf8") > MAX_BODY_BYTES) {
    return gatewayJson(413, { ok: false, error: "payload_too_large", message: "请求体过大" });
  }

  const auth = authorizeGatewayRequest(request, rawBody);
  if (!auth.ok) return auth.response;

  const limit = Number(process.env.GATEWAY_RATE_LIMIT_PER_MINUTE || "120");
  if (!consumeRateLimit(auth.keyId, Number.isFinite(limit) ? limit : 120)) {
    return gatewayJson(429, { ok: false, error: "rate_limited", message: "请求过于频繁" });
  }

  let payload: { operation?: unknown; params?: unknown };
  try {
    payload = rawBody ? (JSON.parse(rawBody) as { operation?: unknown; params?: unknown }) : {};
  } catch {
    return gatewayJson(400, { ok: false, error: "invalid_json", message: "Body 必须是 JSON" });
  }

  const operation = typeof payload.operation === "string" ? payload.operation.trim() : "";
  if (!operation) {
    return gatewayJson(400, {
      ok: false,
      error: "invalid_params",
      message: "请提供 operation，例如 shops.list 或 queryWordReports",
    });
  }

  if (payload.params != null && (typeof payload.params !== "object" || Array.isArray(payload.params))) {
    return gatewayJson(400, { ok: false, error: "invalid_params", message: "params 必须是对象" });
  }

  try {
    const result = await invokeGatewayOperation(
      operation,
      (payload.params ?? {}) as Record<string, unknown>,
    );
    const body = result.body as { ok?: unknown; error?: unknown } | null;
    await writeGatewayAudit({
      at: new Date().toISOString(),
      keyId: auth.keyId,
      ip: clientIp(request),
      method: "POST",
      path: requestPathname(request),
      operation,
      status: result.status,
      durationMs: Date.now() - started,
      error: body?.ok === false ? String(body.error ?? "") : undefined,
      params: payload.params,
    });
    return gatewayJson(result.status, result.body);
  } catch (error) {
    const message = error instanceof Error ? error.message : "网关调用失败";
    await writeGatewayAudit({
      at: new Date().toISOString(),
      keyId: auth.keyId,
      ip: clientIp(request),
      method: "POST",
      path: requestPathname(request),
      operation,
      status: 502,
      durationMs: Date.now() - started,
      error: message,
      params: payload.params,
    });
    return gatewayJson(502, { ok: false, error: "upstream_error", message });
  }
}
