"""FastAPI application entrypoint for the YouTube AI Agent backend."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api.planning import router as planning_router
from .api.research import router as research_router
from .api.script import router as script_router
from .api.production import router as production_router
from .api.upload import router as upload_router
from .config import get_settings
from . import providers  # noqa: F401  (registers all providers)


def create_app() -> FastAPI:
    """Build and configure the FastAPI application."""
    settings = get_settings()
    app = FastAPI(title=settings.app_name, version="0.4.1")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(research_router)
    app.include_router(planning_router)
    app.include_router(script_router)
    app.include_router(production_router)
    app.include_router(upload_router)

    @app.get("/health", tags=["health"])
    def health() -> dict[str, str]:
        return {"status": "ok", "service": settings.app_name}

    return app


app = create_app()
