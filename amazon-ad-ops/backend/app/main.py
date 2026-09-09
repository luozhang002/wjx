from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api import assistant, change_sets, connectors, dashboard, health, imports, products, stores
from .config import settings
from .connectors.assistant_chat import assistant_chat_store
from .connectors.assistant_uploads import cleanup_stale_uploads
from .database import init_db


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    init_db()
    cleanup_stale_uploads()
    yield
    await assistant_chat_store.close_all()


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="亚马逊广告持续分析、审批、执行与观察平台。",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_credentials=False,
    allow_methods=["DELETE", "GET", "POST", "PUT", "OPTIONS"],
    allow_headers=["Content-Type"],
)

app.include_router(health.router, prefix="/api")
app.include_router(dashboard.router, prefix="/api")
app.include_router(stores.router, prefix="/api")
app.include_router(products.router, prefix="/api")
app.include_router(imports.router, prefix="/api")
app.include_router(change_sets.router, prefix="/api")
app.include_router(connectors.router, prefix="/api")
app.include_router(assistant.router, prefix="/api")
