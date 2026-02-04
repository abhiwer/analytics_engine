"""
FastAPI routes for Utilities endpoints.
Health checks, statistics, symbols list, currencies, etc.
"""

import logging
from datetime import datetime
from typing import List, Dict
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.connection import engine
from app.features.historic.services import HistoricDataService
from app.features.utils.services import UtilsService
from app.features.utils.schema import CurrenciesResponse, CategoriesResponse

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/utils",
    tags=["Utilities"],
    responses={404: {"description": "Not found"}}
)


def get_db():
    """Get database session dependency."""
    from sqlalchemy.orm import sessionmaker
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get("/health")
async def health_check():
    """
    Comprehensive health check endpoint.

    Returns:
        System health status with database and external API status
    """
    try:
        # Check database connectivity
        db_status = "healthy"
        try:
            with get_db() as db:
                pass
        except Exception as e:
            db_status = f"unhealthy: {str(e)}"

        return {
            "status": "healthy" if db_status == "healthy" else "degraded",
            "timestamp": datetime.utcnow(),
            "database": db_status,
            "external_apis": {
                "yahoo_finance": "operational"  # You can add actual checks here
            }
        }

    except Exception as e:
        logger.error(f"Health check error: {e}")
        return {
            "status": "unhealthy",
            "error": str(e),
            "timestamp": datetime.utcnow()
        }


@router.get("/ready")
async def readiness_check(db: Session = Depends(get_db)):
    """
    Kubernetes readiness probe.

    Returns:
        Ready status
    """
    try:
        # Check database
        from sqlalchemy import text
        db.execute(text("SELECT 1"))
        return {"ready": True, "timestamp": datetime.utcnow()}
    except Exception as e:
        logger.error(f"Readiness check failed: {e}")
        raise HTTPException(status_code=503, detail="Service not ready")


@router.get("/status")
async def get_status(db: Session = Depends(get_db)):
    """
    Get data freshness and system status.

    Returns:
        Status including last updates and data counts
    """
    try:
        service = HistoricDataService(db)
        symbols = service.get_all_symbols()

        total_records = 0
        latest_update = None

        for symbol in symbols:
            stats = service.get_symbol_stats(symbol)
            if stats:
                total_records += stats['data_points_count']
                if not latest_update or stats['last_updated'] > latest_update:
                    latest_update = stats['last_updated']

        return {
            "status": "operational",
            "timestamp": datetime.utcnow(),
            "data": {
                "total_symbols": len(symbols),
                "total_records": total_records,
                "last_update": latest_update
            }
        }

    except Exception as e:
        logger.error(f"Error getting status: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/symbols")
async def get_symbols(
    db: Session = Depends(get_db)
):
    """
    Get list of all available symbols.

    Returns:
        List of symbols with metadata
    """
    try:
        service = HistoricDataService(db)
        symbols = service.get_all_symbols()

        symbol_list = []
        for symbol in symbols:
            stats = service.get_symbol_stats(symbol)
            if stats:
                symbol_list.append({
                    "symbol": symbol,
                    "record_count": stats['data_points_count'],
                    "first_date": stats['first_date'],
                    "last_date": stats['last_date'],
                    "last_updated": stats['last_updated'],
                    "days_of_data": stats['days_of_data']
                })

        return {
            "symbols": symbol_list,
            "total": len(symbol_list)
        }

    except Exception as e:
        logger.error(f"Error getting symbols: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/currencies", response_model=CurrenciesResponse)
async def get_currencies(
    category: str = Query("crypto", description="Symbol category (crypto, us, mega, large, mid, small, micro, nano)")
):
    """
    Get list of supported currencies/symbols for a category.

    Returns:
        List of symbol strings
    """
    currencies = UtilsService.get_currencies(category)
    return {"currencies": currencies}


@router.get("/categories", response_model=CategoriesResponse)
async def get_categories():
    """
    Get available symbol categories with counts.
    """
    return {"categories": UtilsService.get_all_categories()}


@router.get("/version")
async def get_version():
    """
    Get API version and build information.

    Returns:
        Version and build information
    """
    from app.config import settings

    return {
        "app_name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "environment": "development" if settings.DEBUG else "production",
        "timestamp": datetime.utcnow()
    }


@router.get("/config")
async def get_config():
    """
    Get non-sensitive configuration information.

    Returns:
        Configuration details (non-sensitive)
    """
    from app.config import settings

    return {
        "app_name": settings.APP_NAME,
        "host": settings.HOST,
        "port": settings.PORT,
        "debug": settings.DEBUG,
        "max_workers": settings.MAX_WORKERS,
        "cors_origins": settings.CORS_ORIGINS,
        "rate_limit": {
            "default": "100 requests per minute",
            "endpoints": {
                "export": "10 requests per minute",
                "batch": "50 requests per minute"
            }
        },
        "pagination": {
            "default_limit": 100,
            "max_limit": 1000
        }
    }
