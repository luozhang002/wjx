import { createHash, createHmac, timingSafeEqual } from "node:crypto";
import { NextResponse } from "next/server";
import { canonicalGatewayString } from "./canonical";

const usedNonces = new Map<string, number>();

function trimEnv(value: string | undefined): string {
  return value?.trim() ?? "";
}

function configuredKeys(): string[] {
  const keys = [
    trimEnv(process.env.GATEWAY_API_KEY),
    ...trimEnv(process.env.GATEWAY_API_KEYS)
      .split(",")
      .map((item) => item.trim()),
  ].filter(Boolean);
  return Array.from(new Set(keys));
}

export function gatewayKeyId(apiKey: string): string {
  return createHash("sha256").update(apiKey).digest("hex").slice(0, 12);
}

function safeEqualString(left: string, right: string): boolean {
  const a = Buffer.from(left);
  const b = Buffer.from(right);
  if (a.length !== b.length) return false;
  return timingSafeEqual(a, b);
}

function matchApiKey(presented: string): string | null {
  for (const key of configuredKeys()) {
    if (safeEqualString(presented, key)) return key;
  }
  return null;
}

function hmacHex(secret: string, message: string): string {
  return createHmac("sha256", secret).update(message, "utf8").digest("hex");
}

function pruneNonces(now: number, maxAgeMs: number) {
  for (const [nonce, seenAt] of usedNonces) {
    if (now - seenAt > maxAgeMs) usedNonces.delete(nonce);
  }
}

export function gatewayJson(status: number, body: unknown): NextResponse {
  return NextResponse.json(body, { status });
}

export function clientIp(request: Request): string {
  const forwarded = request.headers.get("x-forwarded-for");
  if (forwarded) return forwarded.split(",")[0]?.trim() || "unknown";
  return request.headers.get("x-real-ip") || "unknown";
}

export function requestPathname(request: Request): string {
  return new URL(request.url).pathname;
}

function extractBearer(request: Request): string {
  const header = request.headers.get("authorization") ?? "";
  if (header.toLowerCase().startsWith("bearer ")) return header.slice(7).trim();
  return (request.headers.get("x-gateway-key") ?? "").trim();
}

function httpsRequired(): boolean {
  return trimEnv(process.env.GATEWAY_REQUIRE_HTTPS).toLowerCase() === "true";
}

function isLocalhost(request: Request): boolean {
  const host = request.headers.get("host") ?? "";
  return host.startsWith("localhost") || host.startsWith("127.0.0.1");
}

function isHttps(request: Request): boolean {
  const proto = (request.headers.get("x-forwarded-proto") ?? new URL(request.url).protocol.replace(":", "")).toLowerCase();
  return proto === "https";
}

export type GatewayAuthOk = {
  ok: true;
  apiKey: string;
  keyId: string;
};

export type GatewayAuthFail = {
  ok: false;
  response: NextResponse;
};

export function authorizeGatewayRequest(
  request: Request,
  rawBody: string,
): GatewayAuthOk | GatewayAuthFail {
  if (httpsRequired() && !isLocalhost(request) && !isHttps(request)) {
    return {
      ok: false,
      response: gatewayJson(403, {
        ok: false,
        error: "https_required",
        message: "请通过 HTTPS 调用网关",
      }),
    };
  }

  const keys = configuredKeys();
  if (keys.length === 0) {
    return {
      ok: false,
      response: gatewayJson(503, {
        ok: false,
        error: "gateway_not_configured",
        message: "服务器未配置 GATEWAY_API_KEY",
      }),
    };
  }

  const presented = extractBearer(request);
  if (!presented) {
    return {
      ok: false,
      response: gatewayJson(401, {
        ok: false,
        error: "unauthorized",
        message: "缺少 Authorization: Bearer <API_KEY>",
      }),
    };
  }

  const apiKey = matchApiKey(presented);
  if (!apiKey) {
    return {
      ok: false,
      response: gatewayJson(401, {
        ok: false,
        error: "unauthorized",
        message: "API Key 无效",
      }),
    };
  }

  const requireSignature = trimEnv(process.env.GATEWAY_REQUIRE_SIGNATURE).toLowerCase() !== "false";
  if (requireSignature) {
    const timestamp = (request.headers.get("x-gateway-timestamp") ?? "").trim();
    const nonce = (request.headers.get("x-gateway-nonce") ?? "").trim();
    const signature = (request.headers.get("x-gateway-signature") ?? "").trim().toLowerCase();
    const skew = Number(trimEnv(process.env.GATEWAY_MAX_SKEW_SECONDS) || "300");
    const nowSec = Math.floor(Date.now() / 1000);
    const ts = Number(timestamp);

    if (!timestamp || !nonce || !signature || nonce.length < 16) {
      return {
        ok: false,
        response: gatewayJson(401, {
          ok: false,
          error: "invalid_signature",
          message: "缺少 X-Gateway-Timestamp / X-Gateway-Nonce / X-Gateway-Signature",
        }),
      };
    }

    if (!Number.isFinite(ts) || Math.abs(nowSec - ts) > (Number.isFinite(skew) ? skew : 300)) {
      return {
        ok: false,
        response: gatewayJson(401, {
          ok: false,
          error: "timestamp_expired",
          message: "请求时间戳超出允许范围",
        }),
      };
    }

    pruneNonces(Date.now(), 10 * 60 * 1000);
    const nonceKey = `${gatewayKeyId(apiKey)}:${nonce}`;
    if (usedNonces.has(nonceKey)) {
      return {
        ok: false,
        response: gatewayJson(401, {
          ok: false,
          error: "nonce_reused",
          message: "nonce 已使用",
        }),
      };
    }

    const expected = hmacHex(
      apiKey,
      canonicalGatewayString({
        timestamp,
        nonce,
        method: request.method,
        path: requestPathname(request),
        body: rawBody,
      }),
    );

    if (!safeEqualString(signature, expected)) {
      return {
        ok: false,
        response: gatewayJson(401, {
          ok: false,
          error: "invalid_signature",
          message: "签名不匹配",
        }),
      };
    }

    usedNonces.set(nonceKey, Date.now());
  }

  return { ok: true, apiKey, keyId: gatewayKeyId(apiKey) };
}
