"""Create and configure the Sensory Routes FastAPI application.

This module is intentionally small: it is the composition root for the backend.
It wires configuration, middleware, exception handling, and HTTP routers together
without containing business logic. Keeping the composition root separate makes it
possible for tests to import the same application object that Uvicorn serves.

The current integration branch uses deterministic in-memory services. Future
database repositories and external providers should be injected below or through
dedicated dependency factories without moving business rules into this module.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import health, navigation, places, routes
from app.core.config import get_settings
from app.core.error_handlers import register_error_handlers


def create_app() -> FastAPI:
    """Build a fully configured application instance.

    Returns:
        A FastAPI application exposing all endpoints below the ``/api`` prefix.
    """
    settings = get_settings()
    app = FastAPI(title="Sensory Routes API")

    # Browsers enforce CORS before JavaScript can call a different origin. The
    # allowed origins come from the environment so local, staging, and production
    # deployments can use different frontend URLs without changing application code.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type"],
    )
    # Register one error-envelope policy for validation, domain, and unexpected
    # failures. API modules can therefore raise typed exceptions instead of
    # constructing response bodies independently.
    register_error_handlers(app)

    # Each feature owns an APIRouter. The shared prefix keeps the public API
    # versioning boundary separate from feature-specific route declarations.
    app.include_router(health.router, prefix="/api")
    app.include_router(places.router, prefix="/api")
    app.include_router(routes.router, prefix="/api")
    app.include_router(navigation.router, prefix="/api")
    return app


# Uvicorn imports this module-level object with ``app.main:app``.
app = create_app()
