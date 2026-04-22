from __future__ import annotations

from datetime import date, datetime
from typing import Any


def _is_numeric(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _is_date_like(value: Any) -> bool:
    return isinstance(value, (date, datetime)) or (isinstance(value, str) and len(value) >= 10 and value[4] == "-")


def build_chart_spec(rows: list[dict[str, Any]], question: str) -> dict[str, Any]:
    if not rows:
        return {"type": "table", "title": "No results"}

    keys = list(rows[0].keys())
    numeric_keys = [key for key in keys if any(_is_numeric(row.get(key)) for row in rows)]
    categorical_keys = [key for key in keys if key not in numeric_keys]

    if not numeric_keys:
        return {"type": "table", "title": "Tabular result"}

    if categorical_keys:
        x_key = categorical_keys[0]
        y_key = numeric_keys[0]
        chart_type = "line" if any(_is_date_like(row.get(x_key)) for row in rows) else "bar"
        return {
            "type": chart_type,
            "title": f"{y_key.replace('_', ' ').title()} by {x_key.replace('_', ' ').title()}",
            "xKey": x_key,
            "yKey": y_key,
        }

    return {"type": "metric", "title": numeric_keys[0].replace("_", " ").title(), "valueKey": numeric_keys[0]}


def build_insights(rows: list[dict[str, Any]], chart: dict[str, Any], question: str) -> list[str]:
    if not rows:
        return ["No rows matched the question and selected data sources."]

    numeric_keys = [key for key in rows[0].keys() if any(_is_numeric(row.get(key)) for row in rows)]
    if not numeric_keys:
        return [f"Returned {len(rows)} records for the question: {question}."]

    key = numeric_keys[0]
    values = [float(row.get(key, 0) or 0) for row in rows]
    total = sum(values)
    insights = [f"Returned {len(rows)} rows with a combined {key.replace('_', ' ')} of {total:,.2f}."]

    if chart.get("xKey") and rows:
        top_row = max(rows, key=lambda row: float(row.get(key, 0) or 0))
        label = top_row.get(chart["xKey"])
        insights.append(f"Top performer: {label} with {float(top_row.get(key, 0) or 0):,.2f}.")

    if len(values) > 1:
        insights.append(f"Average {key.replace('_', ' ')} per row: {total / len(values):,.2f}.")
    return insights
