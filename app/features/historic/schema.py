"""
Pydantic schemas for Historic Data API.
Request and response validation schemas.
"""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class HistoricPriceData(BaseModel):
    """Schema for a single historic price record."""
    date: datetime
    open: float
    high: float
    low: float
    close: float
    volume: Optional[int] = None
    adj_close: Optional[float] = None


class HistoricDataRequest(BaseModel):
    """Schema for historic data query request."""
    symbol: str = Field(..., min_length=1, max_length=20, description="Stock/crypto symbol")
    start_date: Optional[datetime] = Field(None, description="Start date for query")
    end_date: Optional[datetime] = Field(None, description="End date for query")
    limit: int = Field(100, ge=1, le=1000, description="Number of records to return")
    offset: int = Field(0, ge=0, description="Pagination offset")


class PaginationMeta(BaseModel):
    """Pagination metadata."""
    limit: int
    offset: int
    total: int
    has_next: bool


class HistoricDataResponse(BaseModel):
    """Schema for historic data response."""
    symbol: str
    data: List[HistoricPriceData]
    pagination: PaginationMeta

    class Config:
        json_schema_extra = {
            "example": {
                "symbol": "AAPL",
                "data": [
                    {
                        "date": "2024-01-01T00:00:00",
                        "open": 150.5,
                        "high": 151.2,
                        "low": 150.0,
                        "close": 150.8,
                        "volume": 1000000,
                        "adj_close": 150.8
                    }
                ],
                "pagination": {
                    "limit": 100,
                    "offset": 0,
                    "total": 500,
                    "has_next": True
                }
            }
        }


class SymbolInfo(BaseModel):
    """Schema for symbol information."""
    symbol: str
    last_update: datetime
    record_count: int


class SymbolsResponse(BaseModel):
    """Schema for symbols list response."""
    symbols: List[SymbolInfo]
    total: int


class DateRangeInfo(BaseModel):
    """Schema for symbol date range information."""
    symbol: str
    first_date: datetime
    last_date: datetime
    total_records: int


class SymbolStatsResponse(BaseModel):
    """Schema for symbol statistics."""
    symbol: str
    data_points_count: int
    first_date: datetime
    last_date: datetime
    last_updated: datetime
    days_of_data: int


class HistoricDataExportRequest(BaseModel):
    """Schema for data export request."""
    symbol: str
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    format: str = Field("csv", description="Export format (csv or json)")


class DataValidationError(BaseModel):
    """Schema for validation errors."""
    field: str
    error: str
    value: Optional[str] = None


class ErrorResponse(BaseModel):
    """Schema for error responses."""
    error: str
    details: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)

