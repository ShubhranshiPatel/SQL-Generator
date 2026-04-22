from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class APIConnectRequest(BaseModel):
    name: str
    url: Optional[str] = None
    method: str = "GET"
    headers: Dict[str, str] = Field(default_factory=dict)
    params: Dict[str, Any] = Field(default_factory=dict)
    table_name: Optional[str] = None
    records_path: Optional[str] = None
    sample_payload: Optional[Any] = None
    description: Optional[str] = None


class DatabaseConnectRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    name: str
    connection_uri: str
    tables: List[str] = Field(default_factory=list)
    schema_name: Optional[str] = Field(default=None, alias="schema")
    row_limit: int = Field(default=50000, ge=1, le=100000)
    description: Optional[str] = None


class DataSourceRead(BaseModel):
    id: str
    name: str
    source_type: str
    description: Optional[str]
    table_names: List[str]
    metadata_json: Dict[str, Any]
    created_at: datetime
    updated_at: datetime
    last_synced_at: Optional[datetime]

    model_config = ConfigDict(from_attributes=True)


class SchemaResponse(BaseModel):
    sources: List[Dict[str, Any]]
    relationships: List[Dict[str, Any]]
