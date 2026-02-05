"""
Centralized exception handling and error codes for the application.

This module provides:
- Custom exception classes with error codes
- FastAPI exception handlers
- Consistent error response format
"""

from enum import Enum
from typing import Any, Dict, Optional
from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel


class ErrorCode(str, Enum):
    """Standardized error codes for the API."""

    # General errors (1000-1099)
    INTERNAL_ERROR = "ERR_1000"
    VALIDATION_ERROR = "ERR_1001"
    NOT_FOUND = "ERR_1002"
    BAD_REQUEST = "ERR_1003"
    UNAUTHORIZED = "ERR_1004"
    FORBIDDEN = "ERR_1005"
    RATE_LIMITED = "ERR_1006"
    SERVICE_UNAVAILABLE = "ERR_1007"

    # Database errors (1100-1199)
    DATABASE_ERROR = "ERR_1100"
    DATABASE_CONNECTION_ERROR = "ERR_1101"
    DATABASE_QUERY_ERROR = "ERR_1102"
    DUPLICATE_ENTRY = "ERR_1103"

    # Symbol errors (1200-1299)
    SYMBOL_NOT_FOUND = "ERR_1200"
    INVALID_SYMBOL = "ERR_1201"
    SYMBOL_DATA_UNAVAILABLE = "ERR_1202"

    # Data errors (1300-1399)
    DATA_NOT_FOUND = "ERR_1300"
    DATA_FETCH_ERROR = "ERR_1301"
    DATA_VALIDATION_ERROR = "ERR_1302"
    DATA_STALE = "ERR_1303"

    # External API errors (1400-1499)
    EXTERNAL_API_ERROR = "ERR_1400"
    YAHOO_FINANCE_ERROR = "ERR_1401"
    EXTERNAL_API_TIMEOUT = "ERR_1402"
    EXTERNAL_API_RATE_LIMITED = "ERR_1403"

    # News/Analytics errors (1500-1599)
    NEWS_FETCH_ERROR = "ERR_1500"
    NEWS_NOT_FOUND = "ERR_1501"
    SENTIMENT_ANALYSIS_ERROR = "ERR_1502"

    # WebSocket errors (1600-1699)
    WEBSOCKET_ERROR = "ERR_1600"
    WEBSOCKET_CONNECTION_ERROR = "ERR_1601"
    WEBSOCKET_SUBSCRIPTION_ERROR = "ERR_1602"


class ErrorResponse(BaseModel):
    """Standard error response model."""

    error: bool = True
    code: str
    message: str
    detail: Optional[str] = None
    request_id: Optional[str] = None

    class Config:
        json_schema_extra = {
            "example": {
                "error": True,
                "code": "ERR_1200",
                "message": "Symbol not found",
                "detail": "The symbol 'INVALID' does not exist in our database",
                "request_id": "abc123"
            }
        }


class AppException(Exception):
    """Base exception class for application errors."""

    def __init__(
        self,
        message: str,
        code: ErrorCode = ErrorCode.INTERNAL_ERROR,
        status_code: int = 500,
        detail: Optional[str] = None,
        headers: Optional[Dict[str, str]] = None
    ):
        self.message = message
        self.code = code
        self.status_code = status_code
        self.detail = detail
        self.headers = headers
        super().__init__(self.message)


class NotFoundException(AppException):
    """Resource not found exception."""

    def __init__(
        self,
        message: str = "Resource not found",
        code: ErrorCode = ErrorCode.NOT_FOUND,
        detail: Optional[str] = None
    ):
        super().__init__(message, code, 404, detail)


class SymbolNotFoundException(AppException):
    """Symbol not found exception."""

    def __init__(self, symbol: str):
        super().__init__(
            message=f"Symbol '{symbol}' not found",
            code=ErrorCode.SYMBOL_NOT_FOUND,
            status_code=404,
            detail=f"The symbol '{symbol}' does not exist in our database or is not supported"
        )


class InvalidSymbolException(AppException):
    """Invalid symbol format exception."""

    def __init__(self, symbol: str, reason: str = "Invalid format"):
        super().__init__(
            message=f"Invalid symbol: {symbol}",
            code=ErrorCode.INVALID_SYMBOL,
            status_code=400,
            detail=reason
        )


class DataFetchException(AppException):
    """Data fetch error exception."""

    def __init__(self, message: str = "Failed to fetch data", detail: Optional[str] = None):
        super().__init__(
            message=message,
            code=ErrorCode.DATA_FETCH_ERROR,
            status_code=502,
            detail=detail
        )


class DatabaseException(AppException):
    """Database operation exception."""

    def __init__(
        self,
        message: str = "Database error occurred",
        code: ErrorCode = ErrorCode.DATABASE_ERROR,
        detail: Optional[str] = None
    ):
        super().__init__(message, code, 500, detail)


class ExternalAPIException(AppException):
    """External API error exception."""

    def __init__(
        self,
        message: str = "External API error",
        code: ErrorCode = ErrorCode.EXTERNAL_API_ERROR,
        detail: Optional[str] = None
    ):
        super().__init__(message, code, 502, detail)


class RateLimitedException(AppException):
    """Rate limit exceeded exception."""

    def __init__(self, retry_after: int = 60):
        super().__init__(
            message="Rate limit exceeded",
            code=ErrorCode.RATE_LIMITED,
            status_code=429,
            detail=f"Too many requests. Please retry after {retry_after} seconds",
            headers={"Retry-After": str(retry_after)}
        )


class ValidationException(AppException):
    """Validation error exception."""

    def __init__(self, message: str, detail: Optional[str] = None):
        super().__init__(
            message=message,
            code=ErrorCode.VALIDATION_ERROR,
            status_code=422,
            detail=detail
        )


async def app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
    """Handle AppException and return standardized error response."""
    request_id = getattr(request.state, "request_id", None)

    return JSONResponse(
        status_code=exc.status_code,
        content=ErrorResponse(
            code=exc.code.value,
            message=exc.message,
            detail=exc.detail,
            request_id=request_id
        ).model_dump(),
        headers=exc.headers
    )


async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
    """Handle HTTPException and return standardized error response."""
    request_id = getattr(request.state, "request_id", None)

    # Map HTTP status codes to error codes
    code_map = {
        400: ErrorCode.BAD_REQUEST,
        401: ErrorCode.UNAUTHORIZED,
        403: ErrorCode.FORBIDDEN,
        404: ErrorCode.NOT_FOUND,
        422: ErrorCode.VALIDATION_ERROR,
        429: ErrorCode.RATE_LIMITED,
        500: ErrorCode.INTERNAL_ERROR,
        502: ErrorCode.EXTERNAL_API_ERROR,
        503: ErrorCode.SERVICE_UNAVAILABLE,
    }

    error_code = code_map.get(exc.status_code, ErrorCode.INTERNAL_ERROR)

    return JSONResponse(
        status_code=exc.status_code,
        content=ErrorResponse(
            code=error_code.value,
            message=str(exc.detail),
            request_id=request_id
        ).model_dump(),
        headers=exc.headers if hasattr(exc, "headers") else None
    )


async def generic_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Handle unexpected exceptions and return standardized error response."""
    import logging
    logger = logging.getLogger(__name__)
    logger.exception(f"Unhandled exception: {exc}")

    request_id = getattr(request.state, "request_id", None)

    return JSONResponse(
        status_code=500,
        content=ErrorResponse(
            code=ErrorCode.INTERNAL_ERROR.value,
            message="An unexpected error occurred",
            detail=str(exc) if request.app.debug else None,
            request_id=request_id
        ).model_dump()
    )


def register_exception_handlers(app):
    """Register all exception handlers with the FastAPI app."""
    from fastapi.exceptions import RequestValidationError

    app.add_exception_handler(AppException, app_exception_handler)
    app.add_exception_handler(HTTPException, http_exception_handler)
    app.add_exception_handler(Exception, generic_exception_handler)

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        request_id = getattr(request.state, "request_id", None)
        return JSONResponse(
            status_code=422,
            content=ErrorResponse(
                code=ErrorCode.VALIDATION_ERROR.value,
                message="Validation error",
                detail=str(exc.errors()),
                request_id=request_id
            ).model_dump()
        )
