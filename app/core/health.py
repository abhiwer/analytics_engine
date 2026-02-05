"""
Health check and monitoring module.

Provides comprehensive health checks for:
- Database connectivity
- Redis cache connectivity
- External API availability
- System resources
"""

import logging
import time
from datetime import datetime
from typing import Dict, Any, Optional
from enum import Enum
from dataclasses import dataclass, field

from sqlalchemy import text

logger = logging.getLogger(__name__)


class HealthStatus(str, Enum):
    """Health status values."""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"


@dataclass
class ComponentHealth:
    """Health status of a component."""
    name: str
    status: HealthStatus
    latency_ms: Optional[float] = None
    message: Optional[str] = None
    details: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        result = {
            "name": self.name,
            "status": self.status.value,
        }
        if self.latency_ms is not None:
            result["latency_ms"] = round(self.latency_ms, 2)
        if self.message:
            result["message"] = self.message
        if self.details:
            result["details"] = self.details
        return result


@dataclass
class SystemHealth:
    """Overall system health."""
    status: HealthStatus
    timestamp: datetime
    version: str
    components: Dict[str, ComponentHealth] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "status": self.status.value,
            "timestamp": self.timestamp.isoformat(),
            "version": self.version,
            "components": {
                name: comp.to_dict()
                for name, comp in self.components.items()
            }
        }


class HealthChecker:
    """
    Comprehensive health checker for the application.

    Usage:
        checker = HealthChecker()
        health = await checker.check_all()
    """

    def __init__(self):
        from app.config import settings
        self.settings = settings

    async def check_all(self) -> SystemHealth:
        """Run all health checks and return overall status."""
        components = {}

        # Check database
        components["database"] = await self.check_database()

        # Check cache
        components["cache"] = await self.check_cache()

        # Check external APIs
        components["yahoo_finance"] = await self.check_yahoo_finance()

        # Determine overall status
        statuses = [c.status for c in components.values()]
        if all(s == HealthStatus.HEALTHY for s in statuses):
            overall = HealthStatus.HEALTHY
        elif any(s == HealthStatus.UNHEALTHY for s in statuses):
            overall = HealthStatus.DEGRADED
        else:
            overall = HealthStatus.DEGRADED

        return SystemHealth(
            status=overall,
            timestamp=datetime.utcnow(),
            version=self.settings.APP_VERSION,
            components=components
        )

    async def check_database(self) -> ComponentHealth:
        """Check database connectivity."""
        start = time.perf_counter()

        try:
            from app.database.connection import SessionLocal

            db = SessionLocal()
            try:
                db.execute(text("SELECT 1"))
                latency = (time.perf_counter() - start) * 1000

                return ComponentHealth(
                    name="database",
                    status=HealthStatus.HEALTHY,
                    latency_ms=latency,
                    message="Connected",
                    details={
                        "host": self.settings.DB_HOST,
                        "database": self.settings.DB_NAME
                    }
                )
            finally:
                db.close()

        except Exception as e:
            latency = (time.perf_counter() - start) * 1000
            logger.error(f"Database health check failed: {e}")

            return ComponentHealth(
                name="database",
                status=HealthStatus.UNHEALTHY,
                latency_ms=latency,
                message=f"Connection failed: {str(e)}"
            )

    async def check_cache(self) -> ComponentHealth:
        """Check cache connectivity."""
        start = time.perf_counter()

        try:
            from app.core.cache import get_cache

            cache = get_cache()
            stats = cache.get_stats()
            latency = (time.perf_counter() - start) * 1000

            backend = stats.get("backend", "unknown")
            is_connected = stats.get("connected", True)  # In-memory is always "connected"

            if backend == "redis" and not is_connected:
                return ComponentHealth(
                    name="cache",
                    status=HealthStatus.DEGRADED,
                    latency_ms=latency,
                    message="Redis disconnected, using fallback",
                    details=stats
                )

            return ComponentHealth(
                name="cache",
                status=HealthStatus.HEALTHY,
                latency_ms=latency,
                message=f"Using {backend}",
                details=stats
            )

        except Exception as e:
            latency = (time.perf_counter() - start) * 1000
            logger.error(f"Cache health check failed: {e}")

            return ComponentHealth(
                name="cache",
                status=HealthStatus.DEGRADED,
                latency_ms=latency,
                message=f"Check failed: {str(e)}"
            )

    async def check_yahoo_finance(self) -> ComponentHealth:
        """Check Yahoo Finance API availability."""
        start = time.perf_counter()

        try:
            import httpx

            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(
                    "https://query1.finance.yahoo.com/v8/finance/chart/AAPL",
                    params={"interval": "1d", "range": "1d"}
                )
                latency = (time.perf_counter() - start) * 1000

                if response.status_code == 200:
                    return ComponentHealth(
                        name="yahoo_finance",
                        status=HealthStatus.HEALTHY,
                        latency_ms=latency,
                        message="API accessible"
                    )
                else:
                    return ComponentHealth(
                        name="yahoo_finance",
                        status=HealthStatus.DEGRADED,
                        latency_ms=latency,
                        message=f"HTTP {response.status_code}"
                    )

        except Exception as e:
            latency = (time.perf_counter() - start) * 1000
            logger.warning(f"Yahoo Finance health check failed: {e}")

            return ComponentHealth(
                name="yahoo_finance",
                status=HealthStatus.DEGRADED,
                latency_ms=latency,
                message=f"Check failed: {str(e)}"
            )


# Singleton health checker
_health_checker: Optional[HealthChecker] = None


def get_health_checker() -> HealthChecker:
    """Get the global health checker instance."""
    global _health_checker
    if _health_checker is None:
        _health_checker = HealthChecker()
    return _health_checker
