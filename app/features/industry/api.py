"""
FastAPI routes for Industry endpoints.
"""

import logging
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.connection import engine
from app.features.industry.services import IndustryService

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/by-industry",
    tags=["By Industry"],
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


@router.get("/industries")
async def list_industries():
    """List available industries."""
    return {"industries": IndustryService.get_industries()}


@router.get("/symbols")
async def list_symbols(
    industry: str = Query(...),
    db: Session = Depends(get_db)
):
    """List symbols for an industry."""
    service = IndustryService(db)
    symbols = service.get_symbols(industry)
    return {"industry": industry, "symbols": symbols, "total": len(symbols)}


@router.get("/summary")
async def get_summary(
    industry: str = Query(...),
    days: int = Query(30, ge=1, le=3650),
    max_symbols: int = Query(200, ge=1, le=1000),
    db: Session = Depends(get_db)
):
    """Aggregate average close per day for an industry."""
    try:
        service = IndustryService(db)
        result = service.get_summary(industry, days=days, max_symbols=max_symbols)
        if result.get("status") != "success":
            raise HTTPException(status_code=404, detail=result.get("message", "No data"))
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting industry summary: {e}")
        raise HTTPException(status_code=500, detail=str(e))
