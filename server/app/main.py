"""FastAPI application entrypoint (minimal skeleton)."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Response

from app.settings import Settings, get_settings


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create the FastAPI application instance.

    Args:
        settings: Optional pre-loaded settings instance for tests; if omitted,
            validated from environment during app lifespan startup.
    """

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        if settings is None:
            get_settings()
        yield

    application = FastAPI(
        title="Phantom Radar API",
        version="0.1.0",
        docs_url=None,
        redoc_url=None,
        lifespan=lifespan,
    )

    @application.get("/healthz", status_code=204, response_class=Response)
    async def healthz() -> Response:
        """Liveness probe endpoint returning no payload data."""
        return Response(status_code=204)

    return application


app = create_app()
