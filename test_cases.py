from __future__ import annotations

import csv
import io
import os
import sqlite3
import tempfile
import uuid
from datetime import date, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


TEST_DB_PATH = Path(tempfile.gettempdir()) / f"nlsql_test_{uuid.uuid4().hex}.db"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH.as_posix()}"
os.environ["LLM_PROVIDER"] = "heuristic"

from backend.main import create_app


def quarter_windows(today: date) -> tuple[date, date]:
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

    return date(previous_year, previous_start_month, 1), date(current_year, current_start_month, 1)


def build_orders_csv() -> bytes:
    today = date.today()
    month_row_1 = today.replace(day=5)
    month_row_2 = today.replace(day=10)
    month_row_3 = today.replace(day=15)
    previous_month = (today.replace(day=1) - timedelta(days=2)).replace(day=10)
    previous_quarter_start, last_quarter_start = quarter_windows(today)

    rows = [
        {"order_id": 1, "customer_name": "Alice", "product_name": "Widget A", "region": "North", "amount": 2500, "quantity": 10, "price": 250, "cost": 1800, "order_date": month_row_1.isoformat()},
        {"order_id": 2, "customer_name": "Alice", "product_name": "Widget B", "region": "North", "amount": 1500, "quantity": 5, "price": 300, "cost": 900, "order_date": month_row_2.isoformat()},
        {"order_id": 3, "customer_name": "Bob", "product_name": "Widget C", "region": "West", "amount": 1200, "quantity": 4, "price": 300, "cost": 860, "order_date": month_row_2.isoformat()},
        {"order_id": 4, "customer_name": "Alice", "product_name": "Widget D", "region": "North", "amount": 800, "quantity": 2, "price": 400, "cost": 450, "order_date": month_row_3.isoformat()},
        {"order_id": 5, "customer_name": "Cara", "product_name": "Widget E", "region": "South", "amount": 700, "quantity": 2, "price": 350, "cost": 200, "order_date": previous_month.isoformat()},
        {"order_id": 6, "customer_name": "Dan", "product_name": "Alpha", "region": "East", "amount": 1000, "quantity": 5, "price": 200, "cost": 600, "order_date": (previous_quarter_start + timedelta(days=5)).isoformat()},
        {"order_id": 7, "customer_name": "Dan", "product_name": "Alpha", "region": "East", "amount": 900, "quantity": 5, "price": 180, "cost": 580, "order_date": (previous_quarter_start + timedelta(days=30)).isoformat()},
        {"order_id": 8, "customer_name": "Dan", "product_name": "Alpha", "region": "East", "amount": 400, "quantity": 2, "price": 200, "cost": 220, "order_date": (last_quarter_start + timedelta(days=7)).isoformat()},
        {"order_id": 9, "customer_name": "Eli", "product_name": "Beta", "region": "West", "amount": 500, "quantity": 2, "price": 250, "cost": 300, "order_date": (previous_quarter_start + timedelta(days=10)).isoformat()},
        {"order_id": 10, "customer_name": "Eli", "product_name": "Beta", "region": "West", "amount": 850, "quantity": 3, "price": 283.33, "cost": 420, "order_date": (last_quarter_start + timedelta(days=9)).isoformat()},
    ]

    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue().encode("utf-8")


@pytest.fixture(scope="session")
def client() -> TestClient:
    app = create_app()
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(scope="session", autouse=True)
def admin_headers(client: TestClient) -> dict[str, str]:
    response = client.post(
        "/api/auth/register",
        json={
            "full_name": "Admin User",
            "email": "admin@test.com",
            "password": "strongpass123",
        },
    )
    assert response.status_code == 200, response.text
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="session")
def uploaded_orders_source(client: TestClient, admin_headers: dict[str, str]) -> str:
    response = client.post(
        "/api/upload",
        headers=admin_headers,
        files={"file": ("orders.csv", build_orders_csv(), "text/csv")},
        data={"name": "orders_warehouse", "description": "Sales order export"},
    )
    assert response.status_code == 200, response.text
    return response.json()["id"]


def test_register_and_login_flow(client: TestClient) -> None:
    email = f"user_{uuid.uuid4().hex[:6]}@test.com"
    register_response = client.post(
        "/api/auth/register",
        json={"full_name": "Analyst User", "email": email, "password": "strongpass123"},
    )
    assert register_response.status_code == 200, register_response.text
    assert register_response.json()["token_type"] == "bearer"

    login_response = client.post(
        "/api/auth/login",
        json={"email": email, "password": "strongpass123"},
    )
    assert login_response.status_code == 200, login_response.text
    assert "access_token" in login_response.json()


def test_upload_schema_and_top_customer_query(
    client: TestClient,
    admin_headers: dict[str, str],
    uploaded_orders_source: str,
) -> None:
    schema_response = client.get("/api/schema", headers=admin_headers)
    assert schema_response.status_code == 200, schema_response.text
    schema = schema_response.json()
    assert schema["sources"]
    assert any("orders_warehouse" in source["name"] for source in schema["sources"])

    query_response = client.post(
        "/api/query",
        headers=admin_headers,
        json={
            "question": "Show top 2 customers by sales this month",
            "data_source_ids": [uploaded_orders_source],
            "max_rows": 5,
        },
    )
    assert query_response.status_code == 200, query_response.text
    payload = query_response.json()
    assert payload["sql"].upper().startswith("SELECT")
    assert "LIMIT" in payload["sql"].upper()
    assert "DELETE" not in payload["sql"].upper()
    assert payload["rows"][0]["customer_name"] == "Alice"


def test_repeat_customer_query_and_history(
    client: TestClient,
    admin_headers: dict[str, str],
    uploaded_orders_source: str,
) -> None:
    query_response = client.post(
        "/api/query",
        headers=admin_headers,
        json={
            "question": "Find repeat customers with more than 2 orders",
            "data_source_ids": [uploaded_orders_source],
            "max_rows": 10,
        },
    )
    assert query_response.status_code == 200, query_response.text
    payload = query_response.json()
    assert payload["rows"][0]["customer"] == "Alice"
    assert payload["rows"][0]["order_count"] == 3

    history_response = client.get("/api/history", headers=admin_headers)
    assert history_response.status_code == 200, history_response.text
    assert any("repeat customers" in item["question"].lower() for item in history_response.json())


def test_declining_revenue_query_and_dashboard_creation(
    client: TestClient,
    admin_headers: dict[str, str],
    uploaded_orders_source: str,
) -> None:
    query_response = client.post(
        "/api/query",
        headers=admin_headers,
        json={
            "question": "Which products had declining revenue in the last quarter?",
            "data_source_ids": [uploaded_orders_source],
            "max_rows": 10,
        },
    )
    assert query_response.status_code == 200, query_response.text
    payload = query_response.json()
    assert any(row["dimension_value"] == "Alpha" for row in payload["rows"])

    dashboard_response = client.post(
        "/api/dashboards",
        headers=admin_headers,
        json={
            "name": "Revenue Watchlist",
            "description": "Tracks declining products",
            "widgets": [{"title": "Declining products", "query_history_id": payload["history_id"]}],
        },
    )
    assert dashboard_response.status_code == 200, dashboard_response.text
    assert dashboard_response.json()["name"] == "Revenue Watchlist"


def test_rule_creation_and_api_database_connectors(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    rule_response = client.post(
        "/api/rules",
        headers=admin_headers,
        json={
            "name": "net_revenue",
            "description": "Net revenue after discounts",
            "sql_expression": "(amount - discount)",
            "synonyms": ["takehome sales"],
        },
    )
    assert rule_response.status_code == 200, rule_response.text
    assert rule_response.json()["name"] == "net_revenue"

    api_response = client.post(
        "/api/connect-api",
        headers=admin_headers,
        json={
            "name": "api_sales",
            "records_path": "records",
            "sample_payload": {
                "records": [
                    {"customer_name": "Nova Retail", "amount": 900, "order_date": date.today().isoformat()},
                    {"customer_name": "Nova Retail", "amount": 300, "order_date": date.today().isoformat()},
                    {"customer_name": "Atlas Stores", "amount": 700, "order_date": date.today().isoformat()},
                ]
            },
        },
    )
    assert api_response.status_code == 200, api_response.text
    api_source_id = api_response.json()["id"]

    api_query = client.post(
        "/api/query",
        headers=admin_headers,
        json={
            "question": "Show top 1 customers by sales this month",
            "data_source_ids": [api_source_id],
            "max_rows": 3,
        },
    )
    assert api_query.status_code == 200, api_query.text
    assert api_query.json()["rows"][0]["customer_name"] == "Nova Retail"

    remote_db_path = Path(tempfile.gettempdir()) / f"regional_{uuid.uuid4().hex}.db"
    connection = sqlite3.connect(remote_db_path)
    try:
        connection.execute(
            "CREATE TABLE regional_sales (region TEXT, quantity INTEGER, price REAL, cost REAL, order_date TEXT)"
        )
        connection.executemany(
            "INSERT INTO regional_sales VALUES (?, ?, ?, ?, ?)",
            [
                ("North", 10, 200, 1200, date.today().isoformat()),
                ("North", 4, 200, 520, date.today().isoformat()),
                ("South", 8, 180, 1000, date.today().isoformat()),
            ],
        )
        connection.commit()
    finally:
        connection.close()

    database_response = client.post(
        "/api/connect-database",
        headers=admin_headers,
        json={
            "name": "regional_sqlite",
            "connection_uri": f"sqlite:///{remote_db_path.as_posix()}",
        },
    )
    assert database_response.status_code == 200, database_response.text
    database_source_id = database_response.json()["id"]

    db_query = client.post(
        "/api/query",
        headers=admin_headers,
        json={
            "question": f"Give region-wise total profit for {date.today().year}",
            "data_source_ids": [database_source_id],
            "max_rows": 5,
        },
    )
    assert db_query.status_code == 200, db_query.text
    regions = {row["region"] for row in db_query.json()["rows"]}
    assert regions == {"North", "South"}
