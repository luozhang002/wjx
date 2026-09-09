import { gatewayJson } from "@/lib/gateway/auth";

export const runtime = "nodejs";

export async function GET() {
  return gatewayJson(200, {
    ok: true,
    service: "lingxing-gateway",
    writeEnabled: true,
  });
}
