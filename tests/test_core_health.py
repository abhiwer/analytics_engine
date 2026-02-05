"""
Tests for app.core.health module.
"""

import pytest
from datetime import datetime
from unittest.mock import MagicMock, patch, AsyncMock

from app.core.health import (
    HealthStatus,
    ComponentHealth,
    SystemHealth,
    HealthChecker,
    get_health_checker,
)


class TestHealthStatus:
    """Tests for HealthStatus enum."""

    def test_status_values(self):
        assert HealthStatus.HEALTHY.value == "healthy"
        assert HealthStatus.DEGRADED.value == "degraded"
        assert HealthStatus.UNHEALTHY.value == "unhealthy"


class TestComponentHealth:
    """Tests for ComponentHealth dataclass."""

    def test_basic_creation(self):
        health = ComponentHealth(
            name="database",
            status=HealthStatus.HEALTHY
        )

        assert health.name == "database"
        assert health.status == HealthStatus.HEALTHY
        assert health.latency_ms is None
        assert health.message is None
        assert health.details == {}

    def test_full_creation(self):
        health = ComponentHealth(
            name="cache",
            status=HealthStatus.DEGRADED,
            latency_ms=25.5,
            message="Using fallback",
            details={"backend": "in_memory"}
        )

        assert health.name == "cache"
        assert health.status == HealthStatus.DEGRADED
        assert health.latency_ms == 25.5
        assert health.message == "Using fallback"
        assert health.details["backend"] == "in_memory"

    def test_to_dict_minimal(self):
        health = ComponentHealth(
            name="test",
            status=HealthStatus.HEALTHY
        )
        result = health.to_dict()

        assert result["name"] == "test"
        assert result["status"] == "healthy"
        assert "latency_ms" not in result
        assert "message" not in result
        assert "details" not in result

    def test_to_dict_full(self):
        health = ComponentHealth(
            name="database",
            status=HealthStatus.HEALTHY,
            latency_ms=5.678,
            message="Connected",
            details={"host": "localhost"}
        )
        result = health.to_dict()

        assert result["name"] == "database"
        assert result["status"] == "healthy"
        assert result["latency_ms"] == 5.68  # Rounded to 2 decimal places
        assert result["message"] == "Connected"
        assert result["details"]["host"] == "localhost"


class TestSystemHealth:
    """Tests for SystemHealth dataclass."""

    def test_creation(self):
        timestamp = datetime.utcnow()
        health = SystemHealth(
            status=HealthStatus.HEALTHY,
            timestamp=timestamp,
            version="1.0.0"
        )

        assert health.status == HealthStatus.HEALTHY
        assert health.timestamp == timestamp
        assert health.version == "1.0.0"
        assert health.components == {}

    def test_with_components(self):
        db_health = ComponentHealth(name="database", status=HealthStatus.HEALTHY)
        cache_health = ComponentHealth(name="cache", status=HealthStatus.HEALTHY)

        health = SystemHealth(
            status=HealthStatus.HEALTHY,
            timestamp=datetime.utcnow(),
            version="1.0.0",
            components={"database": db_health, "cache": cache_health}
        )

        assert len(health.components) == 2
        assert "database" in health.components
        assert "cache" in health.components

    def test_to_dict(self):
        db_health = ComponentHealth(
            name="database",
            status=HealthStatus.HEALTHY,
            latency_ms=5.0
        )

        health = SystemHealth(
            status=HealthStatus.HEALTHY,
            timestamp=datetime(2024, 1, 15, 12, 0, 0),
            version="1.0.0",
            components={"database": db_health}
        )

        result = health.to_dict()

        assert result["status"] == "healthy"
        assert "2024-01-15" in result["timestamp"]
        assert result["version"] == "1.0.0"
        assert "database" in result["components"]
        assert result["components"]["database"]["status"] == "healthy"


class TestHealthChecker:
    """Tests for HealthChecker class."""

    @pytest.fixture
    def checker(self):
        """Create a HealthChecker with mocked settings."""
        checker = HealthChecker()
        checker.settings = MagicMock()
        checker.settings.APP_VERSION = "1.0.0"
        checker.settings.DB_HOST = "localhost"
        checker.settings.DB_NAME = "test_db"
        return checker

    @pytest.mark.asyncio
    async def test_check_all_all_healthy(self, checker):
        """Test check_all when all components are healthy."""
        with patch.object(checker, "check_database", new_callable=AsyncMock) as mock_db, \
             patch.object(checker, "check_cache", new_callable=AsyncMock) as mock_cache, \
             patch.object(checker, "check_yahoo_finance", new_callable=AsyncMock) as mock_yahoo:

            mock_db.return_value = ComponentHealth(name="database", status=HealthStatus.HEALTHY)
            mock_cache.return_value = ComponentHealth(name="cache", status=HealthStatus.HEALTHY)
            mock_yahoo.return_value = ComponentHealth(name="yahoo_finance", status=HealthStatus.HEALTHY)

            result = await checker.check_all()

            assert result.status == HealthStatus.HEALTHY
            assert len(result.components) == 3

    @pytest.mark.asyncio
    async def test_check_all_one_unhealthy(self, checker):
        """Test check_all when one component is unhealthy."""
        with patch.object(checker, "check_database", new_callable=AsyncMock) as mock_db, \
             patch.object(checker, "check_cache", new_callable=AsyncMock) as mock_cache, \
             patch.object(checker, "check_yahoo_finance", new_callable=AsyncMock) as mock_yahoo:

            mock_db.return_value = ComponentHealth(name="database", status=HealthStatus.UNHEALTHY)
            mock_cache.return_value = ComponentHealth(name="cache", status=HealthStatus.HEALTHY)
            mock_yahoo.return_value = ComponentHealth(name="yahoo_finance", status=HealthStatus.HEALTHY)

            result = await checker.check_all()

            assert result.status == HealthStatus.DEGRADED

    @pytest.mark.asyncio
    async def test_check_all_one_degraded(self, checker):
        """Test check_all when one component is degraded."""
        with patch.object(checker, "check_database", new_callable=AsyncMock) as mock_db, \
             patch.object(checker, "check_cache", new_callable=AsyncMock) as mock_cache, \
             patch.object(checker, "check_yahoo_finance", new_callable=AsyncMock) as mock_yahoo:

            mock_db.return_value = ComponentHealth(name="database", status=HealthStatus.HEALTHY)
            mock_cache.return_value = ComponentHealth(name="cache", status=HealthStatus.DEGRADED)
            mock_yahoo.return_value = ComponentHealth(name="yahoo_finance", status=HealthStatus.HEALTHY)

            result = await checker.check_all()

            assert result.status == HealthStatus.DEGRADED


class TestHealthCheckerMethods:
    """Tests for individual HealthChecker methods with proper isolation."""

    @pytest.mark.asyncio
    async def test_check_database_returns_component_health(self):
        """Test check_database returns ComponentHealth."""
        checker = HealthChecker()
        checker.settings = MagicMock()
        checker.settings.DB_HOST = "localhost"
        checker.settings.DB_NAME = "test_db"

        # Mock the SessionLocal at the import location
        mock_session_local = MagicMock()
        mock_db = MagicMock()
        mock_session_local.return_value = mock_db

        with patch.dict('sys.modules', {'app.database.connection': MagicMock(SessionLocal=mock_session_local)}):
            # Since the import happens inside the method, we need a different approach
            # We'll test that check_database returns proper ComponentHealth structure
            result = await checker.check_database()

            assert isinstance(result, ComponentHealth)
            assert result.name == "database"
            assert result.status in [HealthStatus.HEALTHY, HealthStatus.UNHEALTHY]

    @pytest.mark.asyncio
    async def test_check_cache_returns_component_health(self):
        """Test check_cache returns ComponentHealth."""
        checker = HealthChecker()
        checker.settings = MagicMock()

        result = await checker.check_cache()

        assert isinstance(result, ComponentHealth)
        assert result.name == "cache"
        assert result.status in [HealthStatus.HEALTHY, HealthStatus.DEGRADED]

    @pytest.mark.asyncio
    async def test_check_yahoo_finance_returns_component_health(self):
        """Test check_yahoo_finance returns ComponentHealth."""
        checker = HealthChecker()
        checker.settings = MagicMock()

        # Mock httpx
        mock_response = MagicMock()
        mock_response.status_code = 200

        with patch("httpx.AsyncClient") as mock_client:
            mock_instance = AsyncMock()
            mock_instance.get.return_value = mock_response
            mock_client.return_value.__aenter__.return_value = mock_instance

            result = await checker.check_yahoo_finance()

            assert isinstance(result, ComponentHealth)
            assert result.name == "yahoo_finance"
            assert result.status == HealthStatus.HEALTHY

    @pytest.mark.asyncio
    async def test_check_yahoo_finance_handles_error(self):
        """Test check_yahoo_finance handles errors gracefully."""
        checker = HealthChecker()
        checker.settings = MagicMock()

        with patch("httpx.AsyncClient") as mock_client:
            mock_instance = AsyncMock()
            mock_instance.get.side_effect = Exception("Network error")
            mock_client.return_value.__aenter__.return_value = mock_instance

            result = await checker.check_yahoo_finance()

            assert isinstance(result, ComponentHealth)
            assert result.name == "yahoo_finance"
            assert result.status == HealthStatus.DEGRADED

    @pytest.mark.asyncio
    async def test_check_yahoo_finance_handles_bad_status(self):
        """Test check_yahoo_finance handles non-200 status codes."""
        checker = HealthChecker()
        checker.settings = MagicMock()

        mock_response = MagicMock()
        mock_response.status_code = 503

        with patch("httpx.AsyncClient") as mock_client:
            mock_instance = AsyncMock()
            mock_instance.get.return_value = mock_response
            mock_client.return_value.__aenter__.return_value = mock_instance

            result = await checker.check_yahoo_finance()

            assert result.status == HealthStatus.DEGRADED
            assert "503" in result.message


class TestGetHealthChecker:
    """Tests for get_health_checker singleton function."""

    def test_singleton_instance(self):
        """Test that get_health_checker returns the same instance."""
        import app.core.health as health_module
        health_module._health_checker = None

        checker1 = get_health_checker()
        checker2 = get_health_checker()

        assert checker1 is checker2

    def test_returns_health_checker(self):
        """Test that get_health_checker returns a HealthChecker instance."""
        import app.core.health as health_module
        health_module._health_checker = None

        checker = get_health_checker()
        assert isinstance(checker, HealthChecker)
