import { authorizeGatewayRequest, gatewayJson } from "@/lib/gateway/auth";
import { ensureAccessToken } from "@/lib/lingxing";
import { consumeRateLimit } from "@/lib/gateway/rate-limit";

export const runtime = "nodejs";

export async function POST(request: Request) {
  const auth = authorizeGatewayRequest(request, "");
  if (!auth.ok) return auth.response;
  const limit = Number(process.env.GATEWAY_RATE_LIMIT_PER_MINUTE || "120");
  if (!consumeRateLimit(auth.keyId, Number.isFinite(limit) ? limit : 120)) {
    return gatewayJson(429, { ok: false, error: "rate_limited", message: "请求过于频繁" });
  }

  try {
    await ensureAccessToken(true);
    return gatewayJson(200, {
      ok: true,
      tokenCached: true,
      message: "领星 Token 已在服务器刷新，不会返回给调用方",
    });
  } catch (error) {
    return gatewayJson(400, {
      ok: false,
      error: "refresh_failed",
      message: error instanceof Error ? error.message : "刷新 Token 失败",
    });
  }
}
