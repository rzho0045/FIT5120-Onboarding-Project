"""FastAPI application entry point for Sensory Routes Phase 1."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import health, navigation, places, routes
from app.core.config import get_settings
from app.core.error_handlers import register_error_handlers


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description="Phase 1 API foundation for Sensory Routes.",
        debug=settings.is_debug,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization"],
    )
    register_error_handlers(app)

    app.include_router(health.router, prefix=settings.api_prefix)
    app.include_router(places.router, prefix=settings.api_prefix)
    app.include_router(routes.router, prefix=settings.api_prefix)
    app.include_router(navigation.router, prefix=settings.api_prefix)
    return app


app = create_app()
