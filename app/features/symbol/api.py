"""
FastAPI routes for symbol overview.
"""

import logging
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.connection import engine
from app.features.symbol.services import SymbolService

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/symbol",
    tags=["Symbol Overview"],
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


@router.get("/overview")
async def get_overview(symbol: str = Query(...)):
    """Return symbol overview with sector/industry/marketcap mappings."""
    try:
        data = SymbolService.get_overview(symbol)
        if not data.get("sector") and not data.get("industry") and not data.get("marketcap_bucket"):
            raise HTTPException(status_code=404, detail="Symbol metadata not found")
        return data
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error building symbol overview: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/peers")
async def get_peers(
    symbol: str = Query(...),
    days: int = Query(90, ge=1, le=3650),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """Return peer lists by sector, industry, and market cap."""
    try:
        data = SymbolService.get_peer_lists(db, symbol, days=days, limit=limit)
        return data
    except Exception as e:
        logger.error(f"Error building peer list: {e}")
        raise HTTPException(status_code=500, detail=str(e))
