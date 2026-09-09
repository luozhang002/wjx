from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..domain.schemas import ChangeSetCandidate, ChangeSetRead
from ..services import change_sets
from ..services.errors import DomainError
from .dependencies import domain_http_exception

router = APIRouter(prefix="/change-sets", tags=["change-sets"])
DbSession = Annotated[Session, Depends(get_db)]


@router.get("", response_model=list[ChangeSetRead])
def get_change_sets(db: DbSession) -> list[ChangeSetRead]:
    return change_sets.list_change_sets(db)


@router.post("", response_model=ChangeSetRead, status_code=201)
def post_change_set(payload: ChangeSetCandidate, db: DbSession) -> ChangeSetRead:
    try:
        return change_sets.create_change_set(db, payload)
    except DomainError as exc:
        raise domain_http_exception(exc) from exc
