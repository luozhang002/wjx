import { appendFile, mkdir } from "node:fs/promises";
import path from "node:path";
import { redactValue } from "./redact";

export type GatewayAuditEvent = {
  at: string;
  keyId: string;
  ip: string;
  method: string;
  path: string;
  operation?: string;
  status: number;
  durationMs: number;
  error?: string;
  params?: unknown;
};

function auditLogPath(): string | null {
  const configured = process.env.GATEWAY_AUDIT_LOG_PATH?.trim();
  if (configured) return configured;
  return path.join(process.cwd(), "logs", "gateway-audit.jsonl");
}

export async function writeGatewayAudit(event: GatewayAuditEvent) {
  const line = JSON.stringify({
    ...event,
    params: event.params ? redactValue(event.params) : undefined,
  });
  console.info(`[gateway-audit] ${line}`);
  const filePath = auditLogPath();
  if (!filePath) return;
  try {
    await mkdir(path.dirname(filePath), { recursive: true });
    await appendFile(filePath, `${line}\n`, "utf8");
  } catch (error) {
    console.error("[gateway-audit] write failed", error instanceof Error ? error.message : error);
  }
}
