import { NextResponse } from "next/server";
import { getPublicConfigStatus } from "@/lib/lingxing";

export async function GET() {
  const status = getPublicConfigStatus();
  return NextResponse.json({
    appIdConfigured: status.appIdConfigured,
    appSecretConfigured: status.appSecretConfigured,
    tokenCached: status.tokenCached,
    defaults: status.defaults,
    docUrl: status.docUrl,
    writeEnabled: true,
    gateway: {
      health: "/api/v1/health",
      catalog: "/api/v1/catalog",
      invoke: "/api/v1/invoke",
      forward: "使用领星原 path/method/body，例如 POST /erp/sc/data/seller/lists",
    },
  });
}
