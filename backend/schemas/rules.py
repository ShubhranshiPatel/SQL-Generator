from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class BusinessRuleCreate(BaseModel):
    name: str = Field(min_length=2)
    description: str = Field(min_length=5)
    sql_expression: str = Field(min_length=1)
    synonyms: List[str] = Field(default_factory=list)


class BusinessRuleRead(BaseModel):
    id: str
    name: str
    description: str
    sql_expression: str
    synonyms: List[str]
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
