import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from starlette.exceptions import HTTPException

from app.config import get_settings
from app.database import get_sessionmaker
from app.routers import (admin, auth, committees, events, finance, imports, invitations, members, news,
                         notifications, profiles, public, roles)
from app.utils.errors import AppError

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
# httpx logs full URLs at INFO, which is noise and can include identifiers.
logging.getLogger("httpx").setLevel(logging.WARNING)
log = logging.getLogger("rdwsa")
MAX_BODY = 6 * 1024 * 1024


def error(status: int, code: str, message: str, details=None) -> JSONResponse:
    body = {"error": {"code": code, "message": message}}
    if details:
        body["error"]["details"] = details
    return JSONResponse(body, status_code=status)


@asynccontextmanager
async def lifespan(app: FastAPI):
    get_settings().validate_for_startup()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title="RDWSA API", version="1.0.0", lifespan=lifespan, redoc_url=None)

    @app.middleware("http")
    async def headers(request: Request, call_next):
        length = request.headers.get("content-length", "")
        if length.isdigit() and int(length) > MAX_BODY:
            return error(413, "too_large", "The request is too large")
        try:
            response = await call_next(request)
        except Exception:
            log.exception("unhandled error on %s %s", request.method, request.url.path)
            response = error(500, "server_error", "Something went wrong on our side")
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        if settings.is_production:
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        if not request.url.path.startswith(("/docs", "/openapi")):
            response.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
            response.headers["Cache-Control"] = "no-store"
        return response

    app.add_middleware(CORSMiddleware, allow_origins=settings.cors_list, allow_credentials=False,
                       allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
                       allow_headers=["Authorization", "Content-Type"],
                       expose_headers=["Content-Disposition"])

    @app.exception_handler(AppError)
    async def app_error(_, exc: AppError):
        return error(exc.status, exc.code, exc.message, exc.details)

    @app.exception_handler(RequestValidationError)
    async def invalid(_, exc: RequestValidationError):
        details = [{"field": ".".join(str(p) for p in e["loc"][1:]), "message": e["msg"]} for e in exc.errors()]
        return error(422, "validation_error", "Please check the highlighted fields", details)

    @app.exception_handler(HTTPException)
    async def http_error(_, exc: HTTPException):
        return error(exc.status_code, "http_error", str(exc.detail))

    @app.exception_handler(IntegrityError)
    async def integrity(_, exc: IntegrityError):
        log.warning("integrity error: %s", type(exc.orig).__name__)
        return error(409, "conflict", "That conflicts with an existing record")

    @app.exception_handler(SQLAlchemyError)
    async def database_error(_, exc: SQLAlchemyError):
        log.error("database error: %s", type(exc).__name__)
        return error(503, "database_unavailable", "The database is unavailable. Try again shortly.")

    for module in (auth, members, profiles, invitations, imports, roles, news, events, committees,
                   notifications, finance, admin, public):
        app.include_router(module.router, prefix="/api/v1")

    @app.get("/health", tags=["health"])
    def health():
        try:
            with get_sessionmaker()() as db:
                db.execute(text("SELECT 1"))
        except Exception:
            return error(503, "database_unavailable", "Database unreachable")
        return {"status": "ok"}

    return app


app = create_app()
