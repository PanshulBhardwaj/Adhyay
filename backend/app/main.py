from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import get_settings
from app.core.db import session_factory
from app.core.logging import RequestContextMiddleware, SecurityHeadersMiddleware, configure_logging
from app.modules.admin.router import router as admin_router
from app.modules.dashboard.router import router as dashboard_router
from app.modules.diagnostic.router import router as diagnostic_router
from app.modules.diagnostic.service import seed_question_bank
from app.modules.documents.router import router as documents_router
from app.modules.onboarding.router import router as onboarding_router
from app.modules.practice.router import router as practice_router
from app.modules.privacy.router import router as privacy_router
from app.modules.profiles.router import router as profiles_router

log = logging.getLogger("adhyay")


@asynccontextmanager
async def lifespan(app: FastAPI):
    s = get_settings()
    if s.environment != "test":
        configure_logging()
        with session_factory()() as db:
            seed_question_bank(db)
    yield


def create_app() -> FastAPI:
    s = get_settings()
    app = FastAPI(title="Adhyay API", version="0.1.0", lifespan=lifespan,
                  docs_url=None if s.is_production else "/docs", redoc_url=None, openapi_url=None if s.is_production else "/openapi.json")
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(RequestContextMiddleware)
    app.add_middleware(CORSMiddleware, allow_origins=[s.frontend_origin], allow_credentials=False,
                       allow_methods=["GET", "POST", "PUT", "DELETE"], allow_headers=["authorization", "content-type", "x-request-id"])

    @app.exception_handler(RequestValidationError)
    async def _validation(_: Request, exc: RequestValidationError):
        fields = [".".join(str(p) for p in e["loc"][1:]) or "body" for e in exc.errors()]
        return JSONResponse(status_code=422, content={"detail": {"code": "invalid_input", "message": "Some fields are invalid.", "fields": fields}})

    @app.exception_handler(Exception)
    async def _unhandled(request: Request, exc: Exception):
        if isinstance(exc, HTTPException):
            raise exc
        log.exception("unhandled", extra={"path": request.url.path})
        return JSONResponse(status_code=500, content={"detail": {"code": "internal_error", "message": "Something went wrong. Please try again."}})

    @app.get("/health")
    def health():
        return {"ok": True}

    for r in (onboarding_router, privacy_router, diagnostic_router, profiles_router, documents_router,
              practice_router, dashboard_router, admin_router):
        app.include_router(r, prefix=s.api_prefix)
    return app


app = create_app()
