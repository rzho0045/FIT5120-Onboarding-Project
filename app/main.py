"""FastAPI application entry point for Sensory Routes Phase 1."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import health, navigation, places, routes
from app.core.config import get_settings
from app.core.error_handlers import register_error_handlers


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title="Sensory Routes API")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type"],
    )
    register_error_handlers(app)

    app.include_router(health.router, prefix="/api")
    app.include_router(places.router, prefix="/api")
    app.include_router(routes.router, prefix="/api")
    app.include_router(navigation.router, prefix="/api")
    return app


app = create_app()
