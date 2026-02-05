"""
FastAPI routes for Industry endpoints.
"""

import logging
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.features.industry.services import IndustryService

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/by-industry",
    tags=["By Industry"],
    responses={404: {"description": "Not found"}}
)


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


@router.post("/refresh-aggregates")
async def refresh_industry_aggregates(
    industry: str = Query(..., description="Industry name to refresh"),
    days: int = Query(7, ge=1, le=365, description="Number of days to refresh"),
    db: Session = Depends(get_db)
):
    """
    Incrementally refresh aggregate table for an industry.

    Updates precomputed aggregates with recent data for faster queries.
    """
    try:
        service = IndustryService(db)
        result = service.refresh_aggregates(industry, days=days)
        if result.get("status") != "success":
            raise HTTPException(status_code=400, detail=result.get("message", "Refresh failed"))
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error refreshing industry aggregates: {e}")
        raise HTTPException(status_code=500, detail=str(e))
