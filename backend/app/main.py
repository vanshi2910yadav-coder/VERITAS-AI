
"""FastAPI application entry point for VERITAS AI."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.auth import install_auth
from app.config import get_settings
from app.database.sqlite import init_database
from app.routes.health import router as health_router
from app.routes.intake import router as intake_router
from app.routes.scan import router as scan_router
from app.routes.email_scan import router as email_scan_router
from app.routes.media_scan import router as media_scan_router


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings = get_settings()
    init_database(settings.database_path)
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="VERITAS AI - Verify Before You Trust. Stages 1-5.",
        lifespan=lifespan,
    )

    install_auth(application)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type", "Accept", "Authorization"],
    )

    @application.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        _: Request, exc: RequestValidationError
    ) -> JSONResponse:
        errors = exc.errors()
        first_msg = (
            errors[0].get("msg", "Invalid request input.")
            if errors
            else "Invalid request input."
        )
        clean_msg = first_msg.replace("Value error, ", "")
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={"detail": clean_msg, "code": "validation_error"},
        )

    @application.get("/", tags=["root"])
    def root() -> dict[str, str]:
        return {
            "service": "VERITAS AI API",
            "tagline": "Verify Before You Trust.",
            "health": "/api/health",
        }

    application.include_router(health_router)
    application.include_router(intake_router)
    application.include_router(scan_router)
    application.include_router(email_scan_router)
    application.include_router(media_scan_router)

    return application


app = create_app()

