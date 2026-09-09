from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..domain.models import ChangeAction, ChangeSet, Product
from ..domain.schemas import (
    ChangeActionRead,
    ChangeSetCandidate,
    ChangeSetRead,
)
from .errors import NotFoundError


def create_change_set(db: Session, payload: ChangeSetCandidate) -> ChangeSetRead:
    product = db.get(Product, payload.product_id)
    if product is None:
        raise NotFoundError("ASIN 不存在")
    risk_order = {"low": 0, "medium": 1, "high": 2, "critical": 3}
    highest_risk = max(payload.actions, key=lambda action: risk_order[action.risk_level.value])
    change_set = ChangeSet(
        product_id=payload.product_id,
        schema_version=payload.schema_version,
        status="proposed",
        risk_level=highest_risk.risk_level.value,
        summary=payload.summary,
        evidence_from=payload.evidence_from,
        evidence_to=payload.evidence_to,
        attribution_mature=payload.attribution_mature,
        strategy_stage=payload.strategy_stage.value,
    )
    change_set.actions = [
        ChangeAction(
            action_type=action.action_type,
            target_type=action.target_type,
            target_external_id=action.target_external_id,
            before_value=action.before,
            after_value=action.after,
            reason_code=action.reason_code,
            evidence=action.evidence,
            risk_level=action.risk_level.value,
            expected_outcome=action.expected_outcome,
            observation_days=action.observation_days,
            rollback_value=action.rollback,
        )
        for action in payload.actions
    ]
    db.add(change_set)
    db.commit()
    return get_change_set(db, change_set.id)


def _read(change_set: ChangeSet) -> ChangeSetRead:
    return ChangeSetRead(
        id=change_set.id,
        product_id=change_set.product_id,
        product_asin=change_set.product.asin,
        schema_version=change_set.schema_version,
        status=change_set.status,
        risk_level=change_set.risk_level,
        summary=change_set.summary,
        strategy_stage=change_set.strategy_stage,
        attribution_mature=change_set.attribution_mature,
        created_at=change_set.created_at,
        actions=[
            ChangeActionRead(
                id=action.id,
                action_type=action.action_type,
                target_type=action.target_type,
                target_external_id=action.target_external_id,
                before=action.before_value,
                after=action.after_value,
                reason_code=action.reason_code,
                evidence=action.evidence,
                risk_level=action.risk_level,
                expected_outcome=action.expected_outcome,
                observation_days=action.observation_days,
                rollback=action.rollback_value,
            )
            for action in change_set.actions
        ],
    )


def get_change_set(db: Session, change_set_id: str) -> ChangeSetRead:
    change_set = db.scalar(
        select(ChangeSet)
        .options(selectinload(ChangeSet.product), selectinload(ChangeSet.actions))
        .where(ChangeSet.id == change_set_id)
    )
    if change_set is None:
        raise NotFoundError("变更单不存在")
    return _read(change_set)


def list_change_sets(db: Session) -> list[ChangeSetRead]:
    change_sets = db.scalars(
        select(ChangeSet)
        .options(selectinload(ChangeSet.product), selectinload(ChangeSet.actions))
        .order_by(ChangeSet.created_at.desc())
    ).all()
    return [_read(change_set) for change_set in change_sets]
