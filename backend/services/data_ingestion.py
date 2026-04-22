from __future__ import annotations

from datetime import datetime
from io import BytesIO
from pathlib import Path
from typing import Any

import httpx
import pandas as pd
from fastapi import HTTPException, UploadFile, status
from sqlalchemy import MetaData, Table, create_engine, inspect, select
from sqlalchemy.orm import Session

from backend.db.models import DataSource, User
from backend.db.session import engine
from backend.schemas.datasource import APIConnectRequest, DatabaseConnectRequest
from backend.services.common import extract_json_path, normalize_identifier
from backend.services.schema_service import SchemaService


class DataIngestionService:
    @staticmethod
    def _existing_table_names() -> set[str]:
        return set(inspect(engine).get_table_names())

    @staticmethod
    def _unique_table_name(base_name: str) -> str:
        existing = DataIngestionService._existing_table_names()
        candidate = normalize_identifier(base_name)
        suffix = 1
        while candidate in existing:
            candidate = normalize_identifier(f"{base_name}_{suffix}")
            suffix += 1
        return candidate

    @staticmethod
    def _coerce_dataframe(df: pd.DataFrame) -> pd.DataFrame:
        cleaned = df.copy()
        cleaned.columns = DataIngestionService._unique_columns(cleaned.columns)
        cleaned = cleaned.dropna(axis=1, how="all")
        cleaned = cleaned.dropna(axis=0, how="all")

        for column in cleaned.columns:
            if any(token in column for token in ("date", "time")):
                parsed = pd.to_datetime(cleaned[column], errors="coerce")
                if parsed.notna().sum() >= max(1, int(len(cleaned) * 0.6)):
                    cleaned[column] = parsed.dt.strftime("%Y-%m-%d")
            elif cleaned[column].dtype == object:
                try:
                    cleaned[column] = pd.to_numeric(cleaned[column])
                except (TypeError, ValueError):
                    pass

        cleaned = cleaned.fillna(value=pd.NA)
        return cleaned

    @staticmethod
    def _unique_columns(columns: Any) -> list[str]:
        seen: dict[str, int] = {}
        normalized: list[str] = []
        for column in columns:
            base = normalize_identifier(str(column))
            count = seen.get(base, 0)
            seen[base] = count + 1
            normalized.append(base if count == 0 else f"{base}_{count + 1}")
        return normalized

    @staticmethod
    def _write_table(table_name: str, df: pd.DataFrame) -> None:
        with engine.begin() as connection:
            df.to_sql(table_name, connection, if_exists="replace", index=False)

    @classmethod
    def ingest_file(
        cls,
        db: Session,
        user: User,
        file: UploadFile,
        name: str | None = None,
        description: str | None = None,
    ) -> DataSource:
        suffix = Path(file.filename or "dataset.csv").suffix.lower()
        content = file.file.read()
        if suffix == ".csv":
            frames = {Path(file.filename or "dataset").stem: pd.read_csv(BytesIO(content))}
        elif suffix in {".xls", ".xlsx"}:
            frames = pd.read_excel(BytesIO(content), sheet_name=None)
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only CSV and Excel files are supported.",
            )

        table_profiles: list[dict[str, Any]] = []
        table_names: list[str] = []
        for sheet_name, frame in frames.items():
            coerced = cls._coerce_dataframe(frame)
            table_name = cls._unique_table_name(name or f"{Path(file.filename or 'dataset').stem}_{sheet_name}")
            cls._write_table(table_name, coerced)
            table_profiles.append(SchemaService.profile_dataframe(table_name, coerced))
            table_names.append(table_name)

        datasource = DataSource(
            name=name or Path(file.filename or "dataset").stem,
            source_type="file",
            description=description,
            table_names=table_names,
            metadata_json={
                "file_name": file.filename,
                "tables": table_profiles,
            },
            last_synced_at=datetime.utcnow(),
            owner_id=user.id,
        )
        db.add(datasource)
        db.commit()
        db.refresh(datasource)
        return datasource

    @classmethod
    def ingest_api(cls, db: Session, user: User, payload: APIConnectRequest) -> DataSource:
        if payload.sample_payload is not None:
            api_payload = payload.sample_payload
        elif payload.url:
            response = httpx.request(
                payload.method.upper(),
                payload.url,
                headers=payload.headers,
                params=payload.params,
                timeout=30.0,
            )
            response.raise_for_status()
            api_payload = response.json()
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Provide either a URL or a sample payload for API ingestion.",
            )

        records = extract_json_path(api_payload, payload.records_path)
        if isinstance(records, dict):
            records = [records]
        if not isinstance(records, list):
            records = [{"value": records}]

        frame = pd.json_normalize(records)
        coerced = cls._coerce_dataframe(frame)
        table_name = cls._unique_table_name(payload.table_name or payload.name)
        cls._write_table(table_name, coerced)
        profile = SchemaService.profile_dataframe(table_name, coerced)

        datasource = DataSource(
            name=payload.name,
            source_type="api",
            description=payload.description or payload.url,
            table_names=[table_name],
            connection_uri=payload.url,
            metadata_json={"tables": [profile], "api_config": payload.model_dump(exclude={"sample_payload"})},
            last_synced_at=datetime.utcnow(),
            owner_id=user.id,
        )
        db.add(datasource)
        db.commit()
        db.refresh(datasource)
        return datasource

    @classmethod
    def ingest_database(cls, db: Session, user: User, payload: DatabaseConnectRequest) -> DataSource:
        remote_engine = create_engine(payload.connection_uri, future=True)
        inspector = inspect(remote_engine)
        available_tables = payload.tables or inspector.get_table_names(schema=payload.schema_name)
        if not available_tables:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No tables were discovered in the remote database.",
            )

        metadata = MetaData()
        imported_tables: list[str] = []
        profiles: list[dict[str, Any]] = []
        with remote_engine.connect() as connection:
            for original_table in available_tables:
                table_obj = Table(
                    original_table,
                    metadata,
                    schema=payload.schema_name,
                    autoload_with=remote_engine,
                )
                query = select(table_obj).limit(payload.row_limit)
                frame = pd.read_sql(query, connection)
                coerced = cls._coerce_dataframe(frame)
                local_table = cls._unique_table_name(f"{payload.name}_{original_table}")
                cls._write_table(local_table, coerced)
                imported_tables.append(local_table)
                profile = SchemaService.profile_dataframe(local_table, coerced)
                profile["source_table"] = original_table
                profiles.append(profile)

        datasource = DataSource(
            name=payload.name,
            source_type="database",
            description=payload.description,
            table_names=imported_tables,
            connection_uri=payload.connection_uri,
            metadata_json={"tables": profiles, "schema": payload.schema_name},
            last_synced_at=datetime.utcnow(),
            owner_id=user.id,
        )
        db.add(datasource)
        db.commit()
        db.refresh(datasource)
        return datasource
