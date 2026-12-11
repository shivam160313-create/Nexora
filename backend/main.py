"""NEXORA FastAPI Application Core."""

from contextlib import asynccontextmanager
import re
from typing import AsyncGenerator
import uuid

from fastapi import APIRouter, FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded
import structlog

from .config import get_settings
from .database import close_db, init_db
from .middleware.logging_middleware import LoggingMiddleware
from .middleware.rate_limit import _rate_limit_exceeded_handler, limiter
from .routers import (
    audit_router,
    chat_router,
    costs_router,
    health_router,
    resources_router,
    security_router,
    settings_router,
    terraform_router,
    voice_router,
)

logger = structlog.get_logger("nexora.main")
settings = get_settings()

SECRET_PATTERNS = [
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"(?:sk-[a-zA-Z0-9_\-]{20,})"),
    re.compile(r"(?:Bearer\s+)[a-zA-Z0-9_\-\.]+"),
    re.compile(
        r"(?:aws_secret_access_key|password|secret|api_key)\s*[:=]\s*['\"][^'\"]+['\"]",
        re.IGNORECASE,
    ),
]


def sanitize_message(message: str) -> str:
    """Strip API keys, tokens, and credentials from string output."""
    if not isinstance(message, str):
        return message
    sanitized = message
    for pattern in SECRET_PATTERNS:
        sanitized = pattern.sub("[REDACTED_SECRET]", sanitized)
    return sanitized


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Lifespan context manager for startup and shutdown procedures."""
    logger.info(
        "server_starting",
        app_name=settings.APP_NAME,
        version=settings.APP_VERSION,
        ai_provider=settings.AI_PROVIDER,
        cloud_provider=settings.CLOUD_PROVIDER,
    )
    # Startup: create all database tables
    await init_db()
    yield
    # Shutdown: gracefully close connection pool
    logger.info("server_shutting_down")
    await close_db()


# Initialize FastAPI application
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="NEXORA - AI-Powered Cloud Infrastructure Assistant",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# Attach rate limiter to application state
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)


# Request body size limiter middleware
@app.middleware("http")
async def limit_request_size(request: Request, call_next):
    """Enforce maximum allowable request payload size."""
    content_length = request.headers.get("content-length")
    if content_length:
        try:
            if int(content_length) > settings.MAX_REQUEST_SIZE:
                return JSONResponse(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    content={
                        "detail": f"Request body too large. Maximum allowed size is {settings.MAX_REQUEST_SIZE} bytes."
                    },
                )
        except ValueError:
            pass
    return await call_next(request)


# Register structured logging and correlation ID middleware
app.add_middleware(LoggingMiddleware)

# Secure Cross-Origin Resource Sharing (CORS)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"],
    expose_headers=["X-Correlation-ID"],
)


# Global Exception Handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
    """Handle standard HTTP exceptions without leaking sensitive credentials."""
    correlation_id = getattr(request.state, "correlation_id", str(uuid.uuid4()))
    clean_detail = sanitize_message(str(exc.detail))
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": clean_detail, "correlation_id": correlation_id},
        headers={"X-Correlation-ID": correlation_id},
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    """Handle input validation errors cleanly."""
    correlation_id = getattr(request.state, "correlation_id", str(uuid.uuid4()))
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "detail": "Request validation failed",
            "errors": exc.errors(),
            "correlation_id": correlation_id,
        },
        headers={"X-Correlation-ID": correlation_id},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Catch unhandled errors, log stack details, and return clean response."""
    correlation_id = getattr(request.state, "correlation_id", str(uuid.uuid4()))
    logger.error(
        "unhandled_server_error",
        error=sanitize_message(str(exc)),
        error_type=type(exc).__name__,
        correlation_id=correlation_id,
    )
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "detail": "An unexpected internal server error occurred.",
            "correlation_id": correlation_id,
        },
        headers={"X-Correlation-ID": correlation_id},
    )


# Mount API v1 router group
api_v1_router = APIRouter(prefix="/api/v1")
api_v1_router.include_router(health_router)
api_v1_router.include_router(settings_router)
api_v1_router.include_router(audit_router)
api_v1_router.include_router(chat_router)
api_v1_router.include_router(resources_router)
api_v1_router.include_router(terraform_router)
api_v1_router.include_router(security_router)
api_v1_router.include_router(costs_router)
api_v1_router.include_router(voice_router)

# Mount /api/v1 prefix and root health route
app.include_router(api_v1_router)
app.include_router(health_router)
