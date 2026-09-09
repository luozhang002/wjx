from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from ..domain.models import DataImport, KeywordSnapshot, Product, ProductEconomics, Store
from ..domain.schemas import (
    ProductCreate,
    ProductEconomicsInput,
    ProductEconomicsRead,
    ProductRead,
    StoreCreate,
)
from .errors import ConflictError, NotFoundError


def list_stores(db: Session) -> list[Store]:
    return list(db.scalars(select(Store).order_by(Store.created_at)).all())


def create_store(db: Session, payload: StoreCreate) -> Store:
    store = Store(
        name=payload.name,
        marketplace=payload.marketplace.value,
        timezone=payload.timezone,
        currency=payload.currency,
    )
    db.add(store)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError("同一站点已存在同名店铺") from exc
    db.refresh(store)
    return store


def get_product_model(db: Session, product_id: str) -> Product:
    product = db.scalar(
        select(Product)
        .options(selectinload(Product.store), selectinload(Product.economics))
        .where(Product.id == product_id)
    )
    if product is None:
        raise NotFoundError("ASIN 不存在")
    return product


def create_product(db: Session, payload: ProductCreate) -> ProductRead:
    store = db.get(Store, payload.store_id)
    if store is None:
        raise NotFoundError("店铺不存在")

    product = Product(
        store_id=payload.store_id,
        asin=payload.asin,
        sku=payload.sku,
        title=payload.title,
        lifecycle_stage=payload.lifecycle_stage.value,
        automation_level=payload.automation_level.value,
    )
    if payload.economics is not None:
        product.economics = ProductEconomics(**payload.economics.model_dump())
    db.add(product)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError("该店铺已经接入此 ASIN") from exc
    return get_product(db, product.id)


def upsert_economics(db: Session, product_id: str, payload: ProductEconomicsInput) -> ProductRead:
    product = get_product_model(db, product_id)
    if product.economics is None:
        product.economics = ProductEconomics(**payload.model_dump())
    else:
        for key, value in payload.model_dump().items():
            setattr(product.economics, key, value)
    db.commit()
    return get_product(db, product_id)


def _product_read(db: Session, product: Product) -> ProductRead:
    keyword_count = db.scalar(
        select(func.count(func.distinct(KeywordSnapshot.keyword_id))).where(
            KeywordSnapshot.product_id == product.id
        )
    )
    latest_import_at = db.scalar(
        select(func.max(DataImport.imported_at)).where(DataImport.product_id == product.id)
    )
    economics = (
        ProductEconomicsRead.model_validate(product.economics)
        if product.economics is not None
        else None
    )
    return ProductRead(
        id=product.id,
        store_id=product.store_id,
        store_name=product.store.name,
        marketplace=product.store.marketplace,
        asin=product.asin,
        sku=product.sku,
        title=product.title,
        lifecycle_stage=product.lifecycle_stage,
        automation_level=product.automation_level,
        economics=economics,
        keyword_count=keyword_count or 0,
        latest_import_at=latest_import_at,
        created_at=product.created_at,
    )


def list_products(db: Session) -> list[ProductRead]:
    products = db.scalars(
        select(Product)
        .options(selectinload(Product.store), selectinload(Product.economics))
        .order_by(Product.created_at.desc())
    ).all()
    return [_product_read(db, product) for product in products]


def get_product(db: Session, product_id: str) -> ProductRead:
    return _product_read(db, get_product_model(db, product_id))
