export type FieldType = "string" | "number" | "select" | "json";

export type ApiField = {
  key: string;
  label: string;
  type: FieldType;
  required?: boolean;
  placeholder?: string;
  hint?: string;
  options?: { value: string; label: string }[];
  defaultValue?: string;
};

export type ApiSpec = {
  id: string;
  group: string;
  name: string;
  method: "GET" | "POST" | "PUT" | "DELETE";
  path: string;
  desc: string;
  kind: "token" | "refresh" | "call";
  fields: ApiField[];
  headers?: Record<string, string>;
  docPath?: string;
};

export function buildRequestBody(spec: ApiSpec, values: Record<string, string>) {
  const body: Record<string, unknown> = {};
  for (const field of spec.fields) {
    if (field.key.startsWith("_")) continue;
    const raw = (values[field.key] ?? "").trim();
    if (!raw) continue;
    if (field.type === "number") {
      const num = Number(raw);
      if (!Number.isNaN(num)) body[field.key] = num;
      continue;
    }
    if (field.type === "json") {
      body[field.key] = JSON.parse(raw);
      continue;
    }
    body[field.key] = raw;
  }
  return body;
}

export function missingRequiredFields(spec: ApiSpec, values: Record<string, string>) {
  return spec.fields
    .filter((field) => field.required && !(values[field.key] ?? "").trim())
    .map((field) => field.label);
}
