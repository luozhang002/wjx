import type { ApiSpec } from "./api-types";

export const CORE_APIS: ApiSpec[] = [
  {
    id: "token",
    group: "授权",
    name: "获取 Token",
    method: "POST",
    path: "/api/auth-server/oauth/access-token",
    desc: "appId / appSecret 从 .env.local 读取，这里不用再填。",
    kind: "token",
    fields: [],
    docPath: "docs/Authorization/GetToken",
  },
  {
    id: "refresh",
    group: "授权",
    name: "刷新 Token",
    method: "POST",
    path: "/api/auth-server/oauth/refresh",
    desc: "使用当前缓存的 refresh_token 续期。",
    kind: "refresh",
    fields: [],
    docPath: "docs/Authorization/RefreshToken",
  },
  {
    id: "generic",
    group: "调试",
    name: "通用请求",
    method: "POST",
    path: "",
    desc: "还没单独做成表单的接口，可以先用路径 + JSON Body 调试。",
    kind: "call",
    docPath: "docs/TestRequest/TestRequest",
    fields: [
      {
        key: "_method",
        label: "method",
        type: "select",
        required: true,
        defaultValue: "POST",
        options: [
          { value: "POST", label: "POST" },
          { value: "GET", label: "GET" },
        ],
      },
      {
        key: "_path",
        label: "path",
        type: "string",
        required: true,
        placeholder: "/pb/openapi/newad/sdTargets",
      },
      { key: "_body", label: "body", type: "json", placeholder: "{}" },
    ],
  },
];
