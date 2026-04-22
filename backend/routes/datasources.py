from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy.orm import Session

from backend.core.deps import get_current_user
from backend.db.models import User
from backend.db.session import get_db
from backend.schemas.datasource import APIConnectRequest, DataSourceRead, DatabaseConnectRequest
from backend.services.data_ingestion import DataIngestionService
from backend.services.schema_service import SchemaService


router = APIRouter(tags=["data-sources"])


@router.post("/upload", response_model=DataSourceRead)
def upload_file(
    file: UploadFile = File(...),
    name: Optional[str] = Form(None),
    description: Optional[str] = Form(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DataSourceRead:
    datasource = DataIngestionService.ingest_file(db, current_user, file, name, description)
    return DataSourceRead.model_validate(datasource)


@router.post("/connect-api", response_model=DataSourceRead)
def connect_api(
    payload: APIConnectRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DataSourceRead:
    datasource = DataIngestionService.ingest_api(db, current_user, payload)
    return DataSourceRead.model_validate(datasource)


@router.post("/connect-database", response_model=DataSourceRead)
def connect_database(
    payload: DatabaseConnectRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DataSourceRead:
    datasource = DataIngestionService.ingest_database(db, current_user, payload)
    return DataSourceRead.model_validate(datasource)


@router.get("/datasources", response_model=list[DataSourceRead])
def list_datasources(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[DataSourceRead]:
    sources = SchemaService.get_sources_for_user(db, current_user)
    return [DataSourceRead.model_validate(source) for source in sources]
