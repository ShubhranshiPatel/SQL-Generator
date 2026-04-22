from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.core.deps import get_current_user
from backend.db.models import User
from backend.db.session import get_db
from backend.schemas.query import QueryRequest, QueryResponse
from backend.services.nl_sql import NaturalLanguageSQLService


router = APIRouter(tags=["query"])


@router.post("/query", response_model=QueryResponse)
def ask_query(
    payload: QueryRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> QueryResponse:
    service = NaturalLanguageSQLService()
    result = service.answer_query(db, current_user, payload)
    return QueryResponse(**result)
