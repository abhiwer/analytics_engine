"""
FastAPI routes for Live Data endpoints.
"""

import logging
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.connection import engine
from app.features.live.services import LiveDataService
from app.features.live.schema import (
    LivePriceResponse,
    LiveQuoteResponse,
    PriceWithHistory,
    BatchPricesResponse,
    StatusResponse,
    ErrorResponse
)

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/live",
    tags=["Live Data"],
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


@router.get("/price/{symbol}", response_model=LivePriceResponse)
async def get_live_price(
    symbol: str,
    db: Session = Depends(get_db)
):
    """
    Get current price for a symbol.

    Args:
        symbol: Stock/crypto symbol (e.g., AAPL, BTC-USD)

    Returns:
        Current price with bid/ask and change information
    """
    try:
        service = LiveDataService(db)

        # Fetch live price
        price_data = service.fetch_live_price(symbol)

        if not price_data:
            raise HTTPException(
                status_code=404,
                detail=f"Price data not available for {symbol}"
            )

        # Get from database
        price_info = service.get_price_data(symbol)

        if not price_info:
            raise HTTPException(
                status_code=404,
                detail=f"No data found for {symbol}"
            )

        return LivePriceResponse(**price_info)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting live price: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error retrieving price: {str(e)}"
        )


@router.get("/quote/{symbol}", response_model=LiveQuoteResponse)
async def get_live_quote(
    symbol: str,
    fields: Optional[str] = Query(None, description="Comma-separated fields to include"),
    db: Session = Depends(get_db)
):
    """
    Get detailed quote for a symbol.

    Args:
        symbol: Stock/crypto symbol
        fields: Optional comma-separated fields (price, volume, market_cap, pe_ratio, etc.)

    Returns:
        Full quote with all available data
    """
    try:
        service = LiveDataService(db)

        # Fetch quote data
        quote_data = service.fetch_quote(symbol)

        if not quote_data:
            raise HTTPException(
                status_code=404,
                detail=f"Quote not available for {symbol}"
            )

        # Filter fields if requested
        if fields:
            field_list = [f.strip() for f in fields.split(',')]
            quote_data = {k: v for k, v in quote_data.items() if k in field_list}

        return LiveQuoteResponse(**quote_data)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting quote: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error retrieving quote: {str(e)}"
        )


@router.get("/batch", response_model=List[BatchPricesResponse])
async def get_batch_prices(
    symbols: str = Query(..., description="Comma-separated symbols (max 100)"),
    db: Session = Depends(get_db)
):
    """
    Get prices for multiple symbols.

    Args:
        symbols: Comma-separated list of symbols (max 100)

    Returns:
        Array of price data for requested symbols
    """
    try:
        # Parse symbols
        symbol_list = [s.strip().upper() for s in symbols.split(',')]

        # Validate count
        if len(symbol_list) > 100:
            raise HTTPException(
                status_code=400,
                detail="Maximum 100 symbols allowed per request"
            )

        service = LiveDataService(db)

        # Fetch batch prices
        prices, failed = service.fetch_batch_prices(symbol_list)

        # Convert to response format
        result = []
        for symbol, price_data in prices.items():
            result.append(BatchPricesResponse(
                symbol=symbol,
                **{k: v for k, v in price_data.items() if k not in ['symbol']}
            ))

        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in batch prices: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error retrieving prices: {str(e)}"
        )


@router.get("/price-with-history/{symbol}", response_model=PriceWithHistory)
async def get_price_with_history(
    symbol: str,
    hours: int = Query(24, ge=1, le=72, description="Hours of history to include"),
    db: Session = Depends(get_db)
):
    """
    Get current price with historical snapshots.

    Args:
        symbol: Stock/crypto symbol
        hours: Number of hours of history (1-72)

    Returns:
        Current price with recent snapshots
    """
    try:
        service = LiveDataService(db)

        price_info = service.get_price_data(symbol, include_history=True)

        if not price_info:
            raise HTTPException(
                status_code=404,
                detail=f"No data found for {symbol}"
            )

        return PriceWithHistory(**price_info)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting price with history: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error retrieving data: {str(e)}"
        )


@router.get("/status", response_model=StatusResponse)
async def get_live_status(
    db: Session = Depends(get_db)
):
    """
    Get live data system status and freshness information.

    Returns:
        System status including data freshness and cache statistics
    """
    try:
        service = LiveDataService(db)
        status = service.get_status()
        return StatusResponse(**status)

    except Exception as e:
        logger.error(f"Error getting status: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error retrieving status: {str(e)}"
        )


@router.post("/update/{symbol}")
async def update_live_price(
    symbol: str,
    db: Session = Depends(get_db)
):
    """
    Manually trigger price update for a symbol.

    Args:
        symbol: Stock/crypto symbol

    Returns:
        Updated price data
    """
    try:
        service = LiveDataService(db)

        # Fetch fresh price
        price_data = service.fetch_live_price(symbol, use_cache=False)

        if not price_data:
            raise HTTPException(
                status_code=404,
                detail=f"Unable to fetch price for {symbol}"
            )

        # Update database
        result = service.update_live_price(symbol, price_data)

        if not result:
            raise HTTPException(
                status_code=400,
                detail="Price data validation failed"
            )

        return {
            "status": "success",
            "symbol": symbol,
            "price": result['price'],
            "timestamp": result['timestamp'],
            "is_anomaly": result['is_anomaly']
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating price: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error updating price: {str(e)}"
        )

