import type { ApiSpec } from "./api-types";

export const AD_APIS: ApiSpec[] = [
  {
    "id": "spCampaignReports",
    "group": "广告报告",
    "name": "SP广告活动报表",
    "method": "POST",
    "path": "/pb/openapi/newad/spCampaignReports",
    "desc": "SP广告活动报表",
    "kind": "call",
    "fields": [
      {
        "key": "sid",
        "label": "sid",
        "type": "number",
        "required": true,
        "hint": "店铺id ，对应接口对应字段【sid】",
        "placeholder": "109"
      },
      {
        "key": "profile_id",
        "label": "profile_id",
        "type": "number",
        "hint": "VC广告店铺profile_id，对应接口对应字段【profile_id】，sid跟profile_id其中一个必填",
        "placeholder": "123456"
      },
      {
        "key": "report_date",
        "label": "report_date",
        "type": "string",
        "required": true,
        "hint": "报告日期，格式：Y-m-d",
        "placeholder": "2022-06-01"
      },
      {
        "key": "show_detail",
        "label": "show_detail",
        "type": "number",
        "hint": "是否展示完整归因期信息【默认0】：0 否，1 是",
        "defaultValue": "0",
        "placeholder": "1"
      },
      {
        "key": "offset",
        "label": "offset",
        "type": "number",
        "hint": "分页偏移量，默认0",
        "defaultValue": "0",
        "placeholder": "0"
      },
      {
        "key": "length",
        "label": "length",
        "type": "number",
        "hint": "分页长度，默认15",
        "defaultValue": "15",
        "placeholder": "15"
      }
    ],
    "headers": {
      "X-API-VERSION": "2"
    },
    "docPath": "docs/newAd/report/spCampaignReports"
  },
  {
    "id": "campaignPlacementReports",
    "group": "广告报告",
    "name": "SP广告位报告",
    "method": "POST",
    "path": "/pb/openapi/newad/campaignPlacementReports",
    "desc": "SP广告位报告",
    "kind": "call",
    "fields": [
      {
        "key": "sid",
        "label": "sid",
        "type": "number",
        "required": true,
        "hint": "店铺id ，对应接口对应字段【sid】",
        "placeholder": "109"
      },
      {
        "key": "profile_id",
        "label": "profile_id",
        "type": "number",
        "hint": "VC广告店铺profile_id，对应接口对应字段【profile_id】，sid跟profile_id其中一个必填",
        "placeholder": "123456"
      },
      {
        "key": "report_date",
        "label": "report_date",
        "type": "string",
        "required": true,
        "hint": "报表日期，格式：Y-m-d",
        "placeholder": "2022-06-01"
      },
      {
        "key": "show_detail",
        "label": "show_detail",
        "type": "number",
        "hint": "是否展示完整归因期信息【默认0】：0 否，1 是",
        "defaultValue": "0",
        "placeholder": "1"
      },
      {
        "key": "offset",
        "label": "offset",
        "type": "number",
        "hint": "分页偏移量，默认0",
        "defaultValue": "0",
        "placeholder": "0"
      },
      {
        "key": "length",
        "label": "length",
        "type": "number",
        "hint": "分页长度，默认15",
        "defaultValue": "15",
        "placeholder": "15"
      }
    ],
    "headers": {
      "X-API-VERSION": "2"
    },
    "docPath": "docs/newAd/report/campaignPlacementReports"
  },
  {
    "id": "spAdGroupReports",
    "group": "广告报告",
    "name": "SP广告组报表",
    "method": "POST",
    "path": "/pb/openapi/newad/spAdGroupReports",
    "desc": "SP广告组报表",
    "kind": "call",
    "fields": [
      {
        "key": "sid",
        "label": "sid",
        "type": "number",
        "required": true,
        "hint": "店铺id ，对应接口对应字段【sid】",
        "placeholder": "109"
      },
      {
        "key": "profile_id",
        "label": "profile_id",
        "type": "number",
        "hint": "VC广告店铺profile_id，对应接口对应字段【profile_id】，sid跟profile_id其中一个必填",
        "placeholder": "123456"
      },
      {
        "key": "report_date",
        "label": "report_date",
        "type": "string",
        "required": true,
        "hint": "报告日期，格式：Y-m-d",
        "placeholder": "2022-06-01"
      },
      {
        "key": "show_detail",
        "label": "show_detail",
        "type": "number",
        "hint": "是否展示完整归因期信息【默认0】：0 否，1 是",
        "defaultValue": "0",
        "placeholder": "1"
      },
      {
        "key": "offset",
        "label": "offset",
        "type": "number",
        "hint": "分页偏移量，默认0",
        "defaultValue": "0",
        "placeholder": "0"
      },
      {
        "key": "length",
        "label": "length",
        "type": "number",
        "hint": "分页长度，默认15",
        "defaultValue": "15",
        "placeholder": "15"
      }
    ],
    "headers": {
      "X-API-VERSION": "2"
    },
    "docPath": "docs/newAd/report/spAdGroupReports"
  },
  {
    "id": "spProductAdReports",
    "group": "广告报告",
    "name": "SP广告商品报表",
    "method": "POST",
    "path": "/pb/openapi/newad/spProductAdReports",
    "desc": "SP广告商品报表",
    "kind": "call",
    "fields": [
      {
        "key": "sid",
        "label": "sid",
        "type": "number",
        "required": true,
        "hint": "店铺id ，对应接口对应字段【sid】",
        "placeholder": "109"
      },
      {
        "key": "profile_id",
        "label": "profile_id",
        "type": "number",
        "hint": "VC广告店铺profile_id，对应接口对应字段【profile_id】，sid跟profile_id其中一个必填",
        "placeholder": "123456"
      },
      {
        "key": "report_date",
        "label": "report_date",
        "type": "string",
        "required": true,
        "hint": "报告日期，格式：Y-m-d",
        "placeholder": "2022-06-01"
      },
      {
        "key": "show_detail",
        "label": "show_detail",
        "type": "number",
        "hint": "是否展示完整归因期信息【默认0】：0 否，1 是",
        "defaultValue": "0",
        "placeholder": "1"
      },
      {
        "key": "offset",
        "label": "offset",
        "type": "number",
        "hint": "分页偏移量，默认0",
        "defaultValue": "0",
        "placeholder": "0"
      },
      {
        "key": "length",
        "label": "length",
        "type": "number",
        "hint": "分页长度，默认15",
        "defaultValue": "15",
        "placeholder": "15"
      }
    ],
    "headers": {
      "X-API-VERSION": "2"
    },
    "docPath": "docs/newAd/report/spProductAdReports"
  },
  {
    "id": "spKeywordReports",
    "group": "广告报告",
    "name": "SP关键词报表",
    "method": "POST",
    "path": "/pb/openapi/newad/spKeywordReports",
    "desc": "SP关键词报表",
    "kind": "call",
    "fields": [
      {
        "key": "sid",
        "label": "sid",
        "type": "number",
        "required": true,
        "hint": "店铺id ，对应接口对应字段【sid】",
        "placeholder": "109"
      },
      {
        "key": "profile_id",
        "label": "profile_id",
        "type": "number",
        "hint": "VC广告店铺profile_id，对应接口对应字段【profile_id】，sid跟profile_id其中一个必填",
        "placeholder": "123456"
      },
      {
        "key": "report_date",
        "label": "report_date",
        "type": "string",
        "required": true,
        "hint": "报告日期，格式：Y-m-d",
        "placeholder": "2022-06-01"
      },
      {
        "key": "show_detail",
        "label": "show_detail",
        "type": "number",
        "hint": "是否展示完整归因期信息【默认0】：0 否，1 是",
        "defaultValue": "0",
        "placeholder": "1"
      },
      {
        "key": "offset",
        "label": "offset",
        "type": "number",
        "hint": "分页偏移量，默认0",
        "defaultValue": "0",
        "placeholder": "0"
      },
      {
        "key": "length",
        "label": "length",
        "type": "number",
        "hint": "分页长度，默认15",
        "defaultValue": "15",
        "placeholder": "15"
      }
    ],
    "headers": {
      "X-API-VERSION": "2"
    },
    "docPath": "docs/newAd/report/spKeywordReports"
  },
  {
    "id": "spTargetReports",
    "group": "广告报告",
    "name": "SP商品定位报表",
    "method": "POST",
    "path": "/pb/openapi/newad/spTargetReports",
    "desc": "SP商品定位报表",
    "kind": "call",
    "fields": [
      {
        "key": "sid",
        "label": "sid",
        "type": "number",
        "required": true,
        "hint": "店铺id ，对应接口对应字段【sid】",
        "placeholder": "109"
      },
      {
        "key": "profile_id",
        "label": "profile_id",
        "type": "number",
        "hint": "VC广告店铺profile_id，对应接口对应字段【profile_id】，sid跟profile_id其中一个必填",
        "placeholder": "123456"
      },
      {
        "key": "report_date",
        "label": "report_date",
        "type": "string",
        "required": true,
        "hint": "报告日期，格式：Y-m-d",
        "placeholder": "2023-06-01"
      },
      {
        "key": "show_detail",
        "label": "show_detail",
        "type": "number",
        "hint": "是否展示完整归因期信息【默认0】：0 否，1 是",
        "defaultValue": "0",
        "placeholder": "1"
      },
      {
        "key": "offset",
        "label": "offset",
        "type": "number",
        "hint": "分页偏移量，默认0",
        "defaultValue": "0",
        "placeholder": "0"
      },
      {
        "key": "length",
        "label": "length",
        "type": "number",
        "hint": "分页长度，默认15",
        "defaultValue": "15",
        "placeholder": "15"
      }
    ],
    "headers": {
      "X-API-VERSION": "2"
    },
    "docPath": "docs/newAd/report/spTargetReports"
  },
  {
    "id": "asinReports",
    "group": "广告报告",
    "name": "SP已购买商品报表",
    "method": "POST",
    "path": "/pb/openapi/newad/asinReports",
    "desc": "SP已购买商品报表",
    "kind": "call",
    "fields": [
      {
        "key": "sid",
        "label": "sid",
        "type": "number",
        "hint": "店铺id ，对应接口对应字段【sid】，sid跟profile_id其中一个必填",
        "placeholder": "109"
      },
      {
        "key": "profile_id",
        "label": "profile_id",
        "type": "number",
        "hint": "VC广告店铺profile_id，对应接口对应字段【profile_id】，sid跟profile_id其中一个必填",
        "placeholder": "123456"
      },
      {
        "key": "report_date",
        "label": "report_date",
        "type": "string",
        "required": true,
        "hint": "报表日期，格式：Y-m-d",
        "placeholder": "2022-06-01"
      },
      {
        "key": "show_detail",
        "label": "show_detail",
        "type": "number",
        "hint": "是否展示完整归因期信息【默认0】：0 否，1 是",
        "defaultValue": "0",
        "placeholder": "1"
      },
      {
        "key": "offset",
        "label": "offset",
        "type": "number",
        "hint": "分页偏移量，默认0",
        "defaultValue": "0",
        "placeholder": "0"
      },
      {
        "key": "length",
        "label": "length",
        "type": "number",
        "hint": "分页长度，默认15",
        "defaultValue": "15",
        "placeholder": "15"
      }
    ],
    "headers": {
      "X-API-VERSION": "2"
    },
    "docPath": "docs/newAd/report/asinReports"
  },
  {
    "id": "queryWordReports",
    "group": "广告报告",
    "name": "SP用户搜索词报表",
    "method": "POST",
    "path": "/pb/openapi/newad/queryWordReports",
    "desc": "SP用户搜索词报表",
    "kind": "call",
    "fields": [
      {
        "key": "sid",
        "label": "sid",
        "type": "number",
        "required": true,
        "hint": "店铺id ，对应接口对应字段【sid】",
        "placeholder": "109"
      },
      {
        "key": "profile_id",
        "label": "profile_id",
        "type": "number",
        "hint": "VC广告店铺profile_id，对应接口对应字段【profile_id】，sid跟profile_id其中一个必填",
        "placeholder": "123456"
      },
      {
        "key": "report_date",
        "label": "report_date",
        "type": "string",
        "required": true,
        "hint": "报表日期",
        "placeholder": "2022-06-01"
      },
      {
        "key": "show_detail",
        "label": "show_detail",
        "type": "number",
        "hint": "是否展示完整归因期信息【默认0】：0 否，1 是",
        "defaultValue": "0",
        "placeholder": "1"
      },
      {
        "key": "target_type",
        "label": "target_type",
        "type": "string",
        "required": true,
        "hint": "投放类型【默认 keyword】： keyword 关键词 target 商品投放，SP关键词组的搜索词，也通过此参数进行获取。",
        "defaultValue": "keyword",
        "placeholder": "keyword"
      },
      {
        "key": "offset",
        "label": "offset",
        "type": "number",
        "hint": "分页偏移量，默认0",
        "defaultValue": "0",
        "placeholder": "0"
      },
      {
        "key": "length",
        "label": "length",
        "type": "number",
        "hint": "分页条数，默认15",
        "defaultValue": "15",
        "placeholder": "15"
      }
    ],
    "headers": {
      "X-API-VERSION": "2"
    },
    "docPath": "docs/newAd/report/queryWordReports"
  },
  {
    "id": "hsaCampaignReports",
    "group": "广告报告",
    "name": "SB广告活动报表",
    "method": "POST",
    "path": "/pb/openapi/newad/hsaCampaignReports",
    "desc": "SB广告活动报表",
    "kind": "call",
    "fields": [
      {
        "key": "sid",
        "label": "sid",
        "type": "number",
        "required": true,
        "hint": "店铺id ，对应接口对应字段【sid】",
        "placeholder": "1009"
      },
      {
        "key": "profile_id",
        "label": "profile_id",
        "type": "number",
        "hint": "VC广告店铺profile_id，对应接口对应字段【profile_id】，sid跟profile_id其中一个必填",
        "placeholder": "123456"
      },
      {
        "key": "report_date",
        "label": "report_date",
        "type": "string",
        "required": true,
        "hint": "报表日期，格式：Y-m-d",
        "placeholder": "2022-06-01"
      },
      {
        "key": "offset",
        "label": "offset",
        "type": "number",
        "hint": "分页偏移量，默认0",
        "defaultValue": "0",
        "placeholder": "0"
      },
      {
        "key": "length",
        "label": "length",
        "type": "number",
        "hint": "分页长度，默认15",
        "defaultValue": "15",
        "placeholder": "15"
      }
    ],
    "headers": {
      "X-API-VERSION": "2"
    },
    "docPath": "docs/newAd/report/hsaCampaignReports"
  },
  {
    "id": "hsaCampaignPlacementReports",
    "group": "广告报告",
    "name": "SB广告活动-广告位报告",
    "method": "POST",
    "path": "/pb/openapi/newad/hsaCampaignPlacementReports",
    "desc": "SB广告活动-广告位报告",
    "kind": "call",
    "fields": [
      {
        "key": "sid",
        "label": "sid",
        "type": "number",
        "required": true,
        "hint": "店铺id ，对应接口对应字段【sid】",
        "placeholder": "109"
      },
      {
        "key": "profile_id",
        "label": "profile_id",
        "type": "number",
        "hint": "VC广告店铺profile_id，对应接口对应字段【profile_id】，sid跟profile_id其中一个必填",
        "placeholder": "123456"
      },
      {
        "key": "report_date",
        "label": "report_date",
        "type": "string",
        "required": true,
        "hint": "报表日期，格式：Y-m-d",
        "placeholder": "2022-06-01"
      },
      {
        "key": "offset",
        "label": "offset",
        "type": "number",
        "hint": "分页偏移量，默认0",
        "defaultValue": "0",
        "placeholder": "0"
      },
      {
        "key": "length",
        "label": "length",
        "type": "number",
        "hint": "分页长度，默认15",
        "defaultValue": "15",
        "placeholder": "15"
      }
    ],
    "headers": {
      "X-API-VERSION": "2"
    },
    "docPath": "docs/newAd/report/hsaCampaignPlacementReports"
  },
  {
    "id": "hsaAdGroupReports",
    "group": "广告报告",
    "name": "SB广告组报表",
    "method": "POST",
    "path": "/pb/openapi/newad/hsaAdGroupReports",
    "desc": "SB广告组报表",
    "kind": "call",
    "fields": [
      {
        "key": "sid",
        "label": "sid",
        "type": "number",
        "required": true,
        "hint": "店铺id ，对应接口对应字段【sid】",
        "placeholder": "109"
      },
      {
        "key": "profile_id",
        "label": "profile_id",
        "type": "number",
        "hint": "VC广告店铺profile_id，对应接口对应字段【profile_id】，sid跟profile_id其中一个必填",
        "placeholder": "123456"
      },
      {
        "key": "report_date",
        "label": "report_date",
        "type": "string",
        "required": true,
        "hint": "报表日期，格式：Y-m-d",
        "placeholder": "2022-06-01"
      },
      {
        "key": "offset",
        "label": "offset",
        "type": "number",
        "hint": "分页偏移量，默认0",
        "defaultValue": "0",
        "placeholder": "0"
      },
      {
        "key": "length",
        "label": "length",
        "type": "number",
        "hint": "分页长度，默认15",
        "defaultValue": "15",
        "placeholder": "15"
      }
    ],
    "headers": {
      "X-API-VERSION": "2"
    },
    "docPath": "docs/newAd/report/hsaAdGroupReports"
  },
  {
    "id": "listHsaTargetingReport",
    "group": "广告报告",
    "name": "SB广告的投放报告",
    "method": "POST",
    "path": "/pb/openapi/newad/listHsaTargetingReport",
    "desc": "SB广告的投放报告",
    "kind": "call",
    "fields": [
      {
        "key": "sid",
        "label": "sid",
        "type": "number",
        "required": true,
        "hint": "店铺id ，对应接口对应字段【sid】",
        "placeholder": "109"
      },
      {
        "key": "profile_id",
        "label": "profile_id",
        "type": "number",
        "hint": "VC广告店铺profile_id，对应接口对应字段【profile_id】，sid跟profile_id其中一个必填",
        "placeholder": "123456"
      },
      {
        "key": "sponsored_type",
        "label": "sponsored_type",
        "type": "string",
        "required": true,
        "hint": "广告类型： ALL",
        "placeholder": "ALL"
      },
      {
        "key": "target_type",
        "label": "target_type",
        "type": "string",
        "required": true,
        "hint": "投放类型： keyword producttarget ALL",
        "placeholder": "keyword"
      },
      {
        "key": "report_date",
        "label": "report_date",
        "type": "string",
        "required": true,
        "hint": "报告日期，格式：Y-m-d",
        "placeholder": "2022-06-01"
      },
      {
        "key": "offset",
        "label": "offset",
        "type": "number",
        "hint": "分页偏移量，默认0",
        "defaultValue": "0",
        "placeholder": "0"
      },
      {
        "key": "length",
        "label": "length",
        "type": "number",
        "hint": "分页长度，默认10",
        "defaultValue": "15",
        "placeholder": "10"
      }
    ],
    "headers": {
      "X-API-VERSION": "2"
    },
    "docPath": "docs/newAd/report/listHsaTargetingReport"
  },
  {
    "id": "hsaQueryWordReports",
    "group": "广告报告",
    "name": "SB用户搜索词报表",
    "method": "POST",
    "path": "/pb/openapi/newad/hsaQueryWordReports",
    "desc": "SB用户搜索词报表",
    "kind": "call",
    "fields": [
      {
        "key": "sid",
        "label": "sid",
        "type": "number",
        "hint": "店铺id ，对应接口对应字段【sid】，sid跟profile_id其中一个必填",
        "placeholder": "109"
      },
      {
        "key": "profile_id",
        "label": "profile_id",
        "type": "number",
        "hint": "VC广告店铺profile_id，对应接口对应字段【profile_id】，sid跟profile_id其中一个必填",
        "placeholder": "123456"
      },
      {
        "key": "report_date",
        "label": "report_date",
        "type": "string",
        "required": true,
        "hint": "报表日期",
        "placeholder": "2022-06-01"
      },
      {
        "key": "target_type",
        "label": "target_type",
        "type": "string",
        "hint": "投放类型【默认 keyword】：keyword 关键词，target 商品投放",
        "placeholder": "keyword"
      },
      {
        "key": "nextToken",
        "label": "nextToken",
        "type": "string",
        "hint": "游标翻页，首次请求不传，后续传上次响应中的 nextToken，和 offset 二选一",
        "placeholder": "MQ=="
      },
      {
        "key": "offset",
        "label": "offset",
        "type": "number",
        "hint": "分页偏移量，默认0，和 nextToken 二选一",
        "defaultValue": "0",
        "placeholder": "0"
      },
      {
        "key": "length",
        "label": "length",
        "type": "number",
        "hint": "分页条数，默认15",
        "defaultValue": "15",
        "placeholder": "15"
      }
    ],
    "headers": {
      "X-API-VERSION": "2"
    },
    "docPath": "docs/newAd/report/hsaQueryWordReports"
  },
  {
    "id": "hsaPurchasedAsinReports",
    "group": "广告报告",
    "name": "SB广告归因于广告的购买报告",
    "method": "POST",
    "path": "/pb/openapi/newad/hsaPurchasedAsinReports",
    "desc": "SB广告归因于广告的购买报告",
    "kind": "call",
    "fields": [
      {
        "key": "sid",
        "label": "sid",
        "type": "number",
        "required": true,
        "hint": "店铺id ，对应接口对应字段【sid】",
        "placeholder": "109"
      },
      {
        "key": "profile_id",
        "label": "profile_id",
        "type": "number",
        "hint": "VC广告店铺profile_id，对应接口对应字段【profile_id】，sid跟profile_id其中一个必填",
        "placeholder": "123456"
      },
      {
        "key": "report_date",
        "label": "report_date",
        "type": "string",
        "required": true,
        "hint": "报告日期，格式：Y-m-d",
        "placeholder": "2022-06-01"
      },
      {
        "key": "offset",
        "label": "offset",
        "type": "number",
        "hint": "分页偏移量，默认0",
        "defaultValue": "0",
        "placeholder": "0"
      },
      {
        "key": "length",
        "label": "length",
        "type": "number",
        "hint": "分页长度，默认15",
        "defaultValue": "15",
        "placeholder": "15"
      }
    ],
    "headers": {
      "X-API-VERSION": "2"
    },
    "docPath": "docs/newAd/report/hsaPurchasedAsinReports"
  },
  {
    "id": "listHsaProductAdReport",
    "group": "广告报告",
    "name": "SB广告创意报告",
    "method": "POST",
    "path": "/pb/openapi/newad/listHsaProductAdReport",
    "desc": "SB广告创意报告",
    "kind": "call",
    "fields": [],
    "docPath": "docs/newAd/report/listHsaProductAdReport"
  },
  {
    "id": "listHsaKeywordPlacementReport",
    "group": "广告报告",
    "name": "SB关键词-广告位报告",
    "method": "POST",
    "path": "/pb/openapi/newad/listHsaKeywordPlacementReport",
    "desc": "SB关键词-广告位报告",
    "kind": "call",
    "fields": [
      {
        "key": "sid",
        "label": "sid",
        "type": "number",
        "required": true,
        "hint": "店铺id ，对应接口对应字段【sid】",
        "placeholder": "109"
      },
      {
        "key": "profile_id",
        "label": "profile_id",
        "type": "number",
        "hint": "VC广告店铺profile_id，对应接口对应字段【profile_id】，sid跟profile_id其中一个必填",
        "placeholder": "123456"
      },
      {
        "key": "sponsored_type",
        "label": "sponsored_type",
        "type": "string",
        "required": true,
        "hint": "广告类型： ALL",
        "placeholder": "ALL"
      },
      {
        "key": "target_type",
        "label": "target_type",
        "type": "string",
        "required": true,
        "hint": "投放类型： keyword",
        "placeholder": "keyword"
      },
      {
        "key": "report_date",
        "label": "report_date",
        "type": "string",
        "required": true,
        "hint": "报告日期，格式：Y-m-d",
        "placeholder": "2022-06-01"
      },
      {
        "key": "offset",
        "label": "offset",
        "type": "number",
        "hint": "分页偏移量，默认0",
        "defaultValue": "0",
        "placeholder": "0"
      },
      {
        "key": "length",
        "label": "length",
        "type": "number",
        "hint": "分页长度，默认15",
        "defaultValue": "15",
        "placeholder": "15"
      }
    ],
    "headers": {
      "X-API-VERSION": "2"
    },
    "docPath": "docs/newAd/report/listHsaKeywordPlacementReport"
  },
  {
    "id": "sdCampaignReports",
    "group": "广告报告",
    "name": "SD广告活动报表",
    "method": "POST",
    "path": "/pb/openapi/newad/sdCampaignReports",
    "desc": "SD广告活动报表",
    "kind": "call",
    "fields": [
      {
        "key": "sid",
        "label": "sid",
        "type": "number",
        "required": true,
        "hint": "店铺id ，对应接口对应字段【sid】",
        "placeholder": "109"
      },
      {
        "key": "profile_id",
        "label": "profile_id",
        "type": "number",
        "hint": "VC广告店铺profile_id，对应接口对应字段【profile_id】，sid跟profile_id其中一个必填",
        "placeholder": "123456"
      },
      {
        "key": "report_date",
        "label": "report_date",
        "type": "string",
        "required": true,
        "hint": "报告日期，格式：Y-m-d",
        "placeholder": "2022-06-01"
      },
      {
        "key": "show_detail",
        "label": "show_detail",
        "type": "number",
        "hint": "是否展示完整归因期信息【默认0】：0 否，1 是",
        "defaultValue": "0",
        "placeholder": "1"
      },
      {
        "key": "offset",
        "label": "offset",
        "type": "number",
        "hint": "分页偏移量，默认0",
        "defaultValue": "0",
        "placeholder": "0"
      },
      {
        "key": "length",
        "label": "length",
        "type": "number",
        "hint": "分页长度，默认15",
        "defaultValue": "15",
        "placeholder": "15"
      }
    ],
    "headers": {
      "X-API-VERSION": "2"
    },
    "docPath": "docs/newAd/report/sdCampaignReports"
  },
  {
    "id": "sdAdGroupReports",
    "group": "广告报告",
    "name": "SD广告组报表",
    "method": "POST",
    "path": "/pb/openapi/newad/sdAdGroupReports",
    "desc": "SD广告组报表",
    "kind": "call",
    "fields": [
      {
        "key": "sid",
        "label": "sid",
        "type": "number",
        "required": true,
        "hint": "店铺id ，对应接口对应字段【sid】",
        "placeholder": "109"
      },
      {
        "key": "profile_id",
        "label": "profile_id",
        "type": "number",
        "hint": "VC广告店铺profile_id，对应接口对应字段【profile_id】，sid跟profile_id其中一个必填",
        "placeholder": "123456"
      },
      {
        "key": "report_date",
        "label": "report_date",
        "type": "string",
        "required": true,
        "hint": "报告日期，格式：Y-m-d",
        "placeholder": "2022-06-01"
      },
      {
        "key": "show_detail",
        "label": "show_detail",
        "type": "number",
        "hint": "是否展示完整归因期信息【默认0】：0 否，1 是",
        "defaultValue": "0",
        "placeholder": "1"
      },
      {
        "key": "offset",
        "label": "offset",
        "type": "number",
        "hint": "分页偏移量，默认0",
        "defaultValue": "0",
        "placeholder": "0"
      },
      {
        "key": "length",
        "label": "length",
        "type": "number",
        "hint": "分页长度，默认15",
        "defaultValue": "15",
        "placeholder": "15"
      }
    ],
    "headers": {
      "X-API-VERSION": "2"
    },
    "docPath": "docs/newAd/report/sdAdGroupReports"
  },
  {
    "id": "sdProductAdReports",
    "group": "广告报告",
    "name": "SD广告商品报表",
    "method": "POST",
    "path": "/pb/openapi/newad/sdProductAdReports",
    "desc": "SD广告商品报表",
    "kind": "call",
    "fields": [
      {
        "key": "sid",
        "label": "sid",
        "type": "number",
        "required": true,
        "hint": "店铺id ，对应接口对应字段【sid】",
        "placeholder": "109"
      },
      {
        "key": "profile_id",
        "label": "profile_id",
        "type": "number",
        "hint": "VC广告店铺profile_id，对应接口对应字段【profile_id】，sid跟profile_id其中一个必填",
        "placeholder": "123456"
      },
      {
        "key": "report_date",
        "label": "report_date",
        "type": "string",
        "required": true,
        "hint": "报告日期，格式：Y-m-d",
        "placeholder": "2022-06-01"
      },
      {
        "key": "show_detail",
        "label": "show_detail",
        "type": "number",
        "hint": "是否展示完整归因期信息【默认0】：0 否，1 是",
        "defaultValue": "0",
        "placeholder": "1"
      },
      {
        "key": "offset",
        "label": "offset",
        "type": "number",
        "hint": "分页偏移量，默认0",
        "defaultValue": "0",
        "placeholder": "0"
      },
      {
        "key": "length",
        "label": "length",
        "type": "number",
        "hint": "分页长度，默认15",
        "defaultValue": "15",
        "placeholder": "15"
      }
    ],
    "headers": {
      "X-API-VERSION": "2"
    },
    "docPath": "docs/newAd/report/sdProductAdReports"
  },
  {
    "id": "sdTargetReports",
    "group": "广告报告",
    "name": "SD商品定位报表",
    "method": "POST",
    "path": "/pb/openapi/newad/sdTargetReports",
    "desc": "SD商品定位报表",
    "kind": "call",
    "fields": [
      {
        "key": "sid",
        "label": "sid",
        "type": "number",
        "required": true,
        "hint": "店铺id ，对应接口对应字段【sid】",
        "placeholder": "109"
      },
      {
        "key": "profile_id",
        "label": "profile_id",
        "type": "number",
        "hint": "VC广告店铺profile_id，对应接口对应字段【profile_id】，sid跟profile_id其中一个必填",
        "placeholder": "123456"
      },
      {
        "key": "report_date",
        "label": "report_date",
        "type": "string",
        "required": true,
        "hint": "报告日期，格式：Y-m-d",
        "placeholder": "2022-06-01"
      },
      {
        "key": "offset",
        "label": "offset",
        "type": "number",
        "hint": "分页偏移量，默认0",
        "defaultValue": "0",
        "placeholder": "0"
      },
      {
        "key": "length",
        "label": "length",
        "type": "number",
        "hint": "分页长度，默认15",
        "defaultValue": "15",
        "placeholder": "15"
      }
    ],
    "headers": {
      "X-API-VERSION": "2"
    },
    "docPath": "docs/newAd/report/sdTargetReports"
  },
  {
    "id": "sdAsinReports",
    "group": "广告报告",
    "name": "SD已购买商品报表",
    "method": "POST",
    "path": "/pb/openapi/newad/sdAsinReports",
    "desc": "SD已购买商品报表",
    "kind": "call",
    "fields": [
      {
        "key": "sid",
        "label": "sid",
        "type": "number",
        "required": true,
        "hint": "店铺id ，对应接口对应字段【sid】",
        "placeholder": "109"
      },
      {
        "key": "profile_id",
        "label": "profile_id",
        "type": "number",
        "hint": "VC广告店铺profile_id，对应接口对应字段【profile_id】，sid跟profile_id其中一个必填",
        "placeholder": "123456"
      },
      {
        "key": "report_date",
        "label": "report_date",
        "type": "string",
        "required": true,
        "hint": "报表日期，格式：Y-m-d",
        "placeholder": "2022-06-01"
      },
      {
        "key": "show_detail",
        "label": "show_detail",
        "type": "number",
        "hint": "是否展示完整归因期信息【默认0】：0 否，1 是",
        "defaultValue": "0",
        "placeholder": "1"
      },
      {
        "key": "offset",
        "label": "offset",
        "type": "number",
        "hint": "分页偏移量，默认0",
        "defaultValue": "0",
        "placeholder": "0"
      },
      {
        "key": "length",
        "label": "length",
        "type": "number",
        "hint": "分页长度，默认15",
        "defaultValue": "15",
        "placeholder": "15"
      }
    ],
    "headers": {
      "X-API-VERSION": "2"
    },
    "docPath": "docs/newAd/report/sdAsinReports"
  },
  {
    "id": "sdMatchTargetReports",
    "group": "广告报告",
    "name": "SD匹配的目标报表",
    "method": "POST",
    "path": "/pb/openapi/newad/sdMatchTargetReports",
    "desc": "SD匹配的目标报表",
    "kind": "call",
    "fields": [
      {
        "key": "sid",
        "label": "sid",
        "type": "number",
        "required": true,
        "hint": "店铺id ，对应接口对应字段【sid】",
        "placeholder": "109"
      },
      {
        "key": "profile_id",
        "label": "profile_id",
        "type": "number",
        "hint": "VC广告店铺profile_id，对应接口对应字段【profile_id】，sid跟profile_id其中一个必填",
        "placeholder": "123456"
      },
      {
        "key": "report_date",
        "label": "report_date",
        "type": "string",
        "required": true,
        "hint": "报表日期",
        "placeholder": "2022-06-01"
      },
      {
        "key": "show_detail",
        "label": "show_detail",
        "type": "number",
        "hint": "是否展示完整归因期信息【默认0】：0 否，1 是",
        "defaultValue": "0",
        "placeholder": "1"
      },
      {
        "key": "offset",
        "label": "offset",
        "type": "number",
        "hint": "分页偏移量，默认0",
        "defaultValue": "0",
        "placeholder": "0"
      },
      {
        "key": "length",
        "label": "length",
        "type": "number",
        "hint": "分页条数，默认15",
        "defaultValue": "15",
        "placeholder": "15"
      }
    ],
    "headers": {
      "X-API-VERSION": "2"
    },
    "docPath": "docs/newAd/report/sdMatchTargetReports"
  },
  {
    "id": "spCampaignHourData",
    "group": "广告小时数据",
    "name": "SP广告活动小时数据",
    "method": "POST",
    "path": "/pb/openapi/newad/spCampaignHourData",
    "desc": "SP广告活动小时数据",
    "kind": "call",
    "fields": [
      {
        "key": "report_date",
        "label": "report_date",
        "type": "string",
        "required": true,
        "hint": "报告日期，格式：Y-m-d 只能查询最近60天",
        "placeholder": "2024-05-25"
      },
      {
        "key": "campaign_id",
        "label": "campaign_id",
        "type": "number",
        "required": true,
        "hint": "广告活动id",
        "placeholder": "67532229161080"
      }
    ],
    "docPath": "docs/newAd/report/spCampaignHourData"
  },
  {
    "id": "spAdPlacementHourData",
    "group": "广告小时数据",
    "name": "SP广告位小时数据",
    "method": "POST",
    "path": "/pb/openapi/newad/spAdPlacementHourData",
    "desc": "SP广告位小时数据",
    "kind": "call",
    "fields": [],
    "docPath": "docs/newAd/report/spAdPlacementHourData"
  },
  {
    "id": "spAdGroupHourData",
    "group": "广告小时数据",
    "name": "SP广告组小时数据",
    "method": "POST",
    "path": "/pb/openapi/newad/spAdGroupHourData",
    "desc": "SP广告组小时数据",
    "kind": "call",
    "fields": [
      {
        "key": "report_date",
        "label": "report_date",
        "type": "string",
        "required": true,
        "hint": "报告日期，格式：Y-m-d 只能查询最近60天",
        "placeholder": "2024-05-25"
      },
      {
        "key": "campaign_id",
        "label": "campaign_id",
        "type": "number",
        "required": true,
        "hint": "广告活动id",
        "placeholder": "422580734640943"
      }
    ],
    "docPath": "docs/newAd/report/spAdGroupHourData"
  },
  {
    "id": "spAdvertiseHourData",
    "group": "广告小时数据",
    "name": "SP广告小时数据",
    "method": "POST",
    "path": "/pb/openapi/newad/spAdvertiseHourData",
    "desc": "SP广告小时数据",
    "kind": "call",
    "fields": [
      {
        "key": "report_date",
        "label": "report_date",
        "type": "string",
        "required": true,
        "hint": "报告日期，格式：Y-m-d 只能查询最近60天",
        "placeholder": "2024-05-25"
      },
      {
        "key": "campaign_id",
        "label": "campaign_id",
        "type": "number",
        "required": true,
        "hint": "广告活动id",
        "placeholder": "93889904442110"
      },
      {
        "key": "agg_dimension",
        "label": "agg_dimension",
        "type": "string",
        "required": true,
        "hint": "聚合维度: ad 广告维度 both_ad_target 广告+投放维度",
        "placeholder": "both_ad_target"
      }
    ],
    "docPath": "docs/newAd/report/spAdvertiseHourData"
  },
  {
    "id": "spTargetHourData",
    "group": "广告小时数据",
    "name": "SP投放小时数据",
    "method": "POST",
    "path": "/pb/openapi/newad/spTargetHourData",
    "desc": "SP投放小时数据",
    "kind": "call",
    "fields": [
      {
        "key": "report_date",
        "label": "report_date",
        "type": "string",
        "required": true,
        "hint": "报告日期，格式：Y-m-d 只能查询最近60天",
        "placeholder": "2024-05-25"
      },
      {
        "key": "campaign_id",
        "label": "campaign_id",
        "type": "number",
        "required": true,
        "hint": "广告活动id",
        "placeholder": "532580134831120"
      },
      {
        "key": "agg_dimension",
        "label": "agg_dimension",
        "type": "string",
        "required": true,
        "hint": "聚合维度: target 投放维度 both_ad_target 广告+投放维度 both_target_placement 投放+广告位placement维度",
        "placeholder": "both_ad_target"
      }
    ],
    "docPath": "docs/newAd/report/spTargetHourData"
  },
  {
    "id": "sbCampaignHourData",
    "group": "广告小时数据",
    "name": "SB广告活动小时数据",
    "method": "POST",
    "path": "/pb/openapi/newad/sbCampaignHourData",
    "desc": "SB广告活动小时数据",
    "kind": "call",
    "fields": [
      {
        "key": "report_date",
        "label": "report_date",
        "type": "string",
        "required": true,
        "hint": "报告日期，格式：Y-m-d 只能查询最近60天",
        "placeholder": "2024-05-27"
      },
      {
        "key": "campaign_id",
        "label": "campaign_id",
        "type": "number",
        "required": true,
        "hint": "广告活动id",
        "placeholder": "383853867728174"
      }
    ],
    "docPath": "docs/newAd/report/sbCampaignHourData"
  },
  {
    "id": "sbAdGroupHourData",
    "group": "广告小时数据",
    "name": "SB广告组小时数据",
    "method": "POST",
    "path": "/pb/openapi/newad/sbAdGroupHourData",
    "desc": "SB广告组小时数据",
    "kind": "call",
    "fields": [
      {
        "key": "report_date",
        "label": "report_date",
        "type": "string",
        "required": true,
        "hint": "报告日期，格式：Y-m-d 只能查询最近60天",
        "placeholder": "2024-05-27"
      },
      {
        "key": "campaign_id",
        "label": "campaign_id",
        "type": "number",
        "required": true,
        "hint": "广告活动id",
        "placeholder": "376330797186894"
      }
    ],
    "docPath": "docs/newAd/report/sbAdGroupHourData"
  },
  {
    "id": "sbTargetHourData",
    "group": "广告小时数据",
    "name": "SB投放小时数据",
    "method": "POST",
    "path": "/pb/openapi/newad/sbTargetHourData",
    "desc": "SB投放小时数据",
    "kind": "call",
    "fields": [
      {
        "key": "report_date",
        "label": "report_date",
        "type": "string",
        "required": true,
        "hint": "报告日期，格式：Y-m-d 只能查询最近60天",
        "placeholder": "2024-05-27"
      },
      {
        "key": "campaign_id",
        "label": "campaign_id",
        "type": "number",
        "required": true,
        "hint": "广告活动id",
        "placeholder": "376330797186894"
      },
      {
        "key": "agg_dimension",
        "label": "agg_dimension",
        "type": "string",
        "required": true,
        "hint": "聚合维度： target 投放",
        "placeholder": "target"
      }
    ],
    "docPath": "docs/newAd/report/sbTargetHourData"
  },
  {
    "id": "sbAdPlacementHourData",
    "group": "广告小时数据",
    "name": "SB广告位小时数据",
    "method": "POST",
    "path": "/pb/openapi/newad/sbAdPlacementHourData",
    "desc": "SB广告位小时数据",
    "kind": "call",
    "fields": [
      {
        "key": "report_date",
        "label": "report_date",
        "type": "string",
        "required": true,
        "hint": "报告日期，格式：Y-m-d 只能查询最近60天",
        "placeholder": "2024-05-27"
      },
      {
        "key": "campaign_id",
        "label": "campaign_id",
        "type": "number",
        "required": true,
        "hint": "广告活动id",
        "placeholder": "376330797186894"
      }
    ],
    "docPath": "docs/newAd/report/sbAdPlacementHourData"
  },
  {
    "id": "sdCampaignHourData",
    "group": "广告小时数据",
    "name": "SD广告活动小时数据",
    "method": "POST",
    "path": "/pb/openapi/newad/sdCampaignHourData",
    "desc": "SD广告活动小时数据",
    "kind": "call",
    "fields": [
      {
        "key": "report_date",
        "label": "report_date",
        "type": "string",
        "required": true,
        "hint": "报告日期，格式：Y-m-d 只能查询最近60天",
        "placeholder": "2024-05-27"
      },
      {
        "key": "campaign_id",
        "label": "campaign_id",
        "type": "number",
        "required": true,
        "hint": "广告活动id",
        "placeholder": "518010735332270"
      }
    ],
    "docPath": "docs/newAd/report/sdCampaignHourData"
  },
  {
    "id": "sdAdGroupHourData",
    "group": "广告小时数据",
    "name": "SD广告组小时数据",
    "method": "POST",
    "path": "/pb/openapi/newad/sdAdGroupHourData",
    "desc": "SD广告组小时数据",
    "kind": "call",
    "fields": [
      {
        "key": "report_date",
        "label": "report_date",
        "type": "string",
        "required": true,
        "hint": "报告日期，格式：Y-m-d 只能查询最近60天",
        "placeholder": "2024-05-27"
      },
      {
        "key": "campaign_id",
        "label": "campaign_id",
        "type": "number",
        "required": true,
        "hint": "广告活动id",
        "placeholder": "518010735332270"
      }
    ],
    "docPath": "docs/newAd/report/sdAdGroupHourData"
  },
  {
    "id": "sdAdvertiseHourData",
    "group": "广告小时数据",
    "name": "SD广告小时数据",
    "method": "POST",
    "path": "/pb/openapi/newad/sdAdvertiseHourData",
    "desc": "SD广告小时数据",
    "kind": "call",
    "fields": [
      {
        "key": "report_date",
        "label": "report_date",
        "type": "string",
        "required": true,
        "hint": "报告日期，格式：Y-m-d 只能查询最近60天",
        "placeholder": "2024-05-27"
      },
      {
        "key": "campaign_id",
        "label": "campaign_id",
        "type": "number",
        "required": true,
        "hint": "广告活动id",
        "placeholder": "275026731985726"
      },
      {
        "key": "agg_dimension",
        "label": "agg_dimension",
        "type": "string",
        "required": true,
        "hint": "聚合维度: ad 广告维度 both_ad_target 广告+投放维度",
        "placeholder": "ad"
      }
    ],
    "docPath": "docs/newAd/report/sdAdvertiseHourData"
  },
  {
    "id": "sdTargetHourData",
    "group": "广告小时数据",
    "name": "SD投放小时数据",
    "method": "POST",
    "path": "/pb/openapi/newad/sdTargetHourData",
    "desc": "SD投放小时数据",
    "kind": "call",
    "fields": [
      {
        "key": "report_date",
        "label": "report_date",
        "type": "string",
        "required": true,
        "hint": "报告日期，格式：Y-m-d 只能查询最近60天",
        "placeholder": "2024-05-27"
      },
      {
        "key": "campaign_id",
        "label": "campaign_id",
        "type": "number",
        "required": true,
        "hint": "广告活动id",
        "placeholder": "556888946538776"
      },
      {
        "key": "agg_dimension",
        "label": "agg_dimension",
        "type": "string",
        "required": true,
        "hint": "聚合维度: target 投放维度 both_ad_target 广告+投放维度",
        "placeholder": "target"
      }
    ],
    "docPath": "docs/newAd/report/sdTargetHourData"
  },
  {
    "id": "dspAdvertiserList",
    "group": "广告报告",
    "name": "查询DSP广告主列表",
    "method": "POST",
    "path": "/newad/dspAdvertiserList",
    "desc": "查询DSP广告主列表",
    "kind": "call",
    "fields": [
      {
        "key": "offset",
        "label": "offset",
        "type": "number",
        "hint": "分页起始值，服务端将其作为分页组件的 `current` 参数使用，默认 0",
        "defaultValue": "0",
        "placeholder": "0"
      },
      {
        "key": "length",
        "label": "length",
        "type": "number",
        "hint": "每页返回条数，默认 15",
        "defaultValue": "15",
        "placeholder": "15"
      }
    ],
    "docPath": "docs/newAd/report/dspAdvertiserList"
  },
  {
    "id": "dspReportOrderList",
    "group": "广告报告",
    "name": "查询DSP报告列表-订单",
    "method": "POST",
    "path": "/basicOpen/dspReport/order/list",
    "desc": "查询DSP报告列表-订单",
    "kind": "call",
    "fields": [
      {
        "key": "offset",
        "label": "offset",
        "type": "number",
        "hint": "分页偏移量，默认0",
        "defaultValue": "0",
        "placeholder": "0"
      },
      {
        "key": "length",
        "label": "length",
        "type": "number",
        "hint": "分页长度，默认20",
        "defaultValue": "15",
        "placeholder": "20"
      },
      {
        "key": "profile_id",
        "label": "profile_id",
        "type": "string",
        "hint": "亚马逊店铺数字id，接口对应字段【profile_id】。与dsp_advertiser_id必须且只能传一个",
        "placeholder": "4796787438420"
      },
      {
        "key": "dsp_advertiser_id",
        "label": "dsp_advertiser_id",
        "type": "number",
        "hint": "DSP广告主id，对应接口返回字段【advertiserId】；与profile_id必须且只能传一个",
        "placeholder": "1234567890"
      },
      {
        "key": "start_date",
        "label": "start_date",
        "type": "string",
        "required": true,
        "hint": "报告开始日期，双闭区间，格式：Y-m-d，时间间隔最长不超过90天",
        "placeholder": "2022-10-01"
      },
      {
        "key": "end_date",
        "label": "end_date",
        "type": "string",
        "required": true,
        "hint": "报告结束日期，双闭区间，格式：Y-m-d，时间间隔最长不超过90天",
        "placeholder": "2022-12-25"
      }
    ],
    "docPath": "docs/newAd/report/dspReportOrderList"
  },
  {
    "id": "ProductAnalysisList",
    "group": "广告报告",
    "name": "出单时段分析-产品",
    "method": "POST",
    "path": "/basicOpen/adReport/productOrderAnalysis/list",
    "desc": "出单时段分析-产品",
    "kind": "call",
    "fields": [
      {
        "key": "sid",
        "label": "sid",
        "type": "string",
        "required": true,
        "hint": "sid",
        "placeholder": "17"
      },
      {
        "key": "profile_id",
        "label": "profile_id",
        "type": "number",
        "hint": "VC广告店铺profile_id，对应接口对应字段【profile_id】，sid跟profile_id其中一个必填",
        "placeholder": "123456"
      },
      {
        "key": "sku",
        "label": "sku",
        "type": "json",
        "required": true,
        "hint": "msku最多10个",
        "placeholder": "[\"DEE-1020\",\"PEE-7\"]"
      },
      {
        "key": "start_date",
        "label": "start_date",
        "type": "string",
        "required": true,
        "hint": "开始日期，格式：Y-m-d",
        "placeholder": "2024-09-03"
      },
      {
        "key": "end_date",
        "label": "end_date",
        "type": "string",
        "required": true,
        "hint": "结束日期，格式：Y-m-d",
        "placeholder": "2024-09-16"
      },
      {
        "key": "group_type",
        "label": "group_type",
        "type": "string",
        "required": true,
        "hint": "时间维度 hourly 按小时 weekly 按周",
        "placeholder": "weekly"
      },
      {
        "key": "sponsored_type",
        "label": "sponsored_type",
        "type": "json",
        "hint": "广告类型 sp sd",
        "placeholder": "[\"sd\",\"sp\"]"
      }
    ],
    "docPath": "docs/newAd/report/ProductAnalysisList"
  },
  {
    "id": "newadsbDivideAsinReports",
    "group": "广告报告",
    "name": "SB分摊",
    "method": "POST",
    "path": "/pb/openapi/newad/sbDivideAsinReports",
    "desc": "SB分摊",
    "kind": "call",
    "fields": [
      {
        "key": "profile_id",
        "label": "profile_id",
        "type": "number",
        "required": true,
        "hint": "店铺profile_id",
        "placeholder": "123456"
      },
      {
        "key": "report_date",
        "label": "report_date",
        "type": "string",
        "required": true,
        "hint": "报告日期",
        "placeholder": "2025-02-01"
      },
      {
        "key": "offset",
        "label": "offset",
        "type": "number",
        "hint": "分页偏移量，默认0",
        "defaultValue": "0",
        "placeholder": "0"
      },
      {
        "key": "length",
        "label": "length",
        "type": "number",
        "hint": "分页长度，默认15",
        "defaultValue": "15",
        "placeholder": "1"
      },
      {
        "key": "next_token",
        "label": "next_token",
        "type": "string",
        "hint": "分页游标，上次分页结果中的next_token (第一次分页无需填写，当next_token和offset同时存在时以next_token为主",
        "placeholder": "MTAx"
      }
    ],
    "docPath": "docs/newAd/baseData/newadsbDivideAsinReports"
  },
  {
    "id": "AdAnalyzeKeyword",
    "group": "广告分析",
    "name": "广告分析-关键词分析",
    "method": "POST",
    "path": "/basicOpen/adReport/analyze/keyword",
    "desc": "以关键词文本（keywordText）为维度聚合 SP / SB 广告指标。支持通过 ASIN / MSKU 反查所关联广告组下的关键词、进行聚合。",
    "kind": "call",
    "fields": [
      {
        "key": "profileId",
        "label": "profileId",
        "type": "number",
        "hint": "广告Profile ID，与sid二选一必传",
        "placeholder": "3006217218034"
      },
      {
        "key": "sid",
        "label": "sid",
        "type": "number",
        "hint": "系统内店铺ID，与profileId二选一必传",
        "placeholder": "134225003201380864"
      },
      {
        "key": "asin",
        "label": "asin",
        "type": "json",
        "hint": "Amazon ASIN列表，与msku二选一必传，最多10个",
        "placeholder": "[\"B0XXXXXXXX\"]"
      },
      {
        "key": "msku",
        "label": "msku",
        "type": "json",
        "hint": "商家SKU列表，与asin二选一必传，最多10个",
        "placeholder": "[\"SKU001\"]"
      },
      {
        "key": "campaignId",
        "label": "campaignId",
        "type": "json",
        "hint": "广告活动ID列表（可选），与ASIN/MSKU反查结果取交集",
        "placeholder": "[123456789]"
      },
      {
        "key": "adGroupId",
        "label": "adGroupId",
        "type": "json",
        "hint": "广告组ID列表（可选），与ASIN/MSKU反查出的广告组ID取交集",
        "placeholder": "[987654321]"
      },
      {
        "key": "startDate",
        "label": "startDate",
        "type": "string",
        "required": true,
        "hint": "查询开始日期，格式YYYY-MM-DD，最大跨度31天",
        "placeholder": "2026-06-01"
      },
      {
        "key": "endDate",
        "label": "endDate",
        "type": "string",
        "required": true,
        "hint": "查询结束日期，格式YYYY-MM-DD",
        "placeholder": "2026-06-30"
      },
      {
        "key": "sponsoredType",
        "label": "sponsoredType",
        "type": "string",
        "hint": "广告类型筛选。 sp：SP广告 sb：SB广告",
        "placeholder": "sp"
      },
      {
        "key": "order",
        "label": "order",
        "type": "json",
        "hint": "排序规则，最多3个，不传时默认按spends降序。 column: 排序字段名 sort: 排序方向，asc/desc",
        "placeholder": "[{\"column\":\"spends\",\"sort\":\"desc\"}]"
      },
      {
        "key": "page",
        "label": "page",
        "type": "number",
        "hint": "页码，从1开始，默认1",
        "defaultValue": "1",
        "placeholder": "1"
      },
      {
        "key": "limit",
        "label": "limit",
        "type": "number",
        "hint": "每页返回条数，默认25，最大1000",
        "defaultValue": "20",
        "placeholder": "25"
      }
    ],
    "docPath": "docs/newAd/report/AdAnalyzeKeyword"
  },
  {
    "id": "AdAnalyzeSearchTerm",
    "group": "广告分析",
    "name": "广告分析-搜索词分析",
    "method": "POST",
    "path": "/basicOpen/adReport/analyze/searchTerm",
    "desc": "以搜索词（query）为维度聚合 SP / SB 广告指标。支持通过 ASIN / MSKU 反查所关联广告组下的搜索词、进行聚合。",
    "kind": "call",
    "fields": [
      {
        "key": "profileId",
        "label": "profileId",
        "type": "number",
        "hint": "广告Profile ID，与sid二选一必传",
        "placeholder": "3006217218034"
      },
      {
        "key": "sid",
        "label": "sid",
        "type": "number",
        "hint": "系统内店铺ID，与profileId二选一必传",
        "placeholder": "134225003201380864"
      },
      {
        "key": "asin",
        "label": "asin",
        "type": "json",
        "hint": "Amazon ASIN列表，与msku二选一必传，最多10个",
        "placeholder": "[\"B0XXXXXXXX\"]"
      },
      {
        "key": "msku",
        "label": "msku",
        "type": "json",
        "hint": "商家SKU列表，与asin二选一必传，最多10个",
        "placeholder": "[\"SKU001\"]"
      },
      {
        "key": "campaignId",
        "label": "campaignId",
        "type": "json",
        "hint": "广告活动ID列表（可选），与ASIN/MSKU反查结果取交集",
        "placeholder": "[123456789]"
      },
      {
        "key": "adGroupId",
        "label": "adGroupId",
        "type": "json",
        "hint": "广告组ID列表（可选），与ASIN/MSKU反查出的广告组ID取交集",
        "placeholder": "[987654321]"
      },
      {
        "key": "startDate",
        "label": "startDate",
        "type": "string",
        "required": true,
        "hint": "查询开始日期，格式YYYY-MM-DD，最大跨度31天",
        "placeholder": "2026-06-01"
      },
      {
        "key": "endDate",
        "label": "endDate",
        "type": "string",
        "required": true,
        "hint": "查询结束日期，格式YYYY-MM-DD",
        "placeholder": "2026-06-30"
      },
      {
        "key": "sponsoredType",
        "label": "sponsoredType",
        "type": "string",
        "hint": "广告类型筛选。 sp：SP广告 sb：SB广告",
        "placeholder": "sp"
      },
      {
        "key": "order",
        "label": "order",
        "type": "json",
        "hint": "排序规则，最多3个，不传时默认按spends降序。 column: 排序字段名 sort: 排序方向，asc/desc",
        "placeholder": "[{\"column\":\"spends\",\"sort\":\"desc\"}]"
      },
      {
        "key": "page",
        "label": "page",
        "type": "number",
        "hint": "页码，从1开始，默认1",
        "defaultValue": "1",
        "placeholder": "1"
      },
      {
        "key": "limit",
        "label": "limit",
        "type": "number",
        "hint": "每页返回条数，默认25，最大1000",
        "defaultValue": "20",
        "placeholder": "25"
      }
    ],
    "docPath": "docs/newAd/report/AdAnalyzeSearchTerm"
  },
  {
    "id": "portfolios",
    "group": "广告基础数据",
    "name": "广告组合",
    "method": "POST",
    "path": "/pb/openapi/newad/portfolios",
    "desc": "广告组合",
    "kind": "call",
    "fields": [
      {
        "key": "sid",
        "label": "sid",
        "type": "number",
        "required": true,
        "hint": "店铺id ，对应接口对应字段【sid】",
        "placeholder": "101"
      },
      {
        "key": "profile_id",
        "label": "profile_id",
        "type": "number",
        "hint": "VC广告店铺profile_id，对应接口对应字段【profile_id】，sid跟profile_id其中一个必填",
        "placeholder": "123456"
      },
      {
        "key": "offset",
        "label": "offset",
        "type": "number",
        "hint": "分页偏移量，默认0",
        "defaultValue": "0",
        "placeholder": "0"
      },
      {
        "key": "length",
        "label": "length",
        "type": "number",
        "hint": "分页长度，默认15",
        "defaultValue": "15",
        "placeholder": "15"
      },
      {
        "key": "next_token",
        "label": "next_token",
        "type": "string",
        "hint": "分页游标，上次分页结果中的next_token (第一次分页无需填写，当next_token 和 offset同时存在时以next_token为主",
        "placeholder": "MTAx"
      }
    ],
    "docPath": "docs/newAd/baseData/portfolios"
  },
  {
    "id": "spCampaigns",
    "group": "广告基础数据",
    "name": "SP广告活动",
    "method": "POST",
    "path": "/pb/openapi/newad/spCampaigns",
    "desc": "注：小时数据来源于Amazon Marketing Stream，只提供授权后的；因亚马逊会修正数据，小时和天数据可能会存在差异。",
    "kind": "call",
    "fields": [
      {
        "key": "sid",
        "label": "sid",
        "type": "number",
        "required": true,
        "hint": "店铺id ，对应接口对应字段【sid】",
        "placeholder": "12"
      },
      {
        "key": "profile_id",
        "label": "profile_id",
        "type": "number",
        "hint": "VC广告店铺profile_id，对应接口对应字段【profile_id】，sid跟profile_id其中一个必填",
        "placeholder": "123456"
      },
      {
        "key": "state",
        "label": "state",
        "type": "string",
        "hint": "状态：【不传默认为所有】 enabled paused archived",
        "placeholder": "enabled"
      },
      {
        "key": "offset",
        "label": "offset",
        "type": "number",
        "hint": "分页偏移量，默认0",
        "defaultValue": "0",
        "placeholder": "0"
      },
      {
        "key": "length",
        "label": "length",
        "type": "number",
        "hint": "分页长度，默认15",
        "defaultValue": "15",
        "placeholder": "15"
      },
      {
        "key": "next_token",
        "label": "next_token",
        "type": "string",
        "hint": "分页游标，上次分页结果中的next_token (第一次分页无需填写，当next_token 和 offset同时存在时以next_token为主",
        "placeholder": "MTAx"
      }
    ],
    "headers": {
      "X-API-VERSION": "2"
    },
    "docPath": "docs/newAd/baseData/spCampaigns"
  },
  {
    "id": "spAdGroups",
    "group": "广告基础数据",
    "name": "SP广告组",
    "method": "POST",
    "path": "/pb/openapi/newad/spAdGroups",
    "desc": "SP广告组",
    "kind": "call",
    "fields": [
      {
        "key": "sid",
        "label": "sid",
        "type": "number",
        "required": true,
        "hint": "店铺id ，对应接口对应字段【sid】",
        "placeholder": "12"
      },
      {
        "key": "profile_id",
        "label": "profile_id",
        "type": "number",
        "hint": "VC广告店铺profile_id，对应接口对应字段【profile_id】，sid跟profile_id其中一个必填",
        "placeholder": "123456"
      },
      {
        "key": "state",
        "label": "state",
        "type": "string",
        "hint": "状态：【不传默认为所有】 enabled paused archived",
        "placeholder": "enabled"
      },
      {
        "key": "offset",
        "label": "offset",
        "type": "number",
        "hint": "分页偏移量，默认0",
        "defaultValue": "0",
        "placeholder": "0"
      },
      {
        "key": "length",
        "label": "length",
        "type": "number",
        "hint": "分页长度，默认15",
        "defaultValue": "15",
        "placeholder": "15"
      },
      {
        "key": "next_token",
        "label": "next_token",
        "type": "string",
        "hint": "分页游标，上次分页结果中的next_token (第一次分页无需填写，当next_token 和 offset同时存在时以next_token为主",
        "placeholder": "MTAx"
      }
    ],
    "headers": {
      "X-API-VERSION": "2"
    },
    "docPath": "docs/newAd/baseData/spAdGroups"
  },
  {
    "id": "spProductAds",
    "group": "广告基础数据",
    "name": "SP广告商品",
    "method": "POST",
    "path": "/pb/openapi/newad/spProductAds",
    "desc": "SP广告商品",
    "kind": "call",
    "fields": [
      {
        "key": "sid",
        "label": "sid",
        "type": "number",
        "required": true,
        "hint": "店铺id ，对应接口对应字段【sid】",
        "placeholder": "12"
      },
      {
        "key": "profile_id",
        "label": "profile_id",
        "type": "number",
        "hint": "VC广告店铺profile_id，对应接口对应字段【profile_id】，sid跟profile_id其中一个必填",
        "placeholder": "123456"
      },
      {
        "key": "state",
        "label": "state",
        "type": "string",
        "hint": "状态：【不传默认为所有】 enabled paused archived",
        "placeholder": "enabled"
      },
      {
        "key": "offset",
        "label": "offset",
        "type": "number",
        "hint": "分页偏移量，默认0",
        "defaultValue": "0",
        "placeholder": "0"
      },
      {
        "key": "length",
        "label": "length",
        "type": "number",
        "hint": "分页长度，默认15",
        "defaultValue": "15",
        "placeholder": "15"
      },
      {
        "key": "next_token",
        "label": "next_token",
        "type": "string",
        "hint": "分页游标，上次分页结果中的next_token (第一次分页无需填写，当next_token 和 offset同时存在时以next_token为主",
        "placeholder": "MTAx"
      }
    ],
    "headers": {
      "X-API-VERSION": "2"
    },
    "docPath": "docs/newAd/baseData/spProductAds"
  },
  {
    "id": "spKeywords",
    "group": "广告基础数据",
    "name": "SP关键词",
    "method": "POST",
    "path": "/pb/openapi/newad/spKeywords",
    "desc": "SP关键词",
    "kind": "call",
    "fields": [
      {
        "key": "sid",
        "label": "sid",
        "type": "number",
        "required": true,
        "hint": "店铺id ，对应接口对应字段【sid】",
        "placeholder": "12"
      },
      {
        "key": "profile_id",
        "label": "profile_id",
        "type": "number",
        "hint": "VC广告店铺profile_id，对应接口对应字段【profile_id】，sid跟profile_id其中一个必填",
        "placeholder": "123456"
      },
      {
        "key": "state",
        "label": "state",
        "type": "string",
        "hint": "状态：【不传默认为所有】 enabled paused archived",
        "placeholder": "enabled"
      },
      {
        "key": "offset",
        "label": "offset",
        "type": "number",
        "hint": "分页偏移量，默认0",
        "defaultValue": "0",
        "placeholder": "0"
      },
      {
        "key": "length",
        "label": "length",
        "type": "number",
        "hint": "分页长度，默认15",
        "defaultValue": "15",
        "placeholder": "15"
      },
      {
        "key": "next_token",
        "label": "next_token",
        "type": "string",
        "hint": "分页游标，上次分页结果中的next_token (第一次分页无需填写，当next_token 和 offset同时存在时以next_token为主",
        "placeholder": "MTAx"
      }
    ],
    "headers": {
      "X-API-VERSION": "2"
    },
    "docPath": "docs/newAd/baseData/spKeywords"
  },
  {
    "id": "spTargets",
    "group": "广告基础数据",
    "name": "SP商品定位",
    "method": "POST",
    "path": "/pb/openapi/newad/spTargets",
    "desc": "SP商品定位",
    "kind": "call",
    "fields": [
      {
        "key": "sid",
        "label": "sid",
        "type": "number",
        "required": true,
        "hint": "店铺id ，对应接口对应字段【sid】",
        "placeholder": "12"
      },
      {
        "key": "profile_id",
        "label": "profile_id",
        "type": "number",
        "hint": "VC广告店铺profile_id，对应接口对应字段【profile_id】，sid跟profile_id其中一个必填",
        "placeholder": "123456"
      },
      {
        "key": "state",
        "label": "state",
        "type": "string",
        "hint": "状态：【不传默认为所有】 enabled paused archived",
        "placeholder": "enabled"
      },
      {
        "key": "offset",
        "label": "offset",
        "type": "number",
        "hint": "分页偏移量，默认0",
        "defaultValue": "0",
        "placeholder": "0"
      },
      {
        "key": "length",
        "label": "length",
        "type": "number",
        "hint": "分页长度，默认15",
        "defaultValue": "15",
        "placeholder": "15"
      },
      {
        "key": "next_token",
        "label": "next_token",
        "type": "string",
        "hint": "分页游标，上次分页结果中的next_token (第一次分页无需填写，当next_token 和 offset同时存在时以next_token为主",
        "placeholder": "MTAx"
      }
    ],
    "headers": {
      "X-API-VERSION": "2"
    },
    "docPath": "docs/newAd/baseData/spTargets"
  },
  {
    "id": "spNegativeTargetsOrKeywords",
    "group": "广告基础数据",
    "name": "SP否定投放",
    "method": "POST",
    "path": "/pb/openapi/newad/spNegativeTargetsOrKeywords",
    "desc": "SP否定投放",
    "kind": "call",
    "fields": [
      {
        "key": "sid",
        "label": "sid",
        "type": "number",
        "required": true,
        "hint": "店铺id ，对应接口对应字段【sid】",
        "placeholder": "101"
      },
      {
        "key": "profile_id",
        "label": "profile_id",
        "type": "number",
        "hint": "VC广告店铺profile_id，对应接口对应字段【profile_id】，sid跟profile_id其中一个必填",
        "placeholder": "123456"
      },
      {
        "key": "campaign_id",
        "label": "campaign_id",
        "type": "number",
        "hint": "广告活动id",
        "placeholder": "141775982358867"
      },
      {
        "key": "target_type",
        "label": "target_type",
        "type": "string",
        "required": true,
        "hint": "投放类型：keyword target",
        "placeholder": "target"
      },
      {
        "key": "offset",
        "label": "offset",
        "type": "number",
        "hint": "分页偏移量，默认0",
        "defaultValue": "0",
        "placeholder": "0"
      },
      {
        "key": "length",
        "label": "length",
        "type": "number",
        "hint": "分页长度，默认15",
        "defaultValue": "15",
        "placeholder": "15"
      },
      {
        "key": "next_token",
        "label": "next_token",
        "type": "string",
        "hint": "分页游标，上次分页结果中的next_token (第一次分页无需填写，当next_token 和 offset同时存在时以next_token为主",
        "placeholder": "MTAx"
      }
    ],
    "headers": {
      "X-API-VERSION": "2"
    },
    "docPath": "docs/newAd/baseData/spNegativeTargetsOrKeywords"
  },
  {
    "id": "hsaCampaigns",
    "group": "广告基础数据",
    "name": "SB广告活动",
    "method": "POST",
    "path": "/pb/openapi/newad/hsaCampaigns",
    "desc": "SB广告活动",
    "kind": "call",
    "fields": [
      {
        "key": "sid",
        "label": "sid",
        "type": "number",
        "required": true,
        "hint": "店铺id ，对应接口对应字段【sid】",
        "placeholder": "12"
      },
      {
        "key": "profile_id",
        "label": "profile_id",
        "type": "number",
        "hint": "VC广告店铺profile_id，对应接口对应字段【profile_id】，sid跟profile_id其中一个必填",
        "placeholder": "123456"
      },
      {
        "key": "state",
        "label": "state",
        "type": "string",
        "hint": "状态：【不传默认为所有】 enabled paused archived",
        "placeholder": "archived"
      },
      {
        "key": "offset",
        "label": "offset",
        "type": "number",
        "hint": "分页偏移量，默认0",
        "defaultValue": "0",
        "placeholder": "0"
      },
      {
        "key": "length",
        "label": "length",
        "type": "number",
        "hint": "分页长度，默认15",
        "defaultValue": "15",
        "placeholder": "15"
      },
      {
        "key": "next_token",
        "label": "next_token",
        "type": "string",
        "hint": "分页游标，上次分页结果中的next_token (第一次分页无需填写，当next_token 和 offset同时存在时以next_token为主",
        "placeholder": "MTAx"
      }
    ],
    "headers": {
      "X-API-VERSION": "2"
    },
    "docPath": "docs/newAd/baseData/hsaCampaigns"
  },
  {
    "id": "hsaAdGroups",
    "group": "广告基础数据",
    "name": "SB广告组",
    "method": "POST",
    "path": "/pb/openapi/newad/hsaAdGroups",
    "desc": "SB广告组",
    "kind": "call",
    "fields": [
      {
        "key": "sid",
        "label": "sid",
        "type": "number",
        "required": true,
        "hint": "店铺id ，对应接口对应字段【sid】",
        "placeholder": "101"
      },
      {
        "key": "profile_id",
        "label": "profile_id",
        "type": "number",
        "hint": "VC广告店铺profile_id，对应接口对应字段【profile_id】，sid跟profile_id其中一个必填",
        "placeholder": "123456"
      },
      {
        "key": "state",
        "label": "state",
        "type": "string",
        "hint": "状态:状态：【不传默认为所有】 enabled paused archived",
        "placeholder": "enabled"
      },
      {
        "key": "offset",
        "label": "offset",
        "type": "number",
        "hint": "分页偏移量，默认0",
        "defaultValue": "0",
        "placeholder": "0"
      },
      {
        "key": "length",
        "label": "length",
        "type": "number",
        "hint": "分页长度，默认15",
        "defaultValue": "15",
        "placeholder": "15"
      },
      {
        "key": "next_token",
        "label": "next_token",
        "type": "string",
        "hint": "分页游标，上次分页结果中的next_token (第一次分页无需填写，当next_token 和 offset同时存在时以next_token为主",
        "placeholder": "MTAx"
      }
    ],
    "headers": {
      "X-API-VERSION": "2"
    },
    "docPath": "docs/newAd/baseData/hsaAdGroups"
  },
  {
    "id": "sbTargeting",
    "group": "广告基础数据",
    "name": "SB广告的投放",
    "method": "POST",
    "path": "/pb/openapi/newad/sbTargeting",
    "desc": "SB广告的投放",
    "kind": "call",
    "fields": [
      {
        "key": "sid",
        "label": "sid",
        "type": "number",
        "required": true,
        "hint": "店铺id ，对应接口对应字段【sid】",
        "placeholder": "12"
      },
      {
        "key": "profile_id",
        "label": "profile_id",
        "type": "number",
        "hint": "VC广告店铺profile_id，对应接口对应字段【profile_id】，sid跟profile_id其中一个必填",
        "placeholder": "123456"
      },
      {
        "key": "ads_type",
        "label": "ads_type",
        "type": "string",
        "required": true,
        "hint": "广告类型： SB 返回SB广告数据 SBV 返回SBV广告数据 ALL 同时返回SB和SBV广告数据",
        "placeholder": "ALL"
      },
      {
        "key": "targeting_type",
        "label": "targeting_type",
        "type": "string",
        "required": true,
        "hint": "投放类型： keyword 返回关键词数据 producttarget 返回商品定位数据 ALL：同时返回关键词和商品定位数据",
        "placeholder": "ALL"
      },
      {
        "key": "offset",
        "label": "offset",
        "type": "number",
        "hint": "分页偏移量，默认0",
        "defaultValue": "0",
        "placeholder": "0"
      },
      {
        "key": "length",
        "label": "length",
        "type": "number",
        "hint": "分页长度，默认1000",
        "defaultValue": "15",
        "placeholder": "1000"
      },
      {
        "key": "next_token",
        "label": "next_token",
        "type": "string",
        "hint": "分页游标，上次分页结果中的next_token (第一次分页无需填写，当next_token 和 offset同时存在时以next_token为主",
        "placeholder": "MTAx"
      }
    ],
    "headers": {
      "X-API-VERSION": "2"
    },
    "docPath": "docs/newAd/baseData/sbTargeting"
  },
  {
    "id": "sbAdHasProductAds",
    "group": "广告基础数据",
    "name": "SB广告创意",
    "method": "POST",
    "path": "/pb/openapi/newad/hsaProductAds",
    "desc": "SB广告创意",
    "kind": "call",
    "fields": [],
    "docPath": "docs/newAd/baseData/sbAdHasProductAds"
  },
  {
    "id": "hsaNegativeKeywords",
    "group": "广告基础数据",
    "name": "SB否定关键词",
    "method": "POST",
    "path": "/pb/openapi/newad/hsaNegativeKeywords",
    "desc": "SB否定关键词",
    "kind": "call",
    "fields": [
      {
        "key": "sid",
        "label": "sid",
        "type": "number",
        "required": true,
        "hint": "店铺id ，对应接口对应字段【sid】",
        "placeholder": "12"
      },
      {
        "key": "profile_id",
        "label": "profile_id",
        "type": "number",
        "hint": "VC广告店铺profile_id，对应接口对应字段【profile_id】，sid跟profile_id其中一个必填",
        "placeholder": "123456"
      },
      {
        "key": "state",
        "label": "state",
        "type": "string",
        "hint": "状态：【不传默认为所有】 enabled paused archived",
        "placeholder": "archived"
      },
      {
        "key": "offset",
        "label": "offset",
        "type": "number",
        "hint": "分页偏移量，默认0",
        "defaultValue": "0",
        "placeholder": "0"
      },
      {
        "key": "length",
        "label": "length",
        "type": "number",
        "hint": "分页长度，默认15",
        "defaultValue": "15",
        "placeholder": "15"
      },
      {
        "key": "next_token",
        "label": "next_token",
        "type": "string",
        "hint": "分页游标，上次分页结果中的next_token (第一次分页无需填写，当next_token 和 offset同时存在时以next_token为主",
        "placeholder": "MTAx"
      }
    ],
    "headers": {
      "X-API-VERSION": "2"
    },
    "docPath": "docs/newAd/baseData/hsaNegativeKeywords"
  },
  {
    "id": "hsaNegativeTargets",
    "group": "广告基础数据",
    "name": "SB否定商品投放",
    "method": "POST",
    "path": "/pb/openapi/newad/hsaNegativeTargets",
    "desc": "SB否定商品投放",
    "kind": "call",
    "fields": [
      {
        "key": "sid",
        "label": "sid",
        "type": "number",
        "required": true,
        "hint": "店铺id ，对应接口对应字段【sid】",
        "placeholder": "12"
      },
      {
        "key": "profile_id",
        "label": "profile_id",
        "type": "number",
        "hint": "VC广告店铺profile_id，对应接口对应字段【profile_id】，sid跟profile_id其中一个必填",
        "placeholder": "123456"
      },
      {
        "key": "state",
        "label": "state",
        "type": "string",
        "hint": "状态：【不传默认为所有】 enabled paused archived",
        "placeholder": "enabled"
      },
      {
        "key": "offset",
        "label": "offset",
        "type": "number",
        "hint": "分页偏移量，默认0",
        "defaultValue": "0",
        "placeholder": "0"
      },
      {
        "key": "length",
        "label": "length",
        "type": "number",
        "hint": "分页长度，默认15",
        "defaultValue": "15",
        "placeholder": "15"
      },
      {
        "key": "next_token",
        "label": "next_token",
        "type": "string",
        "hint": "分页游标，上次分页结果中的next_token (第一次分页无需填写，当next_token 和 offset同时存在时以next_token为主",
        "placeholder": "MTAx"
      }
    ],
    "headers": {
      "X-API-VERSION": "2"
    },
    "docPath": "docs/newAd/baseData/hsaNegativeTargets"
  },
  {
    "id": "sdCampaigns",
    "group": "广告基础数据",
    "name": "SD广告活动",
    "method": "POST",
    "path": "/pb/openapi/newad/sdCampaigns",
    "desc": "SD广告活动",
    "kind": "call",
    "fields": [
      {
        "key": "sid",
        "label": "sid",
        "type": "number",
        "required": true,
        "hint": "店铺id ，对应接口对应字段【sid】",
        "placeholder": "12"
      },
      {
        "key": "profile_id",
        "label": "profile_id",
        "type": "number",
        "hint": "VC广告店铺profile_id，对应接口对应字段【profile_id】，sid跟profile_id其中一个必填",
        "placeholder": "123456"
      },
      {
        "key": "state",
        "label": "state",
        "type": "string",
        "hint": "状态：【不传默认为所有】 enabled paused archived",
        "placeholder": "enabled"
      },
      {
        "key": "offset",
        "label": "offset",
        "type": "number",
        "hint": "分页偏移量，默认0",
        "defaultValue": "0",
        "placeholder": "0"
      },
      {
        "key": "length",
        "label": "length",
        "type": "number",
        "hint": "分页长度，默认15",
        "defaultValue": "15",
        "placeholder": "15"
      },
      {
        "key": "next_token",
        "label": "next_token",
        "type": "string",
        "hint": "分页游标，上次分页结果中的next_token (第一次分页无需填写，当next_token 和 offset同时存在时以next_token为主",
        "placeholder": "MTAx"
      }
    ],
    "headers": {
      "X-API-VERSION": "2"
    },
    "docPath": "docs/newAd/baseData/sdCampaigns"
  },
  {
    "id": "sdAdGroups",
    "group": "广告基础数据",
    "name": "SD广告组",
    "method": "POST",
    "path": "/pb/openapi/newad/sdAdGroups",
    "desc": "SD广告组",
    "kind": "call",
    "fields": [
      {
        "key": "sid",
        "label": "sid",
        "type": "number",
        "required": true,
        "hint": "店铺id ，对应接口对应字段【sid】",
        "placeholder": "12"
      },
      {
        "key": "profile_id",
        "label": "profile_id",
        "type": "number",
        "hint": "VC广告店铺profile_id，对应接口对应字段【profile_id】，sid跟profile_id其中一个必填",
        "placeholder": "123456"
      },
      {
        "key": "state",
        "label": "state",
        "type": "string",
        "hint": "状态：【不传默认为所有】 enabled paused archived",
        "placeholder": "enabled"
      },
      {
        "key": "offset",
        "label": "offset",
        "type": "number",
        "hint": "分页偏移量，默认0",
        "defaultValue": "0",
        "placeholder": "0"
      },
      {
        "key": "length",
        "label": "length",
        "type": "number",
        "hint": "分页长度，默认15",
        "defaultValue": "15",
        "placeholder": "15"
      },
      {
        "key": "next_token",
        "label": "next_token",
        "type": "string",
        "hint": "分页游标，上次分页结果中的next_token (第一次分页无需填写，当next_token 和 offset同时存在时以next_token为主",
        "placeholder": "MTAx"
      }
    ],
    "headers": {
      "X-API-VERSION": "2"
    },
    "docPath": "docs/newAd/baseData/sdAdGroups"
  },
  {
    "id": "sdProductAds",
    "group": "广告基础数据",
    "name": "SD广告商品",
    "method": "POST",
    "path": "/pb/openapi/newad/sdProductAds",
    "desc": "SD广告商品",
    "kind": "call",
    "fields": [
      {
        "key": "sid",
        "label": "sid",
        "type": "number",
        "required": true,
        "hint": "店铺id ，对应接口对应字段【sid】",
        "placeholder": "12"
      },
      {
        "key": "profile_id",
        "label": "profile_id",
        "type": "number",
        "hint": "VC广告店铺profile_id，对应接口对应字段【profile_id】，sid跟profile_id其中一个必填",
        "placeholder": "123456"
      },
      {
        "key": "state",
        "label": "state",
        "type": "string",
        "hint": "状态：【不传默认为所有】 enabled paused archived",
        "placeholder": "enabled"
      },
      {
        "key": "offset",
        "label": "offset",
        "type": "number",
        "hint": "分页偏移量，默认0",
        "defaultValue": "0",
        "placeholder": "0"
      },
      {
        "key": "length",
        "label": "length",
        "type": "number",
        "hint": "分页长度，默认15",
        "defaultValue": "15",
        "placeholder": "15"
      },
      {
        "key": "next_token",
        "label": "next_token",
        "type": "string",
        "hint": "分页游标，上次分页结果中的next_token (第一次分页无需填写，当next_token 和 offset同时存在时以next_token为主",
        "placeholder": "MTAx"
      }
    ],
    "headers": {
      "X-API-VERSION": "2"
    },
    "docPath": "docs/newAd/baseData/sdProductAds"
  },
  {
    "id": "sdTargets",
    "group": "广告基础数据",
    "name": "SD商品定位",
    "method": "POST",
    "path": "/pb/openapi/newad/sdTargets",
    "desc": "SD商品定位",
    "kind": "call",
    "fields": [
      {
        "key": "sid",
        "label": "sid",
        "type": "number",
        "required": true,
        "hint": "店铺id ，对应接口对应字段【sid】",
        "placeholder": "12"
      },
      {
        "key": "profile_id",
        "label": "profile_id",
        "type": "number",
        "hint": "VC广告店铺profile_id，对应接口对应字段【profile_id】，sid跟profile_id其中一个必填",
        "placeholder": "123456"
      },
      {
        "key": "state",
        "label": "state",
        "type": "string",
        "hint": "状态：【不传默认为所有】 enabled paused archived",
        "placeholder": "enabled"
      },
      {
        "key": "offset",
        "label": "offset",
        "type": "number",
        "hint": "分页偏移量，默认0",
        "defaultValue": "0",
        "placeholder": "0"
      },
      {
        "key": "length",
        "label": "length",
        "type": "number",
        "hint": "分页长度，默认15",
        "defaultValue": "15",
        "placeholder": "15"
      },
      {
        "key": "next_token",
        "label": "next_token",
        "type": "string",
        "hint": "分页游标，上次分页结果中的next_token (第一次分页无需填写，当next_token 和 offset同时存在时以next_token为主",
        "placeholder": "MTAx"
      }
    ],
    "headers": {
      "X-API-VERSION": "2"
    },
    "docPath": "docs/newAd/baseData/sdTargets"
  },
  {
    "id": "sdNegativeTargets",
    "group": "广告基础数据",
    "name": "SD否定商品定位",
    "method": "POST",
    "path": "/pb/openapi/newad/sdNegativeTargets",
    "desc": "SD否定商品定位",
    "kind": "call",
    "fields": [
      {
        "key": "sid",
        "label": "sid",
        "type": "number",
        "required": true,
        "hint": "店铺id ，对应接口对应字段【sid】",
        "placeholder": "12"
      },
      {
        "key": "profile_id",
        "label": "profile_id",
        "type": "number",
        "hint": "VC广告店铺profile_id，对应接口对应字段【profile_id】，sid跟profile_id其中一个必填",
        "placeholder": "123456"
      },
      {
        "key": "state",
        "label": "state",
        "type": "string",
        "hint": "状态：【不传默认为所有】 enabled paused archived",
        "placeholder": "enabled"
      },
      {
        "key": "offset",
        "label": "offset",
        "type": "number",
        "hint": "分页偏移量，默认0",
        "defaultValue": "0",
        "placeholder": "0"
      },
      {
        "key": "length",
        "label": "length",
        "type": "number",
        "hint": "分页长度，默认15",
        "defaultValue": "15",
        "placeholder": "15"
      },
      {
        "key": "next_token",
        "label": "next_token",
        "type": "string",
        "hint": "分页游标，上次分页结果中的next_token (第一次分页无需填写，当next_token 和 offset同时存在时以next_token为主",
        "placeholder": "MTAx"
      }
    ],
    "headers": {
      "X-API-VERSION": "2"
    },
    "docPath": "docs/newAd/baseData/sdNegativeTargets"
  },
  {
    "id": "dspAccountList",
    "group": "广告基础数据",
    "name": "查询广告账号列表",
    "method": "POST",
    "path": "/basicOpen/baseData/account/list",
    "desc": "查询广告账号列表",
    "kind": "call",
    "fields": [
      {
        "key": "offset",
        "label": "offset",
        "type": "number",
        "hint": "分页偏移量，默认0",
        "defaultValue": "0",
        "placeholder": "0"
      },
      {
        "key": "length",
        "label": "length",
        "type": "number",
        "hint": "分页长度，默认20",
        "defaultValue": "15",
        "placeholder": "20"
      },
      {
        "key": "type",
        "label": "type",
        "type": "string",
        "required": true,
        "hint": "类型： dsp seller vendor",
        "placeholder": "dsp"
      }
    ],
    "docPath": "docs/newAd/baseData/dspAccountList"
  },
  {
    "id": "abaReport",
    "group": "广告报表下载",
    "name": "ABA搜索词报告-按周维度",
    "method": "POST",
    "path": "/pb/openapi/newad/abaReport",
    "desc": "ABA搜索词报告-按周维度",
    "kind": "call",
    "fields": [
      {
        "key": "country",
        "label": "country",
        "type": "string",
        "required": true,
        "hint": "国家代码：如US",
        "placeholder": "US"
      },
      {
        "key": "data_start_time",
        "label": "data_start_time",
        "type": "string",
        "required": true,
        "hint": "报表开始日期：每周周日的日期，仅支持最近45天",
        "placeholder": "2023-09-01"
      }
    ],
    "headers": {
      "X-API-VERSION": "2"
    },
    "docPath": "docs/newAd/reportDownload/abaReport"
  },
  {
    "id": "adReportManagePutSpCampaign",
    "group": "广告管理",
    "name": "修改SP广告活动和广告位",
    "method": "POST",
    "path": "/basicOpen/adReport/manage/putSpCampaign",
    "desc": "支持调整SP广告活动的竞价策略、预算、广告位等配置",
    "kind": "call",
    "fields": [
      {
        "key": "sid",
        "label": "sid",
        "type": "number",
        "hint": "sid 和 profileId 必传一个",
        "placeholder": "9090"
      },
      {
        "key": "profileId",
        "label": "profileId",
        "type": "number",
        "hint": "sid 和 profileId 必传一个",
        "placeholder": "sid 和 profileId 必传一个"
      },
      {
        "key": "campaigns",
        "label": "campaigns",
        "type": "json",
        "required": true,
        "hint": "广告活动列表",
        "placeholder": "[]"
      }
    ],
    "docPath": "docs/newAd/adReportManagePutSpCampaign"
  },
  {
    "id": "adReportManagePutSpAdGroup",
    "group": "广告管理",
    "name": "修改SP广告组",
    "method": "POST",
    "path": "/basicOpen/adReport/manage/putSpAdGroup",
    "desc": "修改SP广告组",
    "kind": "call",
    "fields": [
      {
        "key": "sid",
        "label": "sid",
        "type": "number",
        "hint": "sid 和 profile_id 必传一个",
        "placeholder": "9100"
      },
      {
        "key": "profile_id",
        "label": "profile_id",
        "type": "number",
        "hint": "sid 和 profile_id 必传一个",
        "placeholder": "99899728323"
      },
      {
        "key": "adGroups",
        "label": "adGroups",
        "type": "json",
        "required": true,
        "placeholder": "详见请求示例"
      }
    ],
    "docPath": "docs/newAd/adReportManagePutSpAdGroup"
  },
  {
    "id": "adReportManagePutSpKeyword",
    "group": "广告管理",
    "name": "修改SP关键词",
    "method": "POST",
    "path": "/basicOpen/adReport/manage/putSpKeyword",
    "desc": "修改SP关键词",
    "kind": "call",
    "fields": [
      {
        "key": "sid",
        "label": "sid",
        "type": "number",
        "hint": "sid 和 profile_id 必传一个",
        "placeholder": "9100"
      },
      {
        "key": "profile_id",
        "label": "profile_id",
        "type": "number",
        "hint": "sid 和 profile_id 必传一个",
        "placeholder": "sid 和 profile_id 必传一个"
      },
      {
        "key": "keywords",
        "label": "keywords",
        "type": "json",
        "hint": "state 和 bid 这两项不能同时为空。",
        "placeholder": "详见请求示例"
      }
    ],
    "docPath": "docs/newAd/adReportManagePutSpKeyword"
  },
  {
    "id": "adReportManagePutSpTarget",
    "group": "广告管理",
    "name": "修改SP商品投放",
    "method": "POST",
    "path": "/basicOpen/adReport/manage/putSpTarget",
    "desc": "修改SP商品投放",
    "kind": "call",
    "fields": [
      {
        "key": "sid",
        "label": "sid",
        "type": "number",
        "hint": "sid 和 profile_id 必传一个",
        "placeholder": "9100"
      },
      {
        "key": "profile_id",
        "label": "profile_id",
        "type": "number",
        "hint": "sid 和 profile_id 必传一个",
        "placeholder": "sid 和 profile_id 必传一个"
      },
      {
        "key": "targetingClauses",
        "label": "targetingClauses",
        "type": "json",
        "hint": "state 和 bid 这两项不能同时为空。",
        "placeholder": "详见请求示例"
      }
    ],
    "docPath": "docs/newAd/adReportManagePutSpTarget"
  },
  {
    "id": "adReportManagePutSpProductAds",
    "group": "广告管理",
    "name": "修改广告商品状态",
    "method": "POST",
    "path": "/basicOpen/adReport/manage/putSpProductAds",
    "desc": "支持批量调整SP广告商品的启用/暂停状态，单次最多1000个",
    "kind": "call",
    "fields": [
      {
        "key": "sid",
        "label": "sid",
        "type": "number",
        "hint": "店铺ID，sid和profile_id必传一个",
        "placeholder": "123456"
      },
      {
        "key": "profile_id",
        "label": "profile_id",
        "type": "number",
        "hint": "广告配置Profile ID，sid和profile_id必传一个",
        "placeholder": "123456789"
      },
      {
        "key": "productAds",
        "label": "productAds",
        "type": "json",
        "required": true,
        "hint": "商品广告列表，单次最多1000",
        "placeholder": "[]"
      }
    ],
    "docPath": "docs/newAd/adReportManagePutSpProductAds"
  },
  {
    "id": "SpAddKeywords",
    "group": "广告管理",
    "name": "添加SP关键词",
    "method": "POST",
    "path": "/basicOpen/adReport/spTarget/addKeywords",
    "desc": "支持批量操作，一次最多1000个关键词",
    "kind": "call",
    "fields": [
      {
        "key": "profileId",
        "label": "profileId",
        "type": "number",
        "hint": "店铺 Profile ID，profileId和sid不能同时为空",
        "placeholder": "1234567890"
      },
      {
        "key": "sid",
        "label": "sid",
        "type": "number",
        "hint": "店铺id，profileId和sid不能同时为空",
        "placeholder": "134225003201380864"
      },
      {
        "key": "keywords",
        "label": "keywords",
        "type": "json",
        "required": true,
        "hint": "关键词列表（最多1000个）",
        "placeholder": "[]"
      }
    ],
    "docPath": "docs/newAd/report/SpAddKeywords"
  },
  {
    "id": "SpAddNegativeKeywords",
    "group": "广告管理",
    "name": "添加SP否定关键词",
    "method": "POST",
    "path": "/basicOpen/adReport/spTarget/addNegativeKeywords",
    "desc": "支持广告活动层级和广告组层级，一次最多1000个否定关键词",
    "kind": "call",
    "fields": [
      {
        "key": "profileId",
        "label": "profileId",
        "type": "number",
        "hint": "店铺 Profile ID，profileId和sid不能同时为空",
        "placeholder": "1234567890"
      },
      {
        "key": "sid",
        "label": "sid",
        "type": "number",
        "hint": "店铺id，profileId和sid不能同时为空",
        "placeholder": "134225003201380864"
      },
      {
        "key": "negativeKeywords",
        "label": "negativeKeywords",
        "type": "json",
        "required": true,
        "hint": "否定关键词列表（最多1000个）",
        "placeholder": "[]"
      }
    ],
    "docPath": "docs/newAd/report/SpAddNegativeKeywords"
  },
  {
    "id": "SpAddNegativeTargets",
    "group": "广告管理",
    "name": "添加SP否定商品",
    "method": "POST",
    "path": "/basicOpen/adReport/spTarget/addNegativeTargets",
    "desc": "支持广告活动层级和广告组层级，一次最多1000个否定ASIN",
    "kind": "call",
    "fields": [
      {
        "key": "profileId",
        "label": "profileId",
        "type": "number",
        "hint": "店铺 Profile ID，profileId和sid不能同时为空",
        "placeholder": "1234567890"
      },
      {
        "key": "sid",
        "label": "sid",
        "type": "number",
        "hint": "店铺id，profileId和sid不能同时为空",
        "placeholder": "134225003201380864"
      },
      {
        "key": "asins",
        "label": "asins",
        "type": "json",
        "required": true,
        "hint": "否定ASIN列表（最多1000个）",
        "placeholder": "[]"
      }
    ],
    "docPath": "docs/newAd/report/SpAddNegativeTargets"
  },
  {
    "id": "SpArchiveNegatives",
    "group": "广告管理",
    "name": "归档SP否定投放",
    "method": "POST",
    "path": "/basicOpen/adReport/spTarget/archiveNegatives",
    "desc": "支持否定关键词和否定ASIN混合归档，总数不超过1000",
    "kind": "call",
    "fields": [
      {
        "key": "profileId",
        "label": "profileId",
        "type": "number",
        "hint": "店铺 Profile ID，profileId和sid不能同时为空",
        "placeholder": "1234567890"
      },
      {
        "key": "sid",
        "label": "sid",
        "type": "number",
        "hint": "店铺id，profileId和sid不能同时为空",
        "placeholder": "134225003201380864"
      },
      {
        "key": "targetIds",
        "label": "targetIds",
        "type": "json",
        "required": true,
        "hint": "否定投放的Target ID 对应【基础数据-SP否定投放】接口中的target_id",
        "placeholder": "[\"12345\",\"67890\"]"
      }
    ],
    "docPath": "docs/newAd/report/SpArchiveNegatives"
  },
  {
    "id": "apiLogStandard",
    "group": "广告管理",
    "name": "操作日志（新）",
    "method": "POST",
    "path": "/pb/openapi/newad/apiLogStandard",
    "desc": "操作日志（新）",
    "kind": "call",
    "fields": [
      {
        "key": "sid",
        "label": "sid",
        "type": "number",
        "required": true,
        "hint": "店铺id ，对应接口对应字段【sid】",
        "placeholder": "16"
      },
      {
        "key": "log_source",
        "label": "log_source",
        "type": "string",
        "required": true,
        "hint": "日志来源： all 包括ERP和亚马逊后台的操作 erp 仅ERP中调整广告的日志 amazon 亚马逊后台的日志",
        "placeholder": "erp"
      },
      {
        "key": "sponsored_type",
        "label": "sponsored_type",
        "type": "string",
        "required": true,
        "hint": "广告类型： sp 返回sp操作日志 sb 返回sb操作日志 sd 返回sd操作日志",
        "placeholder": "sp"
      },
      {
        "key": "operate_type",
        "label": "operate_type",
        "type": "string",
        "required": true,
        "hint": "对象类型: campaigns 广告活动 adGroups 广告组 productAds 广告 keywords 关键词 negativeKeywords 否定",
        "placeholder": "campaigns"
      },
      {
        "key": "start_date",
        "label": "start_date",
        "type": "string",
        "required": true,
        "hint": "起始时间，格式：Y-m-d【日期间隔不能超过一个月】",
        "placeholder": "2022-10-01"
      },
      {
        "key": "end_date",
        "label": "end_date",
        "type": "string",
        "required": true,
        "hint": "结束时间，格式：Y-m-d【日期间隔不能超过一个月】",
        "placeholder": "2022-11-01"
      },
      {
        "key": "offset",
        "label": "offset",
        "type": "number",
        "hint": "分页偏移量，默认0",
        "defaultValue": "0",
        "placeholder": "0"
      },
      {
        "key": "length",
        "label": "length",
        "type": "number",
        "hint": "分页长度，默认15",
        "defaultValue": "15",
        "placeholder": "15"
      }
    ],
    "headers": {
      "X-API-VERSION": "2"
    },
    "docPath": "docs/newAd/apiLogStandard"
  }
];
