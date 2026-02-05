"""
Centralized logging configuration for the application.
"""

import logging
import sys
import time
import uuid
from typing import Callable
from contextvars import ContextVar

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from app.config import settings

# Context variable for request ID
request_id_var: ContextVar[str] = ContextVar("request_id", default="")


class RequestIDFilter(logging.Filter):
    """Add request ID to log records."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = request_id_var.get() or "-"
        return True


def setup_logging() -> None:
    """
    Configure application-wide logging.

    Sets up:
    - Consistent log format with request IDs
    - Appropriate log levels based on DEBUG setting
    - JSON-friendly format for production
    """
    log_level = logging.DEBUG if settings.DEBUG else logging.INFO

    # Create formatter
    if settings.DEBUG:
        # Human-readable format for development
        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)-8s | %(request_id)s | %(name)s:%(lineno)d | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )
    else:
        # JSON-like format for production (easier to parse)
        formatter = logging.Formatter(
            '{"time": "%(asctime)s", "level": "%(levelname)s", "request_id": "%(request_id)s", '
            '"logger": "%(name)s", "line": %(lineno)d, "message": "%(message)s"}',
            datefmt="%Y-%m-%dT%H:%M:%S"
        )

    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)

    # Remove existing handlers
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)

    # Add console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(log_level)
    console_handler.setFormatter(formatter)
    console_handler.addFilter(RequestIDFilter())
    root_logger.addHandler(console_handler)

    # Reduce noise from third-party libraries
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)


class LoggingMiddleware(BaseHTTPMiddleware):
    """
    Middleware for request/response logging.

    Features:
    - Generates unique request ID for each request
    - Logs request details (method, path, client IP)
    - Logs response details (status code, duration)
    - Tracks slow requests
    """

    SLOW_REQUEST_THRESHOLD_MS = 1000  # Log warning for requests over 1 second

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Generate request ID
        request_id = str(uuid.uuid4())[:8]
        request_id_var.set(request_id)

        # Add request ID to request state for access in route handlers
        request.state.request_id = request_id

        # Get client IP
        client_ip = request.client.host if request.client else "unknown"
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            client_ip = forwarded_for.split(",")[0].strip()

        # Log request
        logger = logging.getLogger("api.request")
        logger.info(
            f"Request: {request.method} {request.url.path} | Client: {client_ip}"
        )

        # Track timing
        start_time = time.perf_counter()

        try:
            response = await call_next(request)

            # Calculate duration
            duration_ms = (time.perf_counter() - start_time) * 1000

            # Add request ID to response headers
            response.headers["X-Request-ID"] = request_id

            # Log response
            log_msg = (
                f"Response: {request.method} {request.url.path} | "
                f"Status: {response.status_code} | Duration: {duration_ms:.2f}ms"
            )

            if duration_ms > self.SLOW_REQUEST_THRESHOLD_MS:
                logger.warning(f"SLOW {log_msg}")
            elif response.status_code >= 400:
                logger.warning(log_msg)
            else:
                logger.info(log_msg)

            return response

        except Exception as e:
            duration_ms = (time.perf_counter() - start_time) * 1000
            logger.error(
                f"Error: {request.method} {request.url.path} | "
                f"Duration: {duration_ms:.2f}ms | Error: {str(e)}"
            )
            raise


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger with the given name.

    Usage:
        from app.core.logging import get_logger

        logger = get_logger(__name__)
        logger.info("Processing request")
    """
    return logging.getLogger(name)
