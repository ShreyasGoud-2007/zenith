"""FastAPI application entrypoint."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Response
from fastapi.middleware.cors import CORSMiddleware

from app.repositories.orm import Base
from app.repositories.sqlite import create_db_engine, create_session_factory
from app.routers.alerts import router as alerts_router
from app.settings import Settings, get_settings


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create the FastAPI application instance.

    Args:
        settings: Optional pre-loaded settings instance for tests; if omitted,
            validated from environment during app lifespan startup.
    """
    _settings = settings

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        nonlocal _settings
        if _settings is None:
            _settings = get_settings()
        engine = create_db_engine(_settings.database_url)
        Base.metadata.create_all(engine)
        _app.state.session_factory = create_session_factory(_settings.database_url)
        try:
            yield
        finally:
            engine.dispose()

    application = FastAPI(
        title="Phantom Radar API",
        version="0.1.0",
        docs_url=None,
        redoc_url=None,
        lifespan=lifespan,
    )

    # CORS — allow the React dev server and any origins listed in settings
    _cors_origins = (
        _settings.allowed_origins.split(",") if _settings is not None
        else ["http://localhost:3000"]
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=_cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization"],
    )

    # Routers
    application.include_router(alerts_router, prefix="/api")

    @application.get("/healthz", status_code=204, response_class=Response)
    async def healthz() -> Response:
        """Liveness probe endpoint returning no payload data."""
        return Response(status_code=204)

    return application


app = create_app()
