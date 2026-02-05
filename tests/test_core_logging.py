"""
Tests for app.core.logging module.
"""

import pytest
import logging
from unittest.mock import MagicMock, patch, AsyncMock

from app.core.logging import (
    request_id_var,
    RequestIDFilter,
    setup_logging,
    LoggingMiddleware,
    get_logger,
)


class TestRequestIdVar:
    """Tests for request_id context variable."""

    def test_default_value(self):
        # Clear any existing value
        request_id_var.set("")
        assert request_id_var.get() == ""

    def test_set_and_get(self):
        request_id_var.set("test-123")
        assert request_id_var.get() == "test-123"

    def test_isolation(self):
        request_id_var.set("original")
        # The context var maintains the value within the same context
        assert request_id_var.get() == "original"


class TestRequestIDFilter:
    """Tests for RequestIDFilter logging filter."""

    def test_adds_request_id_to_record(self):
        filter = RequestIDFilter()
        record = logging.LogRecord(
            name="test",
            level=logging.INFO,
            pathname="test.py",
            lineno=1,
            msg="Test message",
            args=(),
            exc_info=None
        )

        request_id_var.set("abc-123")
        result = filter.filter(record)

        assert result is True
        assert record.request_id == "abc-123"

    def test_default_request_id(self):
        filter = RequestIDFilter()
        record = logging.LogRecord(
            name="test",
            level=logging.INFO,
            pathname="test.py",
            lineno=1,
            msg="Test message",
            args=(),
            exc_info=None
        )

        request_id_var.set("")
        result = filter.filter(record)

        assert result is True
        assert record.request_id == "-"


class TestSetupLogging:
    """Tests for setup_logging function."""

    def test_debug_mode_logging(self):
        with patch("app.core.logging.settings") as mock_settings:
            mock_settings.DEBUG = True

            setup_logging()

            root_logger = logging.getLogger()
            assert root_logger.level == logging.DEBUG

    def test_production_mode_logging(self):
        with patch("app.core.logging.settings") as mock_settings:
            mock_settings.DEBUG = False

            setup_logging()

            root_logger = logging.getLogger()
            assert root_logger.level == logging.INFO

    def test_handlers_configured(self):
        with patch("app.core.logging.settings") as mock_settings:
            mock_settings.DEBUG = False

            setup_logging()

            root_logger = logging.getLogger()
            assert len(root_logger.handlers) > 0

    def test_third_party_loggers_quieted(self):
        with patch("app.core.logging.settings") as mock_settings:
            mock_settings.DEBUG = False

            setup_logging()

            uvicorn_logger = logging.getLogger("uvicorn.access")
            assert uvicorn_logger.level >= logging.WARNING


class TestLoggingMiddleware:
    """Tests for LoggingMiddleware class."""

    @pytest.fixture
    def middleware(self):
        return LoggingMiddleware(app=MagicMock())

    @pytest.fixture
    def mock_request(self):
        request = MagicMock()
        request.method = "GET"
        request.url.path = "/api/test"
        request.client = MagicMock()
        request.client.host = "127.0.0.1"
        request.headers = {}
        request.state = MagicMock()
        return request

    @pytest.mark.asyncio
    async def test_sets_request_id(self, middleware, mock_request):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.headers = {}

        async def call_next(request):
            return mock_response

        response = await middleware.dispatch(mock_request, call_next)

        # Check request_id was set on request.state
        assert mock_request.state.request_id is not None
        assert len(mock_request.state.request_id) == 8

    @pytest.mark.asyncio
    async def test_adds_request_id_to_response_headers(self, middleware, mock_request):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.headers = {}

        async def call_next(request):
            return mock_response

        response = await middleware.dispatch(mock_request, call_next)

        assert "X-Request-ID" in response.headers

    @pytest.mark.asyncio
    async def test_handles_forwarded_for_header(self, middleware, mock_request):
        mock_request.headers = {"x-forwarded-for": "203.0.113.1, 70.41.3.18"}
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.headers = {}

        async def call_next(request):
            return mock_response

        with patch("logging.Logger.info") as mock_log:
            await middleware.dispatch(mock_request, call_next)

            # Check that the first IP was extracted
            call_args = str(mock_log.call_args_list)
            assert "203.0.113.1" in call_args

    @pytest.mark.asyncio
    async def test_logs_request_and_response(self, middleware, mock_request):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.headers = {}

        async def call_next(request):
            return mock_response

        with patch("logging.Logger.info") as mock_info:
            await middleware.dispatch(mock_request, call_next)

            # Should log request and response
            assert mock_info.call_count >= 2

    @pytest.mark.asyncio
    async def test_logs_warning_for_error_status(self, middleware, mock_request):
        mock_response = MagicMock()
        mock_response.status_code = 404
        mock_response.headers = {}

        async def call_next(request):
            return mock_response

        with patch("logging.Logger.warning") as mock_warning:
            await middleware.dispatch(mock_request, call_next)

            # Should log warning for 4xx status
            assert mock_warning.call_count >= 1

    @pytest.mark.asyncio
    async def test_logs_warning_for_slow_request(self, middleware, mock_request):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.headers = {}

        import time
        async def slow_call_next(request):
            # Simulate slow request by manipulating the threshold
            return mock_response

        # Set a very low threshold for testing
        original_threshold = middleware.SLOW_REQUEST_THRESHOLD_MS
        middleware.SLOW_REQUEST_THRESHOLD_MS = 0

        with patch("logging.Logger.warning") as mock_warning:
            await middleware.dispatch(mock_request, slow_call_next)

            # Should log warning for slow request
            call_args = str(mock_warning.call_args_list)
            assert "SLOW" in call_args

        middleware.SLOW_REQUEST_THRESHOLD_MS = original_threshold

    @pytest.mark.asyncio
    async def test_logs_error_on_exception(self, middleware, mock_request):
        async def failing_call_next(request):
            raise ValueError("Test error")

        with patch("logging.Logger.error") as mock_error:
            with pytest.raises(ValueError):
                await middleware.dispatch(mock_request, failing_call_next)

            # Should log error
            assert mock_error.call_count >= 1

    @pytest.mark.asyncio
    async def test_handles_missing_client(self, middleware, mock_request):
        mock_request.client = None
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.headers = {}

        async def call_next(request):
            return mock_response

        # Should not raise an error
        response = await middleware.dispatch(mock_request, call_next)
        assert response is not None


class TestGetLogger:
    """Tests for get_logger function."""

    def test_returns_logger(self):
        logger = get_logger("test.module")
        assert isinstance(logger, logging.Logger)
        assert logger.name == "test.module"

    def test_returns_same_logger(self):
        logger1 = get_logger("test.module")
        logger2 = get_logger("test.module")
        assert logger1 is logger2

    def test_different_names_different_loggers(self):
        logger1 = get_logger("module.one")
        logger2 = get_logger("module.two")
        assert logger1 is not logger2
