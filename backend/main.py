from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.core.config import settings
from backend.db.bootstrap import bootstrap_database
from backend.routes import auth, datasources, history, query, rules, schema


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version="1.0.0",
        description=(
            "AI-powered natural language SQL generator for business analytics "
            "with file ingestion, schema understanding, business rules, and "
            "safe query execution."
        ),
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(auth.router, prefix=settings.api_prefix)
    app.include_router(datasources.router, prefix=settings.api_prefix)
    app.include_router(schema.router, prefix=settings.api_prefix)
    app.include_router(rules.router, prefix=settings.api_prefix)
    app.include_router(query.router, prefix=settings.api_prefix)
    app.include_router(history.router, prefix=settings.api_prefix)

    @app.on_event("startup")
    def on_startup() -> None:
        bootstrap_database()

    @app.get("/health", tags=["health"])
    def healthcheck() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
