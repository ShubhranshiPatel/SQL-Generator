from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.core.deps import get_current_user, require_admin
from backend.db.models import User
from backend.db.session import get_db
from backend.schemas.rules import BusinessRuleCreate, BusinessRuleRead
from backend.services.business_rules import BusinessRuleService


router = APIRouter(tags=["business-rules"])


@router.get("/rules", response_model=list[BusinessRuleRead])
def list_rules(
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[BusinessRuleRead]:
    return [BusinessRuleRead.model_validate(rule) for rule in BusinessRuleService.list_rules(db)]


@router.post("/rules", response_model=BusinessRuleRead)
def create_rule(
    payload: BusinessRuleCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
) -> BusinessRuleRead:
    rule = BusinessRuleService.create_rule(db, payload, current_user)
    return BusinessRuleRead.model_validate(rule)
