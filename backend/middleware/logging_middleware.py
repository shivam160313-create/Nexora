"""Structured logging and correlation ID middleware using structlog."""

import time
from typing import Callable
import uuid

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response
import structlog

# Initialize structlog configuration
structlog.configure(
    processors=[
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer(),
    ],
    logger_factory=structlog.PrintLoggerFactory(),
)

logger = structlog.get_logger("nexora.http")

SENSITIVE_PARAM_KEYWORDS = ("key", "token", "secret", "password", "auth", "credential")


def sanitize_query_params(request: Request) -> str:
    """Mask values of sensitive query parameters."""
    safe_params = []
    for key, value in request.query_params.multi_items():
        key_lower = key.lower()
        if any(keyword in key_lower for keyword in SENSITIVE_PARAM_KEYWORDS):
            safe_params.append(f"{key}=[REDACTED]")
        else:
            safe_params.append(f"{key}={value}")
    return "&".join(safe_params)


class LoggingMiddleware(BaseHTTPMiddleware):
    """Middleware that injects correlation IDs and logs structured HTTP metrics."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Resolve or generate correlation ID
        correlation_id = request.headers.get("X-Correlation-ID")
        if not correlation_id:
            correlation_id = str(uuid.uuid4())

        # Bind correlation ID to request state for downstream handlers
        request.state.correlation_id = correlation_id

        # Measure request timing
        start_time = time.perf_counter()

        # Sanitize query parameters for safe logging
        sanitized_query = sanitize_query_params(request)
        path_with_query = (
            f"{request.url.path}?{sanitized_query}"
            if sanitized_query
            else request.url.path
        )

        try:
            response = await call_next(request)
            duration_ms = round((time.perf_counter() - start_time) * 1000, 2)

            # Inject correlation ID into response header
            response.headers["X-Correlation-ID"] = correlation_id

            # Log completed request
            logger.info(
                "http_request_finished",
                method=request.method,
                path=path_with_query,
                status_code=response.status_code,
                duration_ms=duration_ms,
                correlation_id=correlation_id,
                client_ip=request.client.host if request.client else "unknown",
            )
            return response
        except Exception as exc:
            duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
            logger.error(
                "http_request_failed",
                method=request.method,
                path=path_with_query,
                duration_ms=duration_ms,
                correlation_id=correlation_id,
                error_type=type(exc).__name__,
            )
            raise
