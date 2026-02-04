"""
FastAPI routes for relative performance endpoints.
"""

import logging
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.connection import engine
from app.features.relative_performance.services import RelativePerformanceService

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/relative-performance",
    tags=["Relative Performance"],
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


@router.get("/rolling")
async def get_rolling_returns(
    symbol: str = Query(...),
    db: Session = Depends(get_db)
):
    """Get rolling returns for a symbol."""
    try:
        service = RelativePerformanceService(db)
        return service.get_rolling_returns(symbol)
    except Exception as e:
        logger.error(f"Error getting rolling returns: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/rankings")
async def get_rankings(
    group: str = Query(..., description="sector, industry, or marketcap"),
    value: str = Query(..., description="sector or industry name"),
    days: int = Query(90, ge=1, le=3650),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """Get top/bottom performers for a sector/industry."""
    try:
        service = RelativePerformanceService(db)
        result = service.get_rankings(group, value, days=days, limit=limit)
        if result.get("status") == "error":
            raise HTTPException(status_code=400, detail=result.get("message"))
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting rankings: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/outperformance")
async def get_outperformance(
    group: str = Query(..., description="sector, industry, or marketcap"),
    value: str = Query(..., description="sector or industry name"),
    days: int = Query(90, ge=1, le=3650),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """Get outperformance vs group average for sector/industry."""
    try:
        service = RelativePerformanceService(db)
        result = service.get_outperformance(group, value, days=days, limit=limit)
        if result.get("status") == "error":
            raise HTTPException(status_code=400, detail=result.get("message"))
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting outperformance: {e}")
        raise HTTPException(status_code=500, detail=str(e))
