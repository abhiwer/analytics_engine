"""
YFinance API Wrapper

A standalone, customizable wrapper for Yahoo Finance API.

Usage:
    from yfinance_api import YFinanceClient, YFinanceConfig
    
    # Use default config
    client = YFinanceClient()
    
    # Or customize
    config = YFinanceConfig(
        timeout=30,
        max_retries=3,
        cache_enabled=True
    )
    client = YFinanceClient(config=config)
    
    # Get data
    data = client.get_historic_data("AAPL", period="1mo")
    price = client.get_live_price("BTC-GBP")
    performance = client.analyze_performance(["AAPL", "GOOGL"], period="daily")
"""

from .client import YFinanceClient
from .config import YFinanceConfig, default_config
from .models import HistoricData, StockPrice, LivePrice, PerformanceData, TickerInfo
from .exceptions import (
    YFinanceError,
    TickerNotFoundError,
    InvalidPeriodError,
    InvalidIntervalError,
    RateLimitError,
    ConnectionError,
    DataProcessingError,
    TimeoutError
)
from .cache import SimpleCache, get_cache

__all__ = [
    # Client
    "YFinanceClient",
    
    # Config
    "YFinanceConfig",
    "default_config",
    
    # Models
    "HistoricData",
    "StockPrice", 
    "LivePrice",
    "PerformanceData",
    "TickerInfo",
    
    # Exceptions
    "YFinanceError",
    "TickerNotFoundError",
    "InvalidPeriodError",
    "InvalidIntervalError",
    "RateLimitError",
    "ConnectionError",
    "DataProcessingError",
    "TimeoutError",
    
    # Cache
    "SimpleCache",
    "get_cache",
]

__version__ = "1.0.0"
