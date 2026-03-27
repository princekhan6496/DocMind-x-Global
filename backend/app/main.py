"""
DocMind-X FastAPI Application Entry Point (Clean Version)
"""

from __future__ import annotations

import structlog
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import documents
from app.core.config import get_settings

settings = get_settings()
log = structlog.get_logger()


def create_app() -> FastAPI:
    app = FastAPI(
        title="DocMind-X API",
        description="LLM-based Document Intelligence System",
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )

    # -------------------------
    # Middleware
    # -------------------------
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.add_middleware(GZipMiddleware, minimum_size=1000)

    # -------------------------
    # Global Error Handler
    # -------------------------
    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception):
        log.error("unhandled_exception", path=request.url.path, error=str(exc))
        return JSONResponse(
            status_code=500,
            content={
                "detail": "Internal server error",
                "type": type(exc).__name__,
            },
        )

    # -------------------------
    # Routes
    # -------------------------
    prefix = "/api/v1"

    # ✅ ONLY KEEP DOCUMENTS
    app.include_router(documents.router, prefix=prefix)

    # -------------------------
    # Health Check
    # -------------------------
    @app.get("/health")
    async def health():
        return {
            "status": "ok",
            "version": "1.0.0",
            "env": settings.APP_ENV,
        }

    # -------------------------
    # Startup Event
    # -------------------------
    @app.on_event("startup")
    async def startup():
        log.info("docmindx_starting", env=settings.APP_ENV)

    return app


app = create_app()