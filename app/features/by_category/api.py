"""
FastAPI routes for By-Category/Sector endpoints.
"""

import logging
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.connection import engine
from app.features.by_category.services import ByCategoryService
from app.features.by_category.schema import (
    SectorResponse,
    SectorDetailResponse,
    SymbolSectorInfo,
    SectorNewsResponse,
    SymbolSearch,
    RelatedSymbols
)

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/by-category",
    tags=["By Category/Sector"],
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


@router.post("/initialize")
async def initialize_sectors(db: Session = Depends(get_db)):
    """
    Initialize standard sectors in database.
    Run this once to populate sectors.

    Returns:
        Initialization result
    """
    try:
        service = ByCategoryService(db)
        result = service.initialize_sectors()
        return {
            "status": "success",
            "message": f"Initialized {result['created']} new sectors",
            "result": result
        }
    except Exception as e:
        logger.error(f"Error initializing sectors: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/import-symbols")
async def import_symbols_metadata(db: Session = Depends(get_db)):
    """
    Import symbol-to-sector mappings from symbols_metadata.
    """
    try:
        service = ByCategoryService(db)
        return service.import_symbols_metadata()
    except Exception as e:
        logger.error(f"Error importing symbols metadata: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/agg3y/views")
async def list_agg_views(db: Session = Depends(get_db)):
    """
    List available nasdaq_*_agg3y views.
    """
    try:
        service = ByCategoryService(db)
        return {"views": service.get_agg_views()}
    except Exception as e:
        logger.error(f"Error listing agg views: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/agg3y/query")
async def query_agg_view(
    view: str = Query(..., description="View name, e.g. nasdaq_technology_agg3y"),
    symbol: Optional[str] = Query(None),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db)
):
    """
    Query a nasdaq_*_agg3y view for aggregated data.
    """
    try:
        service = ByCategoryService(db)
        result = service.query_agg_view(view, symbol=symbol, limit=limit, offset=offset)
        if result.get("status") != "success":
            raise HTTPException(status_code=404, detail=result.get("message", "View not found"))
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error querying agg view: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/agg3y/summary")
async def get_agg_summary(
    view: str = Query(..., description="View name, e.g. nasdaq_technology_agg3y"),
    days: int = Query(30, ge=1, le=3650),
    db: Session = Depends(get_db)
):
    """
    Get average close per day for a view and per subcategory.
    """
    try:
        service = ByCategoryService(db)
        result = service.get_agg_summary(view, days=days)
        if result.get("status") != "success":
            raise HTTPException(status_code=404, detail=result.get("message", "View not found"))
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting agg summary: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sectors", response_model=List[SectorResponse])
async def get_sectors(db: Session = Depends(get_db)):
    """
    Get all sectors.

    Returns:
        List of sectors with industry counts
    """
    try:
        service = ByCategoryService(db)
        sectors = service.get_all_sectors()

        return [SectorResponse(**s) for s in sectors]

    except Exception as e:
        logger.error(f"Error getting sectors: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sectors/{sector_id}", response_model=SectorDetailResponse)
async def get_sector_details(
    sector_id: int,
    db: Session = Depends(get_db)
):
    """
    Get detailed information about a sector.

    Args:
        sector_id: Sector ID

    Returns:
        Detailed sector information
    """
    try:
        service = ByCategoryService(db)
        sector = service.get_sector_details(sector_id)

        if not sector:
            raise HTTPException(status_code=404, detail=f"Sector {sector_id} not found")

        return SectorDetailResponse(**sector)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting sector details: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/symbols/{symbol}/sector", response_model=SymbolSectorInfo)
async def get_symbol_sector(
    symbol: str,
    db: Session = Depends(get_db)
):
    """
    Get sector information for a symbol.

    Args:
        symbol: Stock/crypto symbol

    Returns:
        Symbol with sector and industry information
    """
    try:
        service = ByCategoryService(db)
        sector_info = service.get_symbol_sector(symbol)

        if not sector_info:
            raise HTTPException(
                status_code=404,
                detail=f"No sector information found for {symbol}"
            )

        return SymbolSectorInfo(**sector_info)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting symbol sector: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/symbols/map")
async def map_symbol_to_sector(
    symbol: str = Query(...),
    sector_id: int = Query(...),
    industry_id: Optional[int] = Query(None),
    db: Session = Depends(get_db)
):
    """
    Map a symbol to a sector/industry.

    Args:
        symbol: Stock/crypto symbol
        sector_id: Sector ID
        industry_id: Optional industry ID

    Returns:
        Mapping result
    """
    try:
        service = ByCategoryService(db)
        result = service.map_symbol_to_sector(symbol, sector_id, industry_id)

        return result

    except Exception as e:
        logger.error(f"Error mapping symbol: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sectors/{sector_id}/symbols")
async def get_sector_symbols(
    sector_id: int,
    db: Session = Depends(get_db)
):
    """
    Get all symbols in a sector.

    Args:
        sector_id: Sector ID

    Returns:
        List of symbols
    """
    try:
        service = ByCategoryService(db)
        symbols = service.get_symbols_in_sector(sector_id)

        return {
            "sector_id": sector_id,
            "symbols": symbols,
            "total": len(symbols)
        }

    except Exception as e:
        logger.error(f"Error getting sector symbols: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sectors/{sector_id}/news", response_model=SectorNewsResponse)
async def get_sector_news(
    sector_id: int,
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """
    Get latest news for a sector.

    Args:
        sector_id: Sector ID
        limit: Number of articles

    Returns:
        News articles for sector
    """
    try:
        service = ByCategoryService(db)
        news = service.get_sector_news(sector_id, limit=limit)

        return SectorNewsResponse(
            sector_id=sector_id,
            articles=news,
            total=len(news)
        )

    except Exception as e:
        logger.error(f"Error getting sector news: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/search")
async def search_symbols(
    query: str = Query(..., min_length=1),
    db: Session = Depends(get_db)
):
    """
    Search symbols by symbol or sector.

    Args:
        query: Search query

    Returns:
        Matching symbols with their sectors
    """
    try:
        service = ByCategoryService(db)
        results = service.search_symbols(query)

        return {
            "query": query,
            "results": [SymbolSearch(**r) for r in results],
            "total": len(results)
        }

    except Exception as e:
        logger.error(f"Error searching: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/symbols/{symbol}/related", response_model=RelatedSymbols)
async def get_related_symbols(
    symbol: str,
    db: Session = Depends(get_db)
):
    """
    Get symbols in the same sector (related symbols).

    Args:
        symbol: Stock/crypto symbol

    Returns:
        Related symbols in same sector
    """
    try:
        service = ByCategoryService(db)
        sector_info = service.get_symbol_sector(symbol)
        related = service.get_related_symbols(symbol)

        if not sector_info:
            raise HTTPException(
                status_code=404,
                detail=f"No sector information found for {symbol}"
            )

        return RelatedSymbols(
            symbol=symbol,
            sector=sector_info['sector']['name'],
            related=related
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting related symbols: {e}")
        raise HTTPException(status_code=500, detail=str(e))
