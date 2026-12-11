"""DEVORA – Intelligent Resource & Asset Management System.

FastAPI application factory and application instance.
Run with:  uvicorn app.main:app --reload
"""

from __future__ import annotations

import logging

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.docs import get_redoc_html, get_swagger_ui_html
from fastapi.openapi.utils import get_openapi
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from app.api.dependencies import require_authenticated_user
from app.api.routes import (
    allocations,
    assets,
    auth,
    categories,
    dashboard,
    health,
    history,
    locations,
    maintenance,
    users,
)
from app.core.config import get_settings
from app.core.exceptions import DevoraError, ForbiddenError, UnauthorizedError

logger = logging.getLogger("devora")


def create_app() -> FastAPI:
    settings = get_settings()

    if not settings.jwt_secret_key:
        raise RuntimeError("JWT_SECRET_KEY environment variable is required.")

    app = FastAPI(
        title=settings.app_title,
        version=settings.app_version,
        description=(
            "DEVORA is an intelligent resource and asset management platform for "
            "physical assets (computers, laptops, projectors, routers, laboratory "
            "equipment, office equipment). Manage registration, categories, locations, "
            "allocation, maintenance, history, and dashboard statistics."
        ),
        debug=settings.debug,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )

    if settings.cors_origins:
        if "*" in settings.cors_origins:
            raise RuntimeError("CORS_ORIGINS must contain explicit origins, not '*'.")
        app.add_middleware(
            CORSMiddleware,
            allow_origins=list(settings.cors_origins),
            allow_credentials=False,
            allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
            allow_headers=["Authorization", "Content-Type"],
            expose_headers=["WWW-Authenticate"],
            max_age=600,
        )

    api_prefix = settings.api_v1_prefix

    # ------------------------------- health -------------------------------
    app.include_router(health.router)

    # ------------------------------- API v1 -------------------------------
    app.include_router(auth.router, prefix=api_prefix)
    app.include_router(users.router, prefix=api_prefix)
    app.include_router(assets.router, prefix=api_prefix)
    app.include_router(categories.router, prefix=api_prefix)
    app.include_router(locations.router, prefix=api_prefix)
    app.include_router(allocations.router, prefix=api_prefix)
    app.include_router(maintenance.router, prefix=api_prefix)
    app.include_router(history.router, prefix=api_prefix)
    app.include_router(dashboard.router, prefix=api_prefix)

    docs_dependencies = [Depends(require_authenticated_user)]

    @app.get("/openapi.json", include_in_schema=False, dependencies=docs_dependencies, tags=["Documentation"])
    def openapi_json() -> dict:
        return get_openapi(title=app.title, version=app.version, routes=app.routes, description=app.description)

    @app.get("/docs", include_in_schema=False, dependencies=docs_dependencies, tags=["Documentation"])
    def swagger_ui() -> object:
        return get_swagger_ui_html(
            openapi_url="/openapi.json",
            title=f"{app.title} - Swagger UI",
            swagger_ui_parameters={"persistAuthorization": True},
        )

    @app.get("/redoc", include_in_schema=False, dependencies=docs_dependencies, tags=["Documentation"])
    def redoc_ui() -> object:
        return get_redoc_html(openapi_url="/openapi.json", title=f"{app.title} - ReDoc")

    # ------------------------------- root ---------------------------------
    @app.get(
        "/",
        tags=["Health"],
        include_in_schema=True,
        dependencies=[Depends(require_authenticated_user)],
    )
    def root() -> dict[str, str]:
        return {
            "name": settings.app_name,
            "title": settings.app_title,
            "version": settings.app_version,
            "status": "ok",
            "docs_url": "/docs",
            "health_url": "/health",
            "api_v1_prefix": api_prefix,
        }

    # ---------------------------- error handling ---------------------------
    @app.exception_handler(RequestValidationError)
    async def request_validation_error_handler(_request: Request, exc: RequestValidationError) -> JSONResponse:
        try:
            errors = exc.errors(include_input=False, include_context=False, include_url=False)
        except TypeError:
            errors = exc.errors()
            for error in errors:
                error.pop("input", None)
                error.pop("ctx", None)
                error.pop("url", None)
        return JSONResponse(
            status_code=422,
            content={"detail": jsonable_encoder(errors), "error": "ValidationError"},
        )

    @app.exception_handler(HTTPException)
    async def http_exception_handler(_request: Request, exc: HTTPException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": jsonable_encoder(exc.detail), "error": type(exc).__name__},
            headers=exc.headers,
        )

    @app.exception_handler(UnauthorizedError)
    async def unauthorized_error_handler(_request: Request, exc: UnauthorizedError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.detail, "error": type(exc).__name__},
            headers={"WWW-Authenticate": "Bearer"},
        )

    @app.exception_handler(ForbiddenError)
    async def forbidden_error_handler(_request: Request, exc: ForbiddenError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.detail, "error": type(exc).__name__},
        )

    @app.exception_handler(DevoraError)
    async def devora_error_handler(_request: Request, exc: DevoraError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.detail, "error": type(exc).__name__},
        )

    @app.exception_handler(ValueError)
    async def value_error_handler(request: Request, exc: ValueError) -> JSONResponse:
        logger.warning("ValueError at %s type=%s", request.url.path, type(exc).__name__)
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"detail": str(exc), "error": "ValueError"},
        )

    @app.exception_handler(SQLAlchemyError)
    async def database_error_handler(request: Request, exc: SQLAlchemyError) -> JSONResponse:
        logger.error("Database error at %s type=%s", request.url.path, type(exc).__name__)
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "detail": "Database error. Check database connectivity, migrations, and configuration.",
                "error": "DatabaseError",
            },
        )

    @app.exception_handler(Exception)
    async def unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.error("Unhandled error at %s type=%s", request.url.path, type(exc).__name__)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "Internal server error.", "error": "InternalServerError"},
        )

    return app


app = create_app()
