from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator


ASIN_PATTERN = re.compile(r"^[A-Z0-9]{10}$")


class RunRequest(BaseModel):
    asin: str = Field(default="B07Z82895W", examples=["B07Z82895W"])
    marketplace: Literal["US"] = "US"
    filter_preset: Literal["all", "primary", "long_tail"] = "all"
    max_keywords: int = Field(default=50, ge=1, le=200)

    @field_validator("asin")
    @classmethod
    def validate_asin(cls, value: str) -> str:
        normalized = value.strip().upper()
        if not ASIN_PATTERN.fullmatch(normalized):
            raise ValueError("ASIN 必须是 10 位大写字母或数字")
        return normalized


class KeywordMinerRequest(BaseModel):
    keyword: str = Field(min_length=1, max_length=120, examples=["phone stand"])
    marketplace: Literal["US"] = "US"
    max_keywords: int = Field(default=50, ge=1, le=50)

    @field_validator("keyword")
    @classmethod
    def normalize_keyword(cls, value: str) -> str:
        normalized = " ".join(value.split())
        if not normalized:
            raise ValueError("种子词不能为空")
        return normalized


class AbaResearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=120, examples=["phone stand", "B06XZTZ7GB"])
    query_type: Literal["keyword", "asin"]
    marketplace: Literal["US"] = "US"
    max_keywords: int = Field(default=50, ge=1, le=50)

    @field_validator("query")
    @classmethod
    def normalize_query(cls, value: str) -> str:
        normalized = " ".join(value.split())
        if not normalized:
            raise ValueError("ABA 查询条件不能为空")
        return normalized

    @model_validator(mode="after")
    def validate_asin_query(self) -> "AbaResearchRequest":
        if self.query_type == "asin":
            self.query = self.query.upper()
            if not ASIN_PATTERN.fullmatch(self.query):
                raise ValueError("ABA ASIN 查询必须使用 10 位 ASIN")
        return self


class HumanReviewRequest(BaseModel):
    action: Literal["approve", "revise"]
    comment: str = Field(default="", max_length=2000)

    @field_validator("comment")
    @classmethod
    def normalize_comment(cls, value: str) -> str:
        return value.strip()

    @model_validator(mode="after")
    def require_revision_comment(self) -> "HumanReviewRequest":
        if self.action == "revise" and not self.comment:
            raise ValueError("退回修改时必须填写人工意见")
        return self


class BrowserStatus(BaseModel):
    running: bool
    mode: Literal["extension", "persistent", "cdp"]
    authenticated: bool
    connected: bool = False
    page_url: str | None = None
    message: str
