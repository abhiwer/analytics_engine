"""
FastAPI routes for correlation endpoints.
"""

import logging
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.features.correlation.services import CorrelationService

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/correlation",
    tags=["Correlation"],
    responses={404: {"description": "Not found"}}
)


@router.get("/matrix")
async def get_correlation_matrix(
    group: str = Query(..., description="Group by: sector or industry"),
    value: str = Query(..., description="Group value (e.g., Technology)"),
    days: int = Query(90, ge=30, le=365, description="Days of history to analyze"),
    limit: int = Query(20, ge=2, le=50, description="Maximum symbols to include"),
    db: Session = Depends(get_db)
):
    """
    Get correlation matrix for symbols in a sector or industry.

    Returns Pearson correlation coefficients between symbol returns.
    """
    try:
        service = CorrelationService(db)
        result = service.get_correlation_matrix(group, value, days=days, limit=limit)

        if result.get("status") == "error":
            raise HTTPException(status_code=400, detail=result.get("message"))

        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting correlation matrix: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/similar")
async def get_similar_symbols(
    symbol: str = Query(..., description="Target symbol"),
    days: int = Query(90, ge=30, le=365, description="Days of history to analyze"),
    limit: int = Query(10, ge=1, le=50, description="Number of similar symbols to return"),
    db: Session = Depends(get_db)
):
    """
    Find symbols most correlated with the given symbol.

    Returns symbols ranked by correlation coefficient.
    """
    try:
        service = CorrelationService(db)
        result = service.get_similar_symbols(symbol, days=days, limit=limit)

        if result.get("status") == "error":
            raise HTTPException(status_code=400, detail=result.get("message"))

        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error finding similar symbols: {e}")
        raise HTTPException(status_code=500, detail=str(e))
