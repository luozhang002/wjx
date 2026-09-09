from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..domain.schemas import ProductCreate, ProductEconomicsInput, ProductRead
from ..services import catalog
from ..services.errors import DomainError
from .dependencies import domain_http_exception

router = APIRouter(prefix="/products", tags=["products"])
DbSession = Annotated[Session, Depends(get_db)]


@router.get("", response_model=list[ProductRead])
def get_products(db: DbSession) -> list[ProductRead]:
    return catalog.list_products(db)


@router.get("/{product_id}", response_model=ProductRead)
def get_product(product_id: str, db: DbSession) -> ProductRead:
    try:
        return catalog.get_product(db, product_id)
    except DomainError as exc:
        raise domain_http_exception(exc) from exc


@router.post("", response_model=ProductRead, status_code=201)
def post_product(payload: ProductCreate, db: DbSession) -> ProductRead:
    try:
        return catalog.create_product(db, payload)
    except DomainError as exc:
        raise domain_http_exception(exc) from exc


@router.put("/{product_id}/economics", response_model=ProductRead)
def put_product_economics(
    product_id: str,
    payload: ProductEconomicsInput,
    db: DbSession,
) -> ProductRead:
    try:
        return catalog.upsert_economics(db, product_id, payload)
    except DomainError as exc:
        raise domain_http_exception(exc) from exc
