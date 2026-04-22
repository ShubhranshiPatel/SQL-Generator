from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from backend.db.models import QueryHistory, User
from backend.schemas.query import QueryRequest
from backend.services.ai_clients import LLMClient
from backend.services.business_rules import BusinessRuleService
from backend.services.common import quote_identifier, tokenize
from backend.services.insights import build_chart_spec, build_insights
from backend.services.query_executor import QueryExecutor
from backend.services.schema_service import SchemaService
from backend.services.sql_safety import SQLSafetyGuard


SYSTEM_PROMPT = (
    "You are an expert SQL analyst. Generate only valid SQL using provided schema. "
    "Use business definitions when relevant. Never invent columns or tables. "
    "Return SELECT queries only. Optimize performance. Use LIMIT when no explicit row count requested."
)

CONCEPT_SYNONYMS = {
    "customer": ["customer", "client", "buyer", "account"],
    "product": ["product", "item", "sku"],
    "region": ["region", "area", "territory", "zone", "state"],
    "revenue": ["revenue", "sales", "turnover", "gmv", "amount"],
    "profit": ["profit", "margin", "earnings"],
    "order": ["order", "orders", "purchase", "booking", "transaction"],
    "quantity": ["quantity", "units", "volume"],
    "price": ["price", "rate", "unit_price"],
    "cost": ["cost", "expense"],
    "date": ["date", "time", "created", "ordered", "month", "quarter", "year"],
}


@dataclass
class TimeFilter:
    condition: str | None
    label: str | None


class HeuristicSQLPlanner:
    def __init__(self, question: str, table_context: dict[str, Any], matched_rules: list[Any]) -> None:
        self.question = question
        self.question_lower = question.lower()
        self.tokens = set(tokenize(question))
        self.table_context = table_context
        self.table = table_context["table"]
        self.table_name = self.table["table_name"]
        self.matched_rules = matched_rules
        self.column_names = [column["name"] for column in self.table.get("columns", [])]

    def build(self, max_rows: int) -> tuple[str, dict[str, Any]]:
        if self._is_repeat_customer_query():
            sql, explanation = self._build_repeat_customer_query(max_rows)
        elif self._is_declining_query():
            sql, explanation = self._build_declining_query(max_rows)
        else:
            sql, explanation = self._build_aggregation_query(max_rows)
        return sql, explanation

    def _is_repeat_customer_query(self) -> bool:
        return "repeat" in self.tokens and ("customer" in self.tokens or "customers" in self.tokens)

    def _is_declining_query(self) -> bool:
        return "declining" in self.tokens or ("decline" in self.tokens and "revenue" in self.tokens)

    def _column_candidates(self, concept: str) -> list[str]:
        synonyms = set(CONCEPT_SYNONYMS.get(concept, [concept]))
        matches: list[tuple[int, str]] = []
        for column in self.table.get("columns", []):
            aliases = set(column.get("aliases", []))
            score = len(synonyms & aliases)
            if concept in aliases:
                score += 2
            if score > 0:
                matches.append((score, column["name"]))
        return [column for _, column in sorted(matches, reverse=True)]

    def _best_column(self, concept: str) -> str | None:
        candidates = self._column_candidates(concept)
        return candidates[0] if candidates else None

    def _numeric_columns(self) -> list[str]:
        return [column["name"] for column in self.table.get("columns", []) if column.get("is_numeric")]

    def _time_column(self) -> str | None:
        for column in self.table.get("columns", []):
            if column.get("is_date"):
                return column["name"]
        return self._best_column("date")

    def _detect_limit(self, max_rows: int) -> int:
        match = re.search(r"\btop\s+(\d+)\b", self.question_lower)
        if match:
            return min(int(match.group(1)), max_rows)
        match = re.search(r"\blimit\s+(\d+)\b", self.question_lower)
        if match:
            return min(int(match.group(1)), max_rows)
        return max_rows

    def _dimension_columns(self) -> list[str]:
        dimensions: list[str] = []
        for concept in ("customer", "product", "region"):
            column = self._best_column(concept)
            if column and any(term in self.question_lower for term in CONCEPT_SYNONYMS[concept]):
                dimensions.append(column)
        if any(phrase in self.question_lower for phrase in ("by month", "monthly", "month wise", "month-over-month")) and self._time_column():
            dimensions.append(self._time_column())
        return list(dict.fromkeys(dimensions))

    def _metric_expression(self) -> tuple[str, str, str]:
        if any(word in self.tokens for word in ("count", "number")) and "customer" not in self.tokens:
            order_column = self._best_column("order") or "*"
            base = quote_identifier(order_column) if order_column != "*" else "*"
            aggregate = f"COUNT({base})" if order_column != "*" else "COUNT(*)"
            return aggregate, "record_count", base

        for concept in ("profit", "revenue"):
            if any(word in self.question_lower for word in CONCEPT_SYNONYMS[concept]):
                direct_column = self._best_column(concept)
                if direct_column:
                    function = "AVG" if any(term in self.tokens for term in ("average", "avg")) else "SUM"
                    base_expression = quote_identifier(direct_column)
                    return f"{function}({base_expression})", concept, base_expression
                for rule in self.matched_rules:
                    if rule.name == concept:
                        expression = BusinessRuleService.quote_rule_expression(rule.sql_expression, self.column_names)
                        function = "AVG" if any(term in self.tokens for term in ("average", "avg")) else "SUM"
                        return f"{function}({expression})", concept, expression

        for numeric_column in self._numeric_columns():
            function = "AVG" if any(term in self.tokens for term in ("average", "avg")) else "SUM"
            base_expression = quote_identifier(numeric_column)
            return f"{function}({base_expression})", numeric_column, base_expression
        return "COUNT(*)", "record_count", "*"

    def _time_filter(self) -> TimeFilter:
        time_column = self._time_column()
        if not time_column:
            return TimeFilter(None, None)

        today = date.today()
        time_ref = quote_identifier(time_column)

        def between(start_date: date, end_date: date, label: str) -> TimeFilter:
            return TimeFilter(
                f"date({time_ref}) >= '{start_date.isoformat()}' AND date({time_ref}) <= '{end_date.isoformat()}'",
                label,
            )

        if "this month" in self.question_lower:
            start = today.replace(day=1)
            next_month = (start.replace(day=28) + timedelta(days=4)).replace(day=1)
            end = next_month - timedelta(days=1)
            return between(start, end, "this month")
        if "last month" in self.question_lower:
            start = (today.replace(day=1) - timedelta(days=1)).replace(day=1)
            end = today.replace(day=1) - timedelta(days=1)
            return between(start, end, "last month")
        if "this year" in self.question_lower:
            return between(date(today.year, 1, 1), date(today.year, 12, 31), "this year")
        if "last year" in self.question_lower:
            return between(date(today.year - 1, 1, 1), date(today.year - 1, 12, 31), "last year")
        if "today" in self.tokens:
            return between(today, today, "today")
        if "yesterday" in self.tokens:
            yesterday = today - timedelta(days=1)
            return between(yesterday, yesterday, "yesterday")

        year_match = re.search(r"\b(20\d{2})\b", self.question_lower)
        if year_match:
            year = int(year_match.group(1))
            return between(date(year, 1, 1), date(year, 12, 31), str(year))

        if "last quarter" in self.question_lower:
            current_quarter = ((today.month - 1) // 3) + 1
            quarter_end_month = (current_quarter - 1) * 3
            year = today.year
            if quarter_end_month == 0:
                quarter_end_month = 12
                year -= 1
            quarter_start_month = quarter_end_month - 2
            start = date(year, quarter_start_month, 1)
            if quarter_end_month == 12:
                end = date(year, 12, 31)
            else:
                end = date(year, quarter_end_month + 1, 1) - timedelta(days=1)
            return between(start, end, "last quarter")

        return TimeFilter(None, None)

    def _build_repeat_customer_query(self, max_rows: int) -> tuple[str, dict[str, Any]]:
        customer_column = self._best_column("customer")
        if customer_column is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Could not locate a customer column for the repeat customer query.",
            )
        order_column = self._best_column("order")
        threshold_match = re.search(r"more than\s+(\d+)\s+orders?", self.question_lower)
        threshold = int(threshold_match.group(1)) if threshold_match else 1
        time_filter = self._time_filter()
        count_target = quote_identifier(order_column) if order_column else "*"
        where_clause = f" WHERE {time_filter.condition}" if time_filter.condition else ""
        sql = (
            f"SELECT {quote_identifier(customer_column)} AS customer, "
            f"COUNT({count_target}) AS order_count "
            f"FROM {quote_identifier(self.table_name)}"
            f"{where_clause} "
            f"GROUP BY {quote_identifier(customer_column)} "
            f"HAVING COUNT({count_target}) > {threshold} "
            f"ORDER BY order_count DESC, {quote_identifier(customer_column)} ASC "
            f"LIMIT {self._detect_limit(max_rows)}"
        )
        explanation = {
            "mode": "heuristic",
            "tables_used": [self.table_name],
            "business_rules_used": [],
            "time_filter": time_filter.label,
            "reasoning": "Matched repeat-customer pattern and built a grouped HAVING query.",
        }
        return sql, explanation

    def _build_declining_query(self, max_rows: int) -> tuple[str, dict[str, Any]]:
        dimension = self._best_column("product") or self._best_column("customer") or self._best_column("region")
        metric_expr, metric_alias, base_metric_expr = self._metric_expression()
        time_column = self._time_column()
        if not dimension or not time_column:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Decline analysis requires both a dimension column and a date column.",
            )

        today = date.today()
        current_quarter = ((today.month - 1) // 3) + 1
        current_start_month = ((current_quarter - 2) * 3) + 1
        current_year = today.year
        if current_start_month <= 0:
            current_start_month += 12
            current_year -= 1
        previous_start_month = current_start_month - 3
        previous_year = current_year
        if previous_start_month <= 0:
            previous_start_month += 12
            previous_year -= 1

        previous_start = date(previous_year, previous_start_month, 1)
        current_start = date(current_year, current_start_month, 1)
        if current_start_month == 10:
            current_end = date(current_year, 12, 31)
        else:
            current_end = date(current_year, current_start_month + 3, 1) - timedelta(days=1)

        quoted_dimension = quote_identifier(dimension)
        quoted_date = quote_identifier(time_column)
        sql = f"""
            WITH quarterly_revenue AS (
                SELECT
                    {quoted_dimension} AS dimension_value,
                    SUM(CASE
                        WHEN date({quoted_date}) >= '{previous_start.isoformat()}'
                         AND date({quoted_date}) < '{current_start.isoformat()}'
                        THEN {base_metric_expr if base_metric_expr != '*' else 1}
                        ELSE 0
                    END) AS previous_period,
                    SUM(CASE
                        WHEN date({quoted_date}) >= '{current_start.isoformat()}'
                         AND date({quoted_date}) <= '{current_end.isoformat()}'
                        THEN {base_metric_expr if base_metric_expr != '*' else 1}
                        ELSE 0
                    END) AS current_period
                FROM {quote_identifier(self.table_name)}
                GROUP BY {quoted_dimension}
            )
            SELECT
                dimension_value,
                previous_period,
                current_period,
                current_period - previous_period AS {metric_alias}_change
            FROM quarterly_revenue
            WHERE current_period < previous_period
            ORDER BY {metric_alias}_change ASC
            LIMIT {self._detect_limit(max_rows)}
        """
        explanation = {
            "mode": "heuristic",
            "tables_used": [self.table_name],
            "business_rules_used": [rule.name for rule in self.matched_rules],
            "time_filter": "last quarter versus previous quarter",
            "reasoning": "Matched decline pattern and compared current quarter against the previous quarter.",
        }
        return sql, explanation

    def _build_aggregation_query(self, max_rows: int) -> tuple[str, dict[str, Any]]:
        metric_expr, metric_alias, _ = self._metric_expression()
        dimensions = self._dimension_columns()
        time_filter = self._time_filter()
        select_parts = []
        group_by_parts = []
        order_by = f"{metric_alias} DESC"

        for dimension in dimensions:
            alias = dimension
            if dimension == self._time_column() and "month" in self.tokens:
                select_parts.append(
                    f"strftime('%Y-%m', date({quote_identifier(dimension)})) AS month"
                )
                group_by_parts.append("strftime('%Y-%m', date(" + quote_identifier(dimension) + "))")
                alias = "month"
            else:
                select_parts.append(quote_identifier(dimension))
                group_by_parts.append(quote_identifier(dimension))
            if "top" not in self.tokens:
                order_by = alias

        select_parts.append(f"{metric_expr} AS {metric_alias}")
        where_clauses = [time_filter.condition] if time_filter.condition else []
        sql = f"SELECT {', '.join(select_parts)} FROM {quote_identifier(self.table_name)}"
        if where_clauses:
            sql += " WHERE " + " AND ".join(where_clauses)
        if group_by_parts:
            sql += " GROUP BY " + ", ".join(group_by_parts)
        if "declining" not in self.tokens:
            sql += f" ORDER BY {order_by}"
        sql += f" LIMIT {self._detect_limit(max_rows)}"
        explanation = {
            "mode": "heuristic",
            "tables_used": [self.table_name],
            "business_rules_used": [rule.name for rule in self.matched_rules],
            "time_filter": time_filter.label,
            "reasoning": "Used the highest scoring table, matched dimensions and metrics from schema aliases, and applied row limits.",
        }
        return sql, explanation


class NaturalLanguageSQLService:
    def __init__(self) -> None:
        self.llm_client = LLMClient()

    def _build_prompt(
        self,
        question: str,
        relevant_tables: list[dict[str, Any]],
        matched_rules: list[Any],
    ) -> str:
        table_descriptions: list[str] = []
        for item in relevant_tables:
            table = item["table"]
            column_descriptions = ", ".join(
                f"{column['name']} ({column['dtype']})"
                for column in table.get("columns", [])
            )
            table_descriptions.append(
                f"Table {table['table_name']} with columns: {column_descriptions}."
            )
        rule_descriptions = [
            f"{rule.name}: {rule.description}. SQL expression: {rule.sql_expression}"
            for rule in matched_rules
        ]
        return (
            f"Question: {question}\n"
            f"Available schema:\n- " + "\n- ".join(table_descriptions) + "\n"
            f"Business rules:\n- " + ("\n- ".join(rule_descriptions) if rule_descriptions else "None")
        )

    def answer_query(
        self,
        db: Session,
        user: User,
        payload: QueryRequest,
    ) -> dict[str, Any]:
        relevant_tables = SchemaService.retrieve_relevant_tables(
            db=db,
            user=user,
            question=payload.question,
            data_source_ids=payload.data_source_ids,
        )
        if not relevant_tables:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No data sources are available. Upload a file or connect a source first.",
            )

        rules = BusinessRuleService.list_rules(db)
        matched_rules = BusinessRuleService.match_rules(payload.question, rules)
        prompt = self._build_prompt(payload.question, relevant_tables, matched_rules)

        sql: str | None = None
        explanation: dict[str, Any] = {}
        llm_candidate = self.llm_client.generate_sql(SYSTEM_PROMPT, prompt)
        allowed_tables = [item["table"]["table_name"] for item in relevant_tables]
        if llm_candidate:
            try:
                sql = SQLSafetyGuard.validate_and_rewrite(
                    llm_candidate,
                    allowed_tables=allowed_tables,
                    max_rows=payload.max_rows,
                )
                explanation = {
                    "mode": "llm",
                    "tables_used": allowed_tables,
                    "business_rules_used": [rule.name for rule in matched_rules],
                    "time_filter": None,
                    "reasoning": "Generated by configured LLM provider with schema retrieval context.",
                }
            except HTTPException:
                sql = None

        if sql is None:
            planner = HeuristicSQLPlanner(payload.question, relevant_tables[0], matched_rules)
            sql, explanation = planner.build(payload.max_rows)
            sql = SQLSafetyGuard.validate_and_rewrite(
                sql,
                allowed_tables=allowed_tables,
                max_rows=payload.max_rows,
            )

        columns, rows = QueryExecutor.execute(sql)
        chart = build_chart_spec(rows, payload.question)
        insights = build_insights(rows, chart, payload.question)

        history = QueryHistory(
            user_id=user.id,
            question=payload.question,
            generated_sql=sql,
            status="success",
            data_source_ids=payload.data_source_ids or [item["source_id"] for item in relevant_tables],
            explanation=explanation,
            chart_spec=chart,
            result_preview=rows[:10],
        )
        db.add(history)
        db.commit()
        db.refresh(history)

        return {
            "history_id": history.id,
            "sql": sql,
            "columns": columns,
            "rows": rows,
            "explanation": explanation,
            "chart": chart,
            "insights": insights,
        }
