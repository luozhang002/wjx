import { AD_APIS } from "@/lib/api-ads";
import { BASIC_APIS } from "@/lib/api-basic";
import { CORE_APIS } from "@/lib/api-core";
import type { ApiSpec } from "@/lib/api-types";

const OPERATION_ALIASES: Record<string, string> = {
  "shops.list": "SellerLists",
  "shops.concept": "ConceptSellerLists",
  "markets.list": "AllMarketplace",
  "ads.accounts": "dspAccountList",
  "ads.sp.campaigns": "spCampaigns",
  "ads.sp.adGroups": "spAdGroups",
  "ads.sp.productAds": "spProductAds",
  "ads.sp.keywords": "spKeywords",
  "ads.sp.targets": "spTargets",
  "ads.sp.negatives": "spNegativeTargetsOrKeywords",
  "ads.reports.sp.campaigns": "spCampaignReports",
  "ads.reports.sp.adGroups": "spAdGroupReports",
  "ads.reports.sp.products": "spProductAdReports",
  "ads.reports.sp.keywords": "spKeywordReports",
  "ads.reports.sp.targets": "spTargetReports",
  "ads.reports.sp.searchTerms": "queryWordReports",
  "ads.reports.sp.placements": "campaignPlacementReports",
  "ads.reports.sb.searchTerms": "hsaQueryWordReports",
  "ads.analyze.keywords": "AdAnalyzeKeyword",
  "ads.analyze.searchTerms": "AdAnalyzeSearchTerm",
  "ads.aba.searchTerms": "abaReport",
};

const FORWARD_PREFIXES = ["/pb/", "/erp/", "/basicOpen/", "/newad/"];

const AUTH_PATHS = new Set([
  "/api/auth-server/oauth/access-token",
  "/api/auth-server/oauth/refresh",
  "/api/lingxing/token",
  "/api/lingxing/refresh",
]);

const FORWARD_SPECS: ApiSpec[] = [
  ...BASIC_APIS,
  ...AD_APIS,
  ...CORE_APIS.filter((api) => api.path),
];

const BY_ID = new Map(FORWARD_SPECS.map((spec) => [spec.id, spec]));

export function normalizeGatewayPath(path: string): string {
  const trimmed = path.trim();
  if (!trimmed) return "";
  const withSlash = trimmed.startsWith("/") ? trimmed : `/${trimmed}`;
  return withSlash.replace(/\/+$/, "") || "/";
}

export function isAuthWarmupPath(path: string): boolean {
  return AUTH_PATHS.has(normalizeGatewayPath(path));
}

export function isForwardablePath(path: string): boolean {
  const normalized = normalizeGatewayPath(path);
  if (!normalized) return false;
  if (isAuthWarmupPath(normalized)) return true;
  return FORWARD_PREFIXES.some(
    (prefix) => normalized === prefix.slice(0, -1) || normalized.startsWith(prefix),
  );
}

export function resolveGatewayOperation(operation: string): ApiSpec | null {
  const id = OPERATION_ALIASES[operation] ?? operation;
  return BY_ID.get(id) ?? null;
}

export function findSpecByPath(path: string, method?: string): ApiSpec | null {
  const normalized = normalizeGatewayPath(path);
  const matches = FORWARD_SPECS.filter((spec) => normalizeGatewayPath(spec.path) === normalized);
  if (matches.length === 0) return null;
  if (method) {
    const hit = matches.find((spec) => spec.method.toUpperCase() === method.toUpperCase());
    if (hit) return hit;
  }
  return matches[0];
}

export function listGatewayOperations() {
  return FORWARD_SPECS.filter((spec) => spec.kind === "call" && spec.path).map((spec) => ({
    operation: spec.id,
    aliases: Object.entries(OPERATION_ALIASES)
      .filter(([, id]) => id === spec.id)
      .map(([alias]) => alias),
    name: spec.name,
    group: spec.group,
    method: spec.method,
    path: spec.path,
    params: spec.fields
      .filter((field) => !field.key.startsWith("_"))
      .map((field) => ({
        key: field.key,
        type: field.type,
        required: Boolean(field.required),
        hint: field.hint ?? "",
      })),
  }));
}
