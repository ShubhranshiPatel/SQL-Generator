from __future__ import annotations

import time
from typing import Any

from sqlalchemy import text

from backend.core.config import settings
from backend.db.session import engine


class QueryExecutor:
    @staticmethod
    def execute(sql: str) -> tuple[list[str], list[dict[str, Any]]]:
        start = time.perf_counter()
        with engine.connect() as connection:
            if settings.database_url.startswith("sqlite"):
                connection.exec_driver_sql(f"PRAGMA busy_timeout = {settings.query_timeout_seconds * 1000}")
            connection.exec_driver_sql(f"EXPLAIN QUERY PLAN {sql}")
            result = connection.execute(text(sql))
            rows = [dict(row._mapping) for row in result]
            columns = list(result.keys())
        elapsed = time.perf_counter() - start
        if elapsed > settings.query_timeout_seconds:
            raise TimeoutError("Query exceeded the configured execution timeout.")
        return columns, rows
