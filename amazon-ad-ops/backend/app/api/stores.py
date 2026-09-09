from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..domain.schemas import StoreCreate, StoreRead
from ..services import catalog
from ..services.errors import DomainError
from .dependencies import domain_http_exception

router = APIRouter(prefix="/stores", tags=["stores"])
DbSession = Annotated[Session, Depends(get_db)]


@router.get("", response_model=list[StoreRead])
def get_stores(db: DbSession) -> list[StoreRead]:
    return [StoreRead.model_validate(store) for store in catalog.list_stores(db)]


@router.post("", response_model=StoreRead, status_code=201)
def post_store(payload: StoreCreate, db: DbSession) -> StoreRead:
    try:
        return StoreRead.model_validate(catalog.create_store(db, payload))
    except DomainError as exc:
        raise domain_http_exception(exc) from exc
