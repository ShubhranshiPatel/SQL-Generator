from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.core.deps import get_current_user
from backend.db.models import User
from backend.db.session import get_db
from backend.schemas.datasource import SchemaResponse
from backend.services.schema_service import SchemaService


router = APIRouter(tags=["schema"])


@router.get("/schema", response_model=SchemaResponse)
def get_schema(
    data_source_ids: list[str] = Query(default=[]),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SchemaResponse:
    schema = SchemaService.list_schema(db, current_user, data_source_ids or None)
    return SchemaResponse(**schema)
