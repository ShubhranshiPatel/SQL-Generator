from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class QueryRequest(BaseModel):
    question: str = Field(min_length=3)
    data_source_ids: List[str] = Field(default_factory=list)
    max_rows: int = Field(default=100, ge=1, le=500)


class QueryResponse(BaseModel):
    history_id: str
    sql: str
    columns: List[str]
    rows: List[Dict[str, Any]]
    explanation: Dict[str, Any]
    chart: Dict[str, Any]
    insights: List[str]


class HistoryRead(BaseModel):
    id: str
    question: str
    generated_sql: str
    status: str
    explanation: Dict[str, Any]
    chart_spec: Dict[str, Any]
    result_preview: List[Dict[str, Any]]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DashboardWidget(BaseModel):
    title: str
    query_history_id: str
    chart_override: Optional[Dict[str, Any]] = None


class DashboardCreate(BaseModel):
    name: str
    description: Optional[str] = None
    widgets: List[DashboardWidget] = Field(default_factory=list)


class DashboardRead(BaseModel):
    id: str
    name: str
    description: Optional[str]
    widgets: List[Dict[str, Any]]
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
