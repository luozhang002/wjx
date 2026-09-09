import { authorizeGatewayRequest, clientIp, gatewayJson, requestPathname } from "@/lib/gateway/auth";
import { writeGatewayAudit } from "@/lib/gateway/audit";
import { forwardLingxing } from "@/lib/gateway/invoke";
import { consumeRateLimit } from "@/lib/gateway/rate-limit";

export const runtime = "nodejs";

const MAX_BODY_BYTES = 256 * 1024;

function parseBody(raw: string): { ok: true; value: unknown } | { ok: false; error: string } {
  if (!raw) return { ok: true, value: null };
  try {
    return { ok: true, value: JSON.parse(raw) };
  } catch {
    return { ok: false, error: "Body 必须是 JSON" };
  }
}

export async function handleLingxingForward(request: Request) {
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

  const parsed = parseBody(rawBody);
  if (!parsed.ok) {
    return gatewayJson(400, { ok: false, error: "invalid_json", message: parsed.error });
  }

  const path = requestPathname(request);
  const query: Record<string, string> = {};
  new URL(request.url).searchParams.forEach((value, key) => {
    if (value !== "") query[key] = value;
  });
  const body =
    request.method.toUpperCase() === "GET" && Object.keys(query).length > 0 ? query : parsed.value;
  try {
    const result = await forwardLingxing({
      path,
      method: request.method,
      body,
    });
    await writeGatewayAudit({
      at: new Date().toISOString(),
      keyId: auth.keyId,
      ip: clientIp(request),
      method: request.method,
      path,
      operation: path,
      status: result.status,
      durationMs: Date.now() - started,
      params: body,
    });
    return gatewayJson(result.status, result.body);
  } catch (error) {
    const message = error instanceof Error ? error.message : "网关调用失败";
    await writeGatewayAudit({
      at: new Date().toISOString(),
      keyId: auth.keyId,
      ip: clientIp(request),
      method: request.method,
      path,
      operation: path,
      status: 502,
      durationMs: Date.now() - started,
      error: message,
      params: body,
    });
    return gatewayJson(502, { ok: false, error: "upstream_error", message });
  }
}

export const GET = handleLingxingForward;
export const POST = handleLingxingForward;
export const PUT = handleLingxingForward;
export const DELETE = handleLingxingForward;
