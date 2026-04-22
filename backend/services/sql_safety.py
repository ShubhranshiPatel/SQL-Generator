from __future__ import annotations

import re

from fastapi import HTTPException, status


BLOCKED_SQL_PATTERN = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|TRUNCATE|CREATE|REPLACE|MERGE|ATTACH|DETACH|PRAGMA)\b",
    re.IGNORECASE,
)
TABLE_PATTERN = re.compile(r'\b(?:FROM|JOIN)\s+("?[\w.]+"?)', re.IGNORECASE)
CTE_PATTERN = re.compile(r'\bWITH\s+([a-zA-Z_][\w]*)\s+AS\b', re.IGNORECASE)
CTE_CONTINUATION_PATTERN = re.compile(r',\s*([a-zA-Z_][\w]*)\s+AS\b', re.IGNORECASE)


class SQLSafetyGuard:
    @staticmethod
    def normalize(sql: str) -> str:
        sql = sql.replace("```sql", "").replace("```", "").strip()
        sql = re.sub(r"--.*?$", "", sql, flags=re.MULTILINE)
        sql = re.sub(r"/\*.*?\*/", "", sql, flags=re.DOTALL)
        sql = sql.strip().rstrip(";")
        return re.sub(r"\s+", " ", sql)

    @staticmethod
    def enforce_read_only(sql: str) -> None:
        if BLOCKED_SQL_PATTERN.search(sql):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only read-only SELECT queries are allowed.",
            )
        if not re.match(r"^(SELECT|WITH)\b", sql, re.IGNORECASE):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Generated SQL must start with SELECT or WITH.",
            )

    @staticmethod
    def validate_allowed_tables(sql: str, allowed_tables: list[str]) -> None:
        allowed = {table.lower() for table in allowed_tables}
        ctes = {name.lower() for name in CTE_PATTERN.findall(sql)}
        ctes.update(name.lower() for name in CTE_CONTINUATION_PATTERN.findall(sql))
        referenced: list[str] = []
        for match in TABLE_PATTERN.findall(sql):
            clean = match.replace('"', "").split(".")[-1].lower()
            referenced.append(clean)
        disallowed = [table for table in referenced if table not in allowed and table not in ctes]
        if disallowed:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Query referenced unknown tables: {', '.join(sorted(set(disallowed)))}.",
            )

    @staticmethod
    def enforce_limit(sql: str, max_rows: int) -> str:
        if re.search(r"\bLIMIT\s+\d+\b", sql, re.IGNORECASE):
            return sql
        return f"{sql} LIMIT {max_rows}"

    @classmethod
    def validate_and_rewrite(cls, sql: str, allowed_tables: list[str], max_rows: int) -> str:
        normalized = cls.normalize(sql)
        cls.enforce_read_only(normalized)
        cls.validate_allowed_tables(normalized, allowed_tables)
        return cls.enforce_limit(normalized, max_rows)
