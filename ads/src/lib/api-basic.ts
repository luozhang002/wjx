import type { ApiSpec } from "./api-types";

export const BASIC_APIS: ApiSpec[] = [
  {
    "id": "AllMarketplace",
    "group": "基础数据",
    "name": "查询亚马逊市场列表",
    "method": "GET",
    "path": "/erp/sc/data/seller/allMarketplace",
    "desc": "查询得到亚马逊所有市场列表数据",
    "kind": "call",
    "fields": [],
    "docPath": "docs/BasicData/AllMarketplace"
  },
  {
    "id": "WorldStateLists",
    "group": "基础数据",
    "name": "查询亚马逊国家下地区列表",
    "method": "POST",
    "path": "/erp/sc/data/worldState/lists",
    "desc": "查询得到亚马逊对应国家的地区列表数据",
    "kind": "call",
    "fields": [
      {
        "key": "country_code",
        "label": "country_code",
        "type": "string",
        "required": true,
        "hint": "国家code， 接口对应字段【code】",
        "placeholder": "US"
      }
    ],
    "docPath": "docs/BasicData/WorldStateLists"
  },
  {
    "id": "SellerLists",
    "group": "基础数据",
    "name": "查询亚马逊店铺列表",
    "method": "GET",
    "path": "/erp/sc/data/seller/lists",
    "desc": "查询得到企业已授权到领星ERP的全部亚马逊店铺信息",
    "kind": "call",
    "fields": [],
    "docPath": "docs/BasicData/SellerLists"
  },
  {
    "id": "ConceptSellerLists",
    "group": "基础数据",
    "name": "查询亚马逊概念店铺列表",
    "method": "GET",
    "path": "/erp/sc/data/seller/conceptLists",
    "desc": "查询亚马逊概念店铺列表",
    "kind": "call",
    "fields": [],
    "docPath": "docs/BasicData/ConceptSellerLists"
  },
  {
    "id": "SellerBatchRename",
    "group": "基础数据",
    "name": "批量修改店铺名称",
    "method": "POST",
    "path": "/erp/sc/data/seller/batchEditSellerName",
    "desc": "批量修改店铺名称",
    "kind": "call",
    "fields": [
      {
        "key": "sid_name_list",
        "label": "sid_name_list",
        "type": "json",
        "required": true,
        "hint": "批量修改店铺数组，最多可批量修改10个",
        "placeholder": "[]"
      }
    ],
    "docPath": "docs/BasicData/SellerBatchRename"
  },
  {
    "id": "AccoutLists",
    "group": "基础数据",
    "name": "查询ERP用户信息列表",
    "method": "GET",
    "path": "/erp/sc/data/account/lists",
    "desc": "查询得到企业开启的全部ERP账号数据",
    "kind": "call",
    "fields": [],
    "docPath": "docs/BasicData/AccoutLists"
  },
  {
    "id": "Currency",
    "group": "基础数据",
    "name": "查询汇率",
    "method": "POST",
    "path": "/erp/sc/routing/finance/currency/currencyMonth",
    "desc": "查询得到亚马逊系统【设置】>【汇率管理】中的汇率数据",
    "kind": "call",
    "fields": [
      {
        "key": "date",
        "label": "date",
        "type": "string",
        "required": true,
        "hint": "汇率月份",
        "placeholder": "2021-08"
      }
    ],
    "docPath": "docs/BasicData/Currency"
  },
  {
    "id": "ExchangeRateUpdate",
    "group": "基础数据",
    "name": "修改我的汇率",
    "method": "POST",
    "path": "/basicOpen/settings/exchangeRate/update",
    "desc": "修改我的汇率",
    "kind": "call",
    "fields": [
      {
        "key": "my_rate",
        "label": "my_rate",
        "type": "string",
        "required": true,
        "hint": "我的汇率【小数位数最多10位】， 接口对应字段【my_rate】",
        "placeholder": "1.0000"
      },
      {
        "key": "date",
        "label": "date",
        "type": "string",
        "required": true,
        "hint": "汇率年月， 接口对应字段【date】",
        "placeholder": "2021-08"
      },
      {
        "key": "code",
        "label": "code",
        "type": "string",
        "required": true,
        "hint": "币种， 接口对应字段【code】",
        "placeholder": "CNY"
      }
    ],
    "docPath": "docs/BasicData/ExchangeRateUpdate"
  },
  {
    "id": "AttachmentDownload",
    "group": "基础数据",
    "name": "下载附件",
    "method": "POST",
    "path": "/erp/sc/routing/common/file/download",
    "desc": "支持下载产品附件",
    "kind": "call",
    "fields": [
      {
        "key": "file_id",
        "label": "file_id",
        "type": "number",
        "required": true,
        "hint": "附件id【取对应功能接口返回结果中的附件id值】",
        "placeholder": "1209"
      }
    ],
    "docPath": "docs/BasicData/AttachmentDownload"
  },
  {
    "id": "CustomAttachmentDownload",
    "group": "基础数据",
    "name": "下载定制化附件",
    "method": "POST",
    "path": "/erp/sc/routing/customized/file/download",
    "desc": "下载定制化附件",
    "kind": "call",
    "fields": [
      {
        "key": "file_id",
        "label": "file_id",
        "type": "string",
        "required": true,
        "hint": "附件文件id(订单详情接口中附件id字段)",
        "placeholder": "123121211"
      }
    ],
    "docPath": "docs/BasicData/CustomAttachmentDownload"
  },
  {
    "id": "StateList",
    "group": "基础数据",
    "name": "获取国家下的州、省编码",
    "method": "POST",
    "path": "/basicOpen/multiplatform/profit/report/stateList",
    "desc": "获取国家下的州、省编码",
    "kind": "call",
    "fields": [
      {
        "key": "countryCode",
        "label": "countryCode",
        "type": "string",
        "required": true,
        "hint": "国家编码，二字码",
        "placeholder": "AF"
      }
    ],
    "docPath": "docs/BasicData/StateList"
  }
];
