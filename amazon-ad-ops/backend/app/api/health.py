from fastapi import APIRouter, HTTPException

from ..config import settings
from ..database import database_ready

router = APIRouter(tags=["system"])


@router.get("/health")
def health() -> dict[str, str | bool]:
    ready = database_ready()
    if not ready:
        raise HTTPException(status_code=503, detail="数据库不可用")
    return {
        "ok": True,
        "service": "amazon-ad-ops",
        "environment": settings.environment,
        "database": "ready",
    }
