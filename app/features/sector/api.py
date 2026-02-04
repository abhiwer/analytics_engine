"""
FastAPI routes for Sector endpoints.
"""

import logging
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.connection import engine
from app.features.sector.services import SectorService

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/by-sector",
    tags=["By Sector"],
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


@router.get("/sectors")
async def list_sectors():
    """List available sectors."""
    return {"sectors": SectorService.get_sectors()}


@router.get("/symbols")
async def list_symbols(
    sector: str = Query(...),
    db: Session = Depends(get_db)
):
    """List symbols for a sector."""
    service = SectorService(db)
    symbols = service.get_symbols(sector)
    return {"sector": sector, "symbols": symbols, "total": len(symbols)}


@router.get("/summary")
async def get_summary(
    sector: str = Query(...),
    days: int = Query(30, ge=1, le=3650),
    max_symbols: int = Query(200, ge=1, le=1000),
    db: Session = Depends(get_db)
):
    """Aggregate average close per day for a sector."""
    try:
        service = SectorService(db)
        result = service.get_summary(sector, days=days, max_symbols=max_symbols)
        if result.get("status") != "success":
            raise HTTPException(status_code=404, detail=result.get("message", "No data"))
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting sector summary: {e}")
        raise HTTPException(status_code=500, detail=str(e))
