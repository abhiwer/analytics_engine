import sys
from pathlib import Path

# Add app directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.core.logging import setup_logging, LoggingMiddleware
from app.core.exceptions import register_exception_handlers

# Initialize logging
setup_logging()
from app.features.historic import router as historic_router
from app.features.live import router as live_router
from app.features.live import ws_router as live_ws_router
from app.features.utils import router as utils_router
from app.features.analytics import router as analytics_router
from app.features.by_category.api import router as by_category_router
from app.features.marketcap import router as marketcap_router
from app.features.sector import router as sector_router
from app.features.industry import router as industry_router
from app.features.symbol import router as symbol_router
from app.features.relative_performance import router as relative_performance_router
from app.features.correlation.api import router as correlation_router
from app.features.alerts.api import router as alerts_router


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    from app.core.exceptions import ErrorResponse, ErrorCode

    # Define common error responses for OpenAPI documentation
    error_responses = {
        400: {
            "description": "Bad Request - Invalid input parameters",
            "model": ErrorResponse,
            "content": {
                "application/json": {
                    "example": {
                        "error": True,
                        "code": "ERR_1003",
                        "message": "Invalid request parameters",
                        "detail": "The 'symbol' parameter must be between 1-20 characters",
                        "request_id": "abc123"
                    }
                }
            }
        },
        404: {
            "description": "Not Found - Resource does not exist",
            "model": ErrorResponse,
            "content": {
                "application/json": {
                    "example": {
                        "error": True,
                        "code": "ERR_1200",
                        "message": "Symbol 'INVALID' not found",
                        "detail": "The symbol does not exist in our database",
                        "request_id": "abc123"
                    }
                }
            }
        },
        422: {
            "description": "Validation Error - Request data failed validation",
            "model": ErrorResponse,
            "content": {
                "application/json": {
                    "example": {
                        "error": True,
                        "code": "ERR_1001",
                        "message": "Validation error",
                        "detail": "[{'loc': ['query', 'limit'], 'msg': 'ensure this value is less than or equal to 1000'}]",
                        "request_id": "abc123"
                    }
                }
            }
        },
        429: {
            "description": "Rate Limited - Too many requests",
            "model": ErrorResponse,
            "content": {
                "application/json": {
                    "example": {
                        "error": True,
                        "code": "ERR_1006",
                        "message": "Rate limit exceeded",
                        "detail": "Too many requests. Please retry after 60 seconds",
                        "request_id": "abc123"
                    }
                }
            }
        },
        500: {
            "description": "Internal Server Error",
            "model": ErrorResponse,
            "content": {
                "application/json": {
                    "example": {
                        "error": True,
                        "code": "ERR_1000",
                        "message": "An unexpected error occurred",
                        "detail": None,
                        "request_id": "abc123"
                    }
                }
            }
        },
        502: {
            "description": "Bad Gateway - External API error",
            "model": ErrorResponse,
            "content": {
                "application/json": {
                    "example": {
                        "error": True,
                        "code": "ERR_1401",
                        "message": "Yahoo Finance API error",
                        "detail": "Failed to fetch data from external source",
                        "request_id": "abc123"
                    }
                }
            }
        },
        503: {
            "description": "Service Unavailable - System not ready",
            "model": ErrorResponse,
            "content": {
                "application/json": {
                    "example": {
                        "error": True,
                        "code": "ERR_1007",
                        "message": "Service temporarily unavailable",
                        "detail": "Database connection not available",
                        "request_id": "abc123"
                    }
                }
            }
        }
    }

    application = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description="""
## Stock Historic Data Analytics Engine API

A comprehensive API for stock and cryptocurrency data analytics.

### Features

- **Historic Data**: Fetch and query historical OHLCV data
- **Live Data**: Real-time price updates via REST and WebSocket
- **Analytics**: News aggregation, sentiment analysis, trending topics
- **Categorization**: Data organized by sector, industry, and market cap

### Error Handling

All errors return a consistent JSON format:

```json
{
    "error": true,
    "code": "ERR_XXXX",
    "message": "Human-readable error message",
    "detail": "Additional details (optional)",
    "request_id": "Request tracking ID"
}
```

### Error Codes

| Code Range | Category |
|------------|----------|
| ERR_1000-1099 | General errors |
| ERR_1100-1199 | Database errors |
| ERR_1200-1299 | Symbol errors |
| ERR_1300-1399 | Data errors |
| ERR_1400-1499 | External API errors |
| ERR_1500-1599 | News/Analytics errors |
| ERR_1600-1699 | WebSocket errors |

### Rate Limits

- Default: 100 requests/minute
- Batch endpoints: 50 requests/minute
- Export endpoints: 10 requests/minute

### Authentication

Currently, no authentication is required. API keys may be added in future versions.
        """,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_tags=[
            {"name": "Root", "description": "API information endpoints"},
            {"name": "Health", "description": "Health check and monitoring endpoints"},
            {"name": "Historic Data", "description": "Historical OHLCV data operations"},
            {"name": "Live Data", "description": "Real-time price data operations"},
            {"name": "WebSocket Live Data", "description": "Real-time price streaming via WebSocket"},
            {"name": "Analytics", "description": "News, sentiment, and trending analysis"},
            {"name": "By Category/Sector", "description": "Data categorized by sector"},
            {"name": "By Marketcap", "description": "Data categorized by market capitalization"},
            {"name": "By Sector", "description": "Sector-based aggregations"},
            {"name": "By Industry", "description": "Industry-based aggregations"},
            {"name": "Symbol Overview", "description": "Symbol metadata and peer analysis"},
            {"name": "Relative Performance", "description": "Performance rankings and comparisons"},
            {"name": "Correlation", "description": "Symbol correlation and similarity analysis"},
            {"name": "Alerts", "description": "Anomaly detection and alert management"},
            {"name": "Utilities", "description": "Utility and configuration endpoints"}
        ],
        responses=error_responses
    )
    
    # Add logging middleware (must be added before CORS)
    application.add_middleware(LoggingMiddleware)

    # Configure CORS
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=settings.CORS_ALLOW_CREDENTIALS,
        allow_methods=settings.CORS_ALLOW_METHODS,
        allow_headers=settings.CORS_ALLOW_HEADERS,
    )
    
    # Register exception handlers
    register_exception_handlers(application)

    # Include routers
    application.include_router(historic_router)
    application.include_router(live_router)
    application.include_router(live_ws_router)
    application.include_router(utils_router)
    application.include_router(analytics_router)
    application.include_router(by_category_router)
    application.include_router(marketcap_router)
    application.include_router(sector_router)
    application.include_router(industry_router)
    application.include_router(symbol_router)
    application.include_router(relative_performance_router)
    application.include_router(correlation_router)
    application.include_router(alerts_router)

    # Root endpoint
    @application.get("/", tags=["Root"])
    async def root():
        """Root endpoint with API information."""
        return {
            "name": settings.APP_NAME,
            "version": settings.APP_VERSION,
            "docs": "/docs",
            "redoc": "/redoc",
        }
    
    # Health check endpoints
    @application.get("/health", tags=["Health"])
    async def health_check():
        """Simple health check endpoint for load balancers."""
        return {"status": "healthy"}

    @application.get("/health/detailed", tags=["Health"])
    async def detailed_health_check():
        """Detailed health check with component status."""
        from app.core.health import get_health_checker
        checker = get_health_checker()
        health = await checker.check_all()
        return health.to_dict()

    @application.get("/health/ready", tags=["Health"])
    async def readiness_check():
        """Kubernetes readiness probe - checks if app can serve traffic."""
        from app.core.health import get_health_checker, HealthStatus
        checker = get_health_checker()
        health = await checker.check_all()

        if health.components.get("database", {}).status == HealthStatus.UNHEALTHY:
            return JSONResponse(
                status_code=503,
                content={"ready": False, "reason": "Database unavailable"}
            )
        return {"ready": True}

    @application.get("/health/live", tags=["Health"])
    async def liveness_check():
        """Kubernetes liveness probe - checks if app is alive."""
        return {"alive": True}
    
    return application


app = create_app()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG
    )
