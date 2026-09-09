import { AD_APIS } from "./api-ads";
import { BASIC_APIS } from "./api-basic";
import { CORE_APIS } from "./api-core";
import type { ApiSpec } from "./api-types";

export type { ApiField, ApiSpec, FieldType } from "./api-types";
export { buildRequestBody, missingRequiredFields } from "./api-types";

const authApis = CORE_APIS.filter((api) => api.group === "授权");
const debugApis = CORE_APIS.filter((api) => api.group === "调试");

export const API_CATALOG: ApiSpec[] = [...authApis, ...BASIC_APIS, ...AD_APIS, ...debugApis];

export function toDocsUrl(docBase: string, docPath?: string) {
  const base = docBase.replace(/\/+$/, "");
  if (!docPath) return `${base}/#/`;
  return `${base}/#/${docPath.replace(/^\//, "")}`;
}
