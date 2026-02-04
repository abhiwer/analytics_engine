"""
FastAPI routes for Market Cap endpoints.
"""

import logging
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.connection import engine
from app.features.marketcap.services import MarketcapService

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/by-marketcap",
    tags=["By Marketcap"],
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


@router.get("/buckets")
async def list_buckets():
    """List available market cap buckets."""
    return {"buckets": MarketcapService.get_buckets()}


@router.get("/symbols")
async def list_symbols(
    bucket: str = Query(...),
    db: Session = Depends(get_db)
):
    """List symbols for a bucket."""
    service = MarketcapService(db)
    symbols = service.get_symbols(bucket)
    return {"bucket": bucket, "symbols": symbols, "total": len(symbols)}


@router.get("/summary")
async def get_summary(
    bucket: str = Query(...),
    days: int = Query(30, ge=1, le=3650),
    max_symbols: int = Query(200, ge=1, le=1000),
    db: Session = Depends(get_db)
):
    """Aggregate average close per day for a bucket."""
    try:
        service = MarketcapService(db)
        result = service.get_summary(bucket, days=days, max_symbols=max_symbols)
        if result.get("status") != "success":
            raise HTTPException(status_code=404, detail=result.get("message", "No data"))
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting marketcap summary: {e}")
        raise HTTPException(status_code=500, detail=str(e))
