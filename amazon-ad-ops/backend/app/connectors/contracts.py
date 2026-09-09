from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Any, Protocol


@dataclass(frozen=True)
class SyncWindow:
    start: date
    end: date


@dataclass(frozen=True)
class ExternalWriteResult:
    request_id: str | None
    accepted: bool
    current_value: dict[str, Any]
    raw_response: dict[str, Any]


class LingxingReadConnector(Protocol):
    def sync_sp_entities(self, store_external_id: str) -> list[dict[str, Any]]: ...

    def sync_sp_performance(
        self, store_external_id: str, window: SyncWindow
    ) -> list[dict[str, Any]]: ...


class LingxingWriteConnector(Protocol):
    def adjust_keyword_bid(
        self,
        *,
        store_external_id: str,
        keyword_external_id: str,
        bid: Decimal,
        idempotency_key: str,
    ) -> ExternalWriteResult: ...

    def adjust_campaign_budget(
        self,
        *,
        store_external_id: str,
        campaign_external_id: str,
        budget: Decimal,
        idempotency_key: str,
    ) -> ExternalWriteResult: ...


class RankConnector(Protocol):
    def query_keyword_rank(
        self, *, marketplace: str, asin: str, keyword: str
    ) -> dict[str, Any]: ...
