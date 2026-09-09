import { authorizeGatewayRequest, clientIp, gatewayJson, requestPathname } from "@/lib/gateway/auth";
import { writeGatewayAudit } from "@/lib/gateway/audit";
import { listGatewayOperations } from "@/lib/gateway/catalog";
import { consumeRateLimit } from "@/lib/gateway/rate-limit";

export const runtime = "nodejs";

export async function GET(request: Request) {
  const started = Date.now();
  const auth = authorizeGatewayRequest(request, "");
  if (!auth.ok) return auth.response;

  const limit = Number(process.env.GATEWAY_RATE_LIMIT_PER_MINUTE || "120");
  if (!consumeRateLimit(auth.keyId, Number.isFinite(limit) ? limit : 120)) {
    return gatewayJson(429, { ok: false, error: "rate_limited", message: "请求过于频繁" });
  }

  const operations = listGatewayOperations();
  await writeGatewayAudit({
    at: new Date().toISOString(),
    keyId: auth.keyId,
    ip: clientIp(request),
    method: "GET",
    path: requestPathname(request),
    status: 200,
    durationMs: Date.now() - started,
  });

  return gatewayJson(200, {
    ok: true,
    writeEnabled: true,
    invoke: "POST /api/v1/invoke",
    forward: "按领星原 path + method + JSON body 调用，例如 POST /pb/openapi/newad/queryWordReports",
    operations,
  });
}
