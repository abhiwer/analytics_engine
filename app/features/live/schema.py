"""
Pydantic schemas for Live Data API.
Request and response validation schemas.
"""

from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class PriceDataPoint(BaseModel):
    """A single price data point."""
    timestamp: datetime
    price: float
    open: Optional[float] = None
    high: Optional[float] = None
    low: Optional[float] = None
    volume: Optional[int] = None


class LivePriceResponse(BaseModel):
    """Response for current live price."""
    symbol: str
    price: float
    bid: Optional[float] = None
    ask: Optional[float] = None
    change: Optional[float] = None
    change_percent: Optional[float] = None
    volume: Optional[int] = None
    timestamp: datetime
    age_seconds: int


class LiveQuoteResponse(BaseModel):
    """Response for detailed quote."""
    symbol: str
    price: float
    bid: Optional[float] = None
    ask: Optional[float] = None
    change: Optional[float] = None
    change_percent: Optional[float] = None
    volume: Optional[int] = None
    market_cap: Optional[float] = None
    pe_ratio: Optional[float] = None
    week_52_high: Optional[float] = None
    week_52_low: Optional[float] = None
    timestamp: datetime


class PriceWithHistory(BaseModel):
    """Live price with historical data."""
    symbol: str
    price: float
    bid: Optional[float] = None
    ask: Optional[float] = None
    change_percent: Optional[float] = None
    timestamp: datetime
    age_seconds: int
    history: List[PriceDataPoint] = []


class BatchPricesResponse(BaseModel):
    """Response for batch price query."""
    symbol: str
    price: float
    bid: Optional[float] = None
    ask: Optional[float] = None
    change_percent: Optional[float] = None
    timestamp: datetime


class FreshnessInfo(BaseModel):
    """Data freshness information for a symbol."""
    last_update: datetime
    age_seconds: int
    is_stale: bool


class StatusResponse(BaseModel):
    """System status response."""
    status: str
    total_symbols: int
    stale_symbols: int
    cache_size: int
    last_update: datetime
    freshness: Dict[str, FreshnessInfo]


class ErrorResponse(BaseModel):
    """Error response."""
    error: str
    details: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)

