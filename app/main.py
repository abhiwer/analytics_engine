import sys
from pathlib import Path

# Add app directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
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


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    application = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description="API for stock and cryptocurrency historic and live data",
        docs_url="/docs",
        redoc_url="/redoc",
    )
    
    # Configure CORS
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=settings.CORS_ALLOW_CREDENTIALS,
        allow_methods=settings.CORS_ALLOW_METHODS,
        allow_headers=settings.CORS_ALLOW_HEADERS,
    )
    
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
    
    # Health check endpoint
    @application.get("/health", tags=["Health"])
    async def health_check():
        """Health check endpoint."""
        return {"status": "healthy"}
    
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
