from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from sqlalchemy.orm import Session

from ..config import settings
from ..connectors.sellersprite_import import (
    import_sellersprite_json,
    list_latest_keyword_snapshots,
)
from ..database import get_db
from ..domain.schemas import KeywordSnapshotRead, SellerSpriteImportRead
from ..services.errors import DomainError
from .dependencies import domain_http_exception

router = APIRouter(prefix="/products/{product_id}", tags=["imports"])
DbSession = Annotated[Session, Depends(get_db)]


@router.post(
    "/imports/sellersprite",
    response_model=SellerSpriteImportRead,
    status_code=201,
)
async def post_sellersprite_import(
    product_id: str,
    file: Annotated[UploadFile, File(description="卖家精灵代理生成的 raw-data.json")],
    db: DbSession,
) -> SellerSpriteImportRead:
    content = await file.read(settings.max_import_bytes + 1)
    if len(content) > settings.max_import_bytes:
        raise HTTPException(status_code=413, detail="导入文件超过 10 MB 限制")
    try:
        return import_sellersprite_json(db, product_id=product_id, content=content)
    except DomainError as exc:
        raise domain_http_exception(exc) from exc


@router.get("/keywords", response_model=list[KeywordSnapshotRead])
def get_product_keywords(
    product_id: str,
    db: DbSession,
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
) -> list[KeywordSnapshotRead]:
    try:
        return list_latest_keyword_snapshots(db, product_id=product_id, limit=limit)
    except DomainError as exc:
        raise domain_http_exception(exc) from exc
