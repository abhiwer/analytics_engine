"""
Tests for app.core.exceptions module.
"""

import pytest
from unittest.mock import MagicMock, AsyncMock, patch
from fastapi import HTTPException

from app.core.exceptions import (
    ErrorCode,
    ErrorResponse,
    AppException,
    NotFoundException,
    SymbolNotFoundException,
    InvalidSymbolException,
    DataFetchException,
    DatabaseException,
    ExternalAPIException,
    RateLimitedException,
    ValidationException,
    app_exception_handler,
    http_exception_handler,
    generic_exception_handler,
)


class TestErrorCode:
    """Tests for ErrorCode enum."""

    def test_general_error_codes(self):
        assert ErrorCode.INTERNAL_ERROR.value == "ERR_1000"
        assert ErrorCode.VALIDATION_ERROR.value == "ERR_1001"
        assert ErrorCode.NOT_FOUND.value == "ERR_1002"
        assert ErrorCode.BAD_REQUEST.value == "ERR_1003"

    def test_database_error_codes(self):
        assert ErrorCode.DATABASE_ERROR.value == "ERR_1100"
        assert ErrorCode.DATABASE_CONNECTION_ERROR.value == "ERR_1101"
        assert ErrorCode.DUPLICATE_ENTRY.value == "ERR_1103"

    def test_symbol_error_codes(self):
        assert ErrorCode.SYMBOL_NOT_FOUND.value == "ERR_1200"
        assert ErrorCode.INVALID_SYMBOL.value == "ERR_1201"

    def test_external_api_error_codes(self):
        assert ErrorCode.EXTERNAL_API_ERROR.value == "ERR_1400"
        assert ErrorCode.YAHOO_FINANCE_ERROR.value == "ERR_1401"


class TestErrorResponse:
    """Tests for ErrorResponse model."""

    def test_default_values(self):
        response = ErrorResponse(code="ERR_1000", message="Error")
        assert response.error is True
        assert response.code == "ERR_1000"
        assert response.message == "Error"
        assert response.detail is None
        assert response.request_id is None

    def test_full_response(self):
        response = ErrorResponse(
            code="ERR_1200",
            message="Symbol not found",
            detail="INVALID does not exist",
            request_id="abc123"
        )
        assert response.code == "ERR_1200"
        assert response.message == "Symbol not found"
        assert response.detail == "INVALID does not exist"
        assert response.request_id == "abc123"

    def test_model_dump(self):
        response = ErrorResponse(code="ERR_1000", message="Error")
        data = response.model_dump()
        assert "error" in data
        assert "code" in data
        assert "message" in data


class TestAppException:
    """Tests for AppException base class."""

    def test_default_values(self):
        exc = AppException("Something went wrong")
        assert exc.message == "Something went wrong"
        assert exc.code == ErrorCode.INTERNAL_ERROR
        assert exc.status_code == 500
        assert exc.detail is None
        assert exc.headers is None

    def test_custom_values(self):
        exc = AppException(
            message="Custom error",
            code=ErrorCode.BAD_REQUEST,
            status_code=400,
            detail="Additional details",
            headers={"X-Custom": "header"}
        )
        assert exc.message == "Custom error"
        assert exc.code == ErrorCode.BAD_REQUEST
        assert exc.status_code == 400
        assert exc.detail == "Additional details"
        assert exc.headers == {"X-Custom": "header"}

    def test_exception_inheritance(self):
        exc = AppException("Test")
        assert isinstance(exc, Exception)
        assert str(exc) == "Test"


class TestNotFoundException:
    """Tests for NotFoundException."""

    def test_default_values(self):
        exc = NotFoundException()
        assert exc.message == "Resource not found"
        assert exc.code == ErrorCode.NOT_FOUND
        assert exc.status_code == 404

    def test_custom_message(self):
        exc = NotFoundException(message="User not found", detail="ID 123 does not exist")
        assert exc.message == "User not found"
        assert exc.detail == "ID 123 does not exist"


class TestSymbolNotFoundException:
    """Tests for SymbolNotFoundException."""

    def test_exception_creation(self):
        exc = SymbolNotFoundException("INVALID")
        assert exc.message == "Symbol 'INVALID' not found"
        assert exc.code == ErrorCode.SYMBOL_NOT_FOUND
        assert exc.status_code == 404
        assert "INVALID" in exc.detail

    def test_different_symbols(self):
        exc1 = SymbolNotFoundException("AAPL")
        exc2 = SymbolNotFoundException("BTC-USD")
        assert "AAPL" in exc1.message
        assert "BTC-USD" in exc2.message


class TestInvalidSymbolException:
    """Tests for InvalidSymbolException."""

    def test_default_reason(self):
        exc = InvalidSymbolException("123ABC")
        assert exc.message == "Invalid symbol: 123ABC"
        assert exc.code == ErrorCode.INVALID_SYMBOL
        assert exc.status_code == 400
        assert exc.detail == "Invalid format"

    def test_custom_reason(self):
        exc = InvalidSymbolException("ABC", reason="Symbol too short")
        assert exc.detail == "Symbol too short"


class TestDataFetchException:
    """Tests for DataFetchException."""

    def test_default_message(self):
        exc = DataFetchException()
        assert exc.message == "Failed to fetch data"
        assert exc.code == ErrorCode.DATA_FETCH_ERROR
        assert exc.status_code == 502

    def test_custom_message(self):
        exc = DataFetchException(message="Timeout", detail="Connection timed out after 30s")
        assert exc.message == "Timeout"
        assert exc.detail == "Connection timed out after 30s"


class TestDatabaseException:
    """Tests for DatabaseException."""

    def test_default_values(self):
        exc = DatabaseException()
        assert exc.message == "Database error occurred"
        assert exc.code == ErrorCode.DATABASE_ERROR
        assert exc.status_code == 500

    def test_custom_code(self):
        exc = DatabaseException(
            message="Connection lost",
            code=ErrorCode.DATABASE_CONNECTION_ERROR
        )
        assert exc.code == ErrorCode.DATABASE_CONNECTION_ERROR


class TestExternalAPIException:
    """Tests for ExternalAPIException."""

    def test_default_values(self):
        exc = ExternalAPIException()
        assert exc.message == "External API error"
        assert exc.code == ErrorCode.EXTERNAL_API_ERROR
        assert exc.status_code == 502


class TestRateLimitedException:
    """Tests for RateLimitedException."""

    def test_default_retry_after(self):
        exc = RateLimitedException()
        assert exc.code == ErrorCode.RATE_LIMITED
        assert exc.status_code == 429
        assert "60 seconds" in exc.detail
        assert exc.headers == {"Retry-After": "60"}

    def test_custom_retry_after(self):
        exc = RateLimitedException(retry_after=120)
        assert "120 seconds" in exc.detail
        assert exc.headers == {"Retry-After": "120"}


class TestValidationException:
    """Tests for ValidationException."""

    def test_validation_error(self):
        exc = ValidationException("Invalid input", detail="Field 'email' is required")
        assert exc.code == ErrorCode.VALIDATION_ERROR
        assert exc.status_code == 422
        assert exc.message == "Invalid input"
        assert exc.detail == "Field 'email' is required"


class TestExceptionHandlers:
    """Tests for exception handlers."""

    @pytest.fixture
    def mock_request(self):
        request = MagicMock()
        request.state.request_id = "test-123"
        return request

    @pytest.mark.asyncio
    async def test_app_exception_handler(self, mock_request):
        exc = SymbolNotFoundException("AAPL")
        response = await app_exception_handler(mock_request, exc)

        assert response.status_code == 404
        content = response.body.decode()
        assert "ERR_1200" in content
        assert "test-123" in content

    @pytest.mark.asyncio
    async def test_app_exception_handler_with_headers(self, mock_request):
        exc = RateLimitedException(retry_after=30)
        response = await app_exception_handler(mock_request, exc)

        assert response.status_code == 429
        assert response.headers.get("Retry-After") == "30"

    @pytest.mark.asyncio
    async def test_http_exception_handler(self, mock_request):
        exc = HTTPException(status_code=404, detail="Not found")
        response = await http_exception_handler(mock_request, exc)

        assert response.status_code == 404
        content = response.body.decode()
        assert "ERR_1002" in content  # NOT_FOUND code

    @pytest.mark.asyncio
    async def test_http_exception_handler_unmapped_status(self, mock_request):
        exc = HTTPException(status_code=418, detail="I'm a teapot")
        response = await http_exception_handler(mock_request, exc)

        assert response.status_code == 418
        content = response.body.decode()
        assert "ERR_1000" in content  # Falls back to INTERNAL_ERROR

    @pytest.mark.asyncio
    async def test_generic_exception_handler(self, mock_request):
        mock_request.app = MagicMock()
        mock_request.app.debug = False

        exc = Exception("Unexpected error")
        response = await generic_exception_handler(mock_request, exc)

        assert response.status_code == 500
        content = response.body.decode()
        assert "ERR_1000" in content
        assert "unexpected error" in content.lower()

    @pytest.mark.asyncio
    async def test_generic_exception_handler_debug_mode(self, mock_request):
        mock_request.app = MagicMock()
        mock_request.app.debug = True

        exc = Exception("Debug details here")
        response = await generic_exception_handler(mock_request, exc)

        content = response.body.decode()
        assert "Debug details here" in content

    @pytest.mark.asyncio
    async def test_handler_without_request_id(self):
        request = MagicMock()
        request.state = MagicMock(spec=[])  # No request_id attribute

        exc = NotFoundException()
        response = await app_exception_handler(request, exc)

        assert response.status_code == 404
