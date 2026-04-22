from __future__ import annotations

from collections import defaultdict
from typing import Any

import pandas as pd
from sqlalchemy.orm import Session

from backend.db.models import DataSource, User
from backend.services.common import tokenize, unique_list


SEMANTIC_ALIASES = {
    "customer": ["client", "buyer", "account"],
    "customers": ["client", "buyer", "accounts"],
    "revenue": ["sales", "turnover", "gmv", "income"],
    "profit": ["margin", "earnings"],
    "region": ["territory", "zone", "area", "state"],
    "product": ["item", "sku", "offering"],
    "order": ["purchase", "booking", "transaction"],
    "quantity": ["units", "volume"],
    "price": ["rate", "unit_price"],
    "date": ["day", "month", "quarter", "year", "created_at", "order_date"],
}


class SchemaService:
    @staticmethod
    def _column_aliases(column_name: str) -> list[str]:
        tokens = tokenize(column_name.replace("_", " "))
        aliases = list(tokens)
        for token in list(tokens):
            aliases.extend(SEMANTIC_ALIASES.get(token, []))
        return unique_list(aliases)

    @staticmethod
    def profile_dataframe(table_name: str, df: pd.DataFrame) -> dict[str, Any]:
        sample_rows = df.head(3).replace({pd.NA: None}).to_dict(orient="records")
        columns: list[dict[str, Any]] = []
        for column_name in df.columns:
            series = df[column_name]
            dtype = str(series.dtype)
            sample_values = [str(value) for value in series.dropna().head(3).tolist()]
            columns.append(
                {
                    "name": column_name,
                    "dtype": dtype,
                    "nullable_count": int(series.isna().sum()),
                    "is_numeric": bool(pd.api.types.is_numeric_dtype(series)),
                    "is_date": bool(
                        pd.api.types.is_datetime64_any_dtype(series)
                        or any(token in column_name.lower() for token in ("date", "time"))
                    ),
                    "sample_values": sample_values,
                    "aliases": SchemaService._column_aliases(column_name),
                }
            )
        return {
            "table_name": table_name,
            "row_count": int(len(df)),
            "columns": columns,
            "sample_rows": sample_rows,
        }

    @staticmethod
    def get_sources_for_user(
        db: Session,
        user: User,
        data_source_ids: list[str] | None = None,
    ) -> list[DataSource]:
        query = db.query(DataSource)
        if user.role != "admin":
            query = query.filter(DataSource.owner_id == user.id)
        if data_source_ids:
            query = query.filter(DataSource.id.in_(data_source_ids))
        return query.order_by(DataSource.created_at.desc()).all()

    @staticmethod
    def list_schema(
        db: Session,
        user: User,
        data_source_ids: list[str] | None = None,
    ) -> dict[str, Any]:
        sources = SchemaService.get_sources_for_user(db, user, data_source_ids)
        tables: list[dict[str, Any]] = []
        for source in sources:
            tables.extend(source.metadata_json.get("tables", []))
        relationships = SchemaService.infer_relationships(tables)
        return {
            "sources": [
                {
                    "id": source.id,
                    "name": source.name,
                    "source_type": source.source_type,
                    "table_names": source.table_names,
                    "metadata": source.metadata_json,
                }
                for source in sources
            ],
            "relationships": relationships,
        }

    @staticmethod
    def infer_relationships(tables: list[dict[str, Any]]) -> list[dict[str, Any]]:
        relationships: list[dict[str, Any]] = []
        indexed_columns: dict[str, list[str]] = defaultdict(list)
        for table in tables:
            for column in table.get("columns", []):
                column_name = column["name"]
                if column_name.endswith("_id") or column_name == "id":
                    indexed_columns[column_name].append(table["table_name"])
        for column_name, table_names in indexed_columns.items():
            if len(table_names) > 1:
                for source_table in table_names:
                    for target_table in table_names:
                        if source_table != target_table:
                            relationships.append(
                                {
                                    "source_table": source_table,
                                    "target_table": target_table,
                                    "column": column_name,
                                    "relationship_type": "inferred",
                                }
                            )
        return relationships

    @staticmethod
    def retrieve_relevant_tables(
        db: Session,
        user: User,
        question: str,
        data_source_ids: list[str] | None = None,
        limit: int = 3,
    ) -> list[dict[str, Any]]:
        question_tokens = set(tokenize(question))
        sources = SchemaService.get_sources_for_user(db, user, data_source_ids)
        scored: list[dict[str, Any]] = []
        for source in sources:
            for table in source.metadata_json.get("tables", []):
                table_tokens = set(tokenize(table["table_name"].replace("_", " ")))
                score = len(question_tokens & table_tokens) * 4
                for column in table.get("columns", []):
                    aliases = set(column.get("aliases", []))
                    score += len(question_tokens & aliases)
                if score > 0:
                    scored.append(
                        {
                            "source_id": source.id,
                            "source_name": source.name,
                            "table": table,
                            "score": score,
                        }
                    )
        if not scored:
            for source in sources:
                for table in source.metadata_json.get("tables", []):
                    scored.append(
                        {
                            "source_id": source.id,
                            "source_name": source.name,
                            "table": table,
                            "score": 0,
                        }
                    )
        return sorted(scored, key=lambda item: item["score"], reverse=True)[:limit]
