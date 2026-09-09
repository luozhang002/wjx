import { gatewayJson } from "@/lib/gateway/auth";

export async function POST() {
  return gatewayJson(410, {
    ok: false,
    error: "generic_proxy_disabled",
    message: "已关闭任意 path/method/body 转发。请使用 POST /api/v1/invoke，并传入白名单中的 operation。",
  });
}
