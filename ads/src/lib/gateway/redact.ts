const SENSITIVE_KEY =
  /^(access_token|refresh_token|app_secret|appsecret|app_key|sign|authorization|api[_-]?key|password|secret|token)$/i;

const SENSITIVE_VALUE = /access_token|refresh_token|appSecret|app_key=/i;

export function redactValue(value: unknown, depth = 0): unknown {
  if (depth > 8) return "[Truncated]";
  if (typeof value === "string") {
    if (value.length > 4000) return `${value.slice(0, 200)}…[truncated ${value.length} chars]`;
    if (SENSITIVE_VALUE.test(value)) return "[redacted]";
    return value;
  }
  if (Array.isArray(value)) {
    return value.slice(0, 50).map((item) => redactValue(item, depth + 1));
  }
  if (value && typeof value === "object") {
    const out: Record<string, unknown> = {};
    for (const [key, nested] of Object.entries(value as Record<string, unknown>)) {
      out[key] = SENSITIVE_KEY.test(key) ? "[redacted]" : redactValue(nested, depth + 1);
    }
    return out;
  }
  return value;
}

export function stripSecretsFromUnknown(value: unknown): unknown {
  return redactValue(value);
}
