from typing import Annotated

from fastapi import APIRouter, HTTPException, Query

from ..connectors.lingxing_mcp import get_lingxing_mcp_status
from ..connectors.sellersprite_agent import start_sellersprite_collection
from ..connectors.status import ConnectorKey, get_connector_status, list_connector_statuses
from ..domain.schemas import (
    ConnectorStatusRead,
    LingxingMcpStatusRead,
    SellerSpriteCollectRead,
    SellerSpriteCollectRequest,
)

router = APIRouter(prefix="/connectors", tags=["connectors"])


@router.get("/lingxing-mcp/status", response_model=LingxingMcpStatusRead)
def get_lingxing_status(
    refresh: Annotated[bool, Query(description="忽略五分钟缓存并重新探测")] = False,
) -> LingxingMcpStatusRead:
    return get_lingxing_mcp_status(refresh=refresh)


@router.get("/status", response_model=list[ConnectorStatusRead])
def get_connector_statuses() -> list[ConnectorStatusRead]:
    return list_connector_statuses()


@router.post("/{connector_key}/probe", response_model=ConnectorStatusRead)
def probe_connector(connector_key: ConnectorKey) -> ConnectorStatusRead:
    return get_connector_status(connector_key, refresh=True)


@router.post("/sellersprite/collect", response_model=SellerSpriteCollectRead)
def collect_sellersprite(request: SellerSpriteCollectRequest) -> SellerSpriteCollectRead:
    try:
        return start_sellersprite_collection(request)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
