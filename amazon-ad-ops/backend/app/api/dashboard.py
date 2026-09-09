from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..domain.schemas import DashboardRead
from ..services.dashboard import build_dashboard

router = APIRouter(tags=["dashboard"])
DbSession = Annotated[Session, Depends(get_db)]


@router.get("/dashboard", response_model=DashboardRead)
def get_dashboard(db: DbSession) -> DashboardRead:
    return build_dashboard(db)
