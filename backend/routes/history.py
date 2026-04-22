from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.core.deps import get_current_user
from backend.db.models import QueryHistory, SavedDashboard, User
from backend.db.session import get_db
from backend.schemas.query import DashboardCreate, DashboardRead, HistoryRead


router = APIRouter(tags=["history"])


@router.get("/history", response_model=list[HistoryRead])
def list_history(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[HistoryRead]:
    query = db.query(QueryHistory)
    if current_user.role != "admin":
        query = query.filter(QueryHistory.user_id == current_user.id)
    items = query.order_by(QueryHistory.created_at.desc()).all()
    return [HistoryRead.model_validate(item) for item in items]


@router.get("/dashboards", response_model=list[DashboardRead])
def list_dashboards(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[DashboardRead]:
    items = db.query(SavedDashboard).filter(SavedDashboard.user_id == current_user.id).all()
    return [DashboardRead.model_validate(item) for item in items]


@router.post("/dashboards", response_model=DashboardRead)
def create_dashboard(
    payload: DashboardCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DashboardRead:
    for widget in payload.widgets:
        exists = (
            db.query(QueryHistory)
            .filter(QueryHistory.id == widget.query_history_id, QueryHistory.user_id == current_user.id)
            .first()
        )
        if exists is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Query history item {widget.query_history_id} does not belong to the current user.",
            )
    dashboard = SavedDashboard(
        user_id=current_user.id,
        name=payload.name,
        description=payload.description,
        widgets=[widget.model_dump() for widget in payload.widgets],
    )
    db.add(dashboard)
    db.commit()
    db.refresh(dashboard)
    return DashboardRead.model_validate(dashboard)
