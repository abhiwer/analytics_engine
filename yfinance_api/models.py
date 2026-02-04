"""
Data models for YFinance API responses.
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional, Dict, Any


@dataclass
class StockPrice:
    """Single stock price data point."""
    date: datetime
    open: float
    high: float
    low: float
    close: float
    volume: int
    dividends: float = 0.0
    stock_splits: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'date': self.date.isoformat() if isinstance(self.date, datetime) else str(self.date),
            'open': self.open,
            'high': self.high,
            'low': self.low,
            'close': self.close,
            'volume': self.volume,
            'dividends': self.dividends,
            'stock_splits': self.stock_splits
        }


@dataclass
class HistoricData:
    """Historic data for a ticker."""
    ticker: str
    period: str
    interval: str
    data: List[StockPrice]
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    
    @property
    def dates(self) -> List[str]:
        return [p.date.isoformat() if isinstance(p.date, datetime) else str(p.date) for p in self.data]
    
    @property
    def closes(self) -> List[float]:
        return [p.close for p in self.data]
    
    @property
    def opens(self) -> List[float]:
        return [p.open for p in self.data]
    
    @property
    def highs(self) -> List[float]:
        return [p.high for p in self.data]
    
    @property
    def lows(self) -> List[float]:
        return [p.low for p in self.data]
    
    @property
    def volumes(self) -> List[int]:
        return [p.volume for p in self.data]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'ticker': self.ticker,
            'period': self.period,
            'interval': self.interval,
            'count': len(self.data),
            'start_date': self.start_date.isoformat() if self.start_date else None,
            'end_date': self.end_date.isoformat() if self.end_date else None,
            'dates': self.dates,
            'open': self.opens,
            'high': self.highs,
            'low': self.lows,
            'close': self.closes,
            'volume': self.volumes
        }


@dataclass
class LivePrice:
    """Current live price for a ticker."""
    ticker: str
    price: float
    timestamp: datetime
    change: Optional[float] = None
    change_percent: Optional[float] = None
    volume: Optional[int] = None
    market_cap: Optional[float] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'ticker': self.ticker,
            'price': self.price,
            'timestamp': self.timestamp.isoformat(),
            'change': self.change,
            'change_percent': self.change_percent,
            'volume': self.volume,
            'market_cap': self.market_cap
        }


@dataclass
class PerformanceData:
    """Performance analysis data for a ticker."""
    ticker: str
    period: str
    start_price: float
    current_price: float
    percent_change: float
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'ticker': self.ticker,
            'period': self.period,
            'previous_price': self.start_price,
            'current_price': self.current_price,
            'percent_change': self.percent_change,
            'start_time': self.start_time.isoformat() if self.start_time else None,
            'end_time': self.end_time.isoformat() if self.end_time else None
        }


@dataclass
class TickerInfo:
    """Detailed information about a ticker."""
    ticker: str
    name: str
    sector: Optional[str] = None
    industry: Optional[str] = None
    country: Optional[str] = None
    currency: Optional[str] = None
    exchange: Optional[str] = None
    market_cap: Optional[float] = None
    pe_ratio: Optional[float] = None
    dividend_yield: Optional[float] = None
    fifty_two_week_high: Optional[float] = None
    fifty_two_week_low: Optional[float] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'ticker': self.ticker,
            'name': self.name,
            'sector': self.sector,
            'industry': self.industry,
            'country': self.country,
            'currency': self.currency,
            'exchange': self.exchange,
            'market_cap': self.market_cap,
            'pe_ratio': self.pe_ratio,
            'dividend_yield': self.dividend_yield,
            '52_week_high': self.fifty_two_week_high,
            '52_week_low': self.fifty_two_week_low
        }
