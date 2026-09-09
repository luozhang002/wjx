import { handleLingxingForward } from "@/lib/gateway/forward-http";

export const runtime = "nodejs";

export const GET = handleLingxingForward;
export const POST = handleLingxingForward;
export const PUT = handleLingxingForward;
export const DELETE = handleLingxingForward;
