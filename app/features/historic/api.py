"""
FastAPI routes for Historic Data endpoints.
"""

import logging
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.connection import engine
from app.features.historic.services import HistoricDataService
from app.features.historic.schema import (
    HistoricDataRequest,
    HistoricDataResponse,
    SymbolsResponse,
    SymbolInfo,
    DateRangeInfo,
    SymbolStatsResponse,
    ErrorResponse
)

logger = logging.getLogger(__name__)

# Create router
router = APIRouter(
    prefix="/api/historic",
    tags=["Historic Data"],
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


@router.post("/fetch", response_model=dict)
async def fetch_historic_data(
    symbol: str = Query(..., min_length=1, max_length=20),
    period: str = Query("max", description="Time period (max, 1y, 6mo, 3mo, 1mo)"),
    db: Session = Depends(get_db)
):
    """
    Fetch historic data for a symbol from Yahoo Finance.

    Args:
        symbol: Stock/crypto symbol (e.g., AAPL, BTC-USD)
        period: Time period (default: max)

    Returns:
        Dictionary with fetch results and stats
    """
    try:
        service = HistoricDataService(db)
        result = service.fetch_and_store_historic_data(symbol, period)
        return {
            "status": "success",
            "result": result
        }
    except Exception as e:
        logger.error(f"Error fetching historic data: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to fetch historic data: {str(e)}"
        )


@router.get("/data", response_model=HistoricDataResponse)
async def get_historic_data(
    symbol: str = Query(..., min_length=1, max_length=20),
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db)
):
    """
    Get historic data for a symbol with optional date range filtering.

    Args:
        symbol: Stock/crypto symbol
        start_date: Optional start date for query
        end_date: Optional end date for query
        limit: Number of records (default: 100, max: 1000)
        offset: Pagination offset (default: 0)

    Returns:
        Historic data with pagination metadata
    """
    try:
        service = HistoricDataService(db)
        data = service.get_symbol_data(symbol, start_date, end_date, limit, offset)
        return HistoricDataResponse(**data)
    except Exception as e:
        logger.error(f"Error retrieving historic data: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve historic data: {str(e)}"
        )


@router.get("/symbols", response_model=SymbolsResponse)
async def get_symbols(db: Session = Depends(get_db)):
    """
    Get list of all available symbols.

    Returns:
        List of symbols with metadata
    """
    try:
        service = HistoricDataService(db)
        symbols = service.get_all_symbols()

        # Get metadata for each symbol
        symbol_infos = []
        for symbol in symbols:
            stats = service.get_symbol_stats(symbol)
            if stats:
                symbol_infos.append(SymbolInfo(
                    symbol=symbol,
                    last_update=stats['last_updated'],
                    record_count=stats['data_points_count']
                ))

        return SymbolsResponse(
            symbols=symbol_infos,
            total=len(symbol_infos)
        )
    except Exception as e:
        logger.error(f"Error retrieving symbols: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve symbols: {str(e)}"
        )


@router.get("/date-range/{symbol}", response_model=DateRangeInfo)
async def get_symbol_date_range(
    symbol: str,
    db: Session = Depends(get_db)
):
    """
    Get available date range for a symbol.

    Args:
        symbol: Stock/crypto symbol

    Returns:
        First and last date available for symbol
    """
    try:
        service = HistoricDataService(db)
        stats = service.get_symbol_stats(symbol)

        if not stats:
            raise HTTPException(
                status_code=404,
                detail=f"Symbol {symbol} not found"
            )

        return DateRangeInfo(
            symbol=symbol,
            first_date=stats['first_date'],
            last_date=stats['last_date'],
            total_records=stats['data_points_count']
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving date range: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve date range: {str(e)}"
        )


@router.get("/stats/{symbol}", response_model=SymbolStatsResponse)
async def get_symbol_stats(
    symbol: str,
    db: Session = Depends(get_db)
):
    """
    Get statistics for a symbol.

    Args:
        symbol: Stock/crypto symbol

    Returns:
        Symbol statistics including data points count and date range
    """
    try:
        service = HistoricDataService(db)
        stats = service.get_symbol_stats(symbol)

        if not stats:
            raise HTTPException(
                status_code=404,
                detail=f"Symbol {symbol} not found"
            )

        return SymbolStatsResponse(**stats)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving stats: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve stats: {str(e)}"
        )


@router.get("/stats", response_model=dict)
async def get_all_stats(db: Session = Depends(get_db)):
    """
    Get overall database statistics.

    Returns:
        Overall stats for all symbols
    """
    try:
        service = HistoricDataService(db)
        symbols = service.get_all_symbols()

        total_records = 0
        stats_by_symbol = []

        for symbol in symbols:
            stats = service.get_symbol_stats(symbol)
            if stats:
                total_records += stats['data_points_count']
                stats_by_symbol.append(stats)

        return {
            "status": "success",
            "total_symbols": len(symbols),
            "total_records": total_records,
            "last_updated": datetime.utcnow(),
            "symbols": stats_by_symbol
        }
    except Exception as e:
        logger.error(f"Error retrieving stats: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve stats: {str(e)}"
        )

