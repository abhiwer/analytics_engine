"""
YFinance API Client

A robust, customizable wrapper for Yahoo Finance API.
"""
import time
import logging
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any, Union

import yfinance as yf
import pandas as pd

from .config import YFinanceConfig, default_config
from .models import HistoricData, StockPrice, LivePrice, PerformanceData, TickerInfo
from .exceptions import (
    YFinanceError, TickerNotFoundError, InvalidPeriodError,
    InvalidIntervalError, DataProcessingError, RateLimitError
)
from .cache import SimpleCache, get_cache


logger = logging.getLogger(__name__)


class YFinanceClient:
    """
    YFinance API Client
    
    A robust wrapper around yfinance with:
    - Configurable settings
    - Error handling and retries
    - Optional caching
    - Rate limiting
    - Type-safe responses
    
    Usage:
        client = YFinanceClient()
        data = client.get_historic_data("AAPL", period="1mo")
        price = client.get_live_price("BTC-GBP")
    """
    
    def __init__(self, config: Optional[YFinanceConfig] = None):
        """
        Initialize the client.
        
        Args:
            config: Optional configuration. Uses default_config if not provided.
        """
        self.config = config or default_config
        self._cache = get_cache() if self.config.cache_enabled else None
        self._last_request_time = 0.0
        self._request_count = 0
    
    def _rate_limit(self) -> None:
        """Apply rate limiting if enabled."""
        if not self.config.rate_limit_enabled:
            return
        
        current_time = time.time()
        time_since_last = current_time - self._last_request_time
        
        # Reset counter every minute
        if time_since_last > 60:
            self._request_count = 0
        
        # Check rate limit
        if self._request_count >= self.config.requests_per_minute:
            sleep_time = 60 - time_since_last
            if sleep_time > 0:
                logger.debug(f"Rate limit reached, sleeping for {sleep_time:.2f}s")
                time.sleep(sleep_time)
                self._request_count = 0
        
        self._request_count += 1
        self._last_request_time = time.time()
    
    def _retry_operation(self, operation, *args, **kwargs) -> Any:
        """Execute operation with retry logic."""
        last_error = None
        
        for attempt in range(self.config.max_retries):
            try:
                return operation(*args, **kwargs)
            except Exception as e:
                last_error = e
                if attempt < self.config.max_retries - 1:
                    sleep_time = self.config.retry_delay * (attempt + 1)
                    logger.warning(f"Attempt {attempt + 1} failed: {e}. Retrying in {sleep_time}s...")
                    time.sleep(sleep_time)
        
        if self.config.raise_on_error:
            raise last_error
        return None
    
    def _get_from_cache(self, key: str) -> Optional[Any]:
        """Get value from cache if enabled."""
        if self._cache:
            return self._cache.get(key)
        return None
    
    def _set_in_cache(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """Set value in cache if enabled."""
        if self._cache:
            self._cache.set(key, value, ttl or self.config.cache_ttl)
    
    def _parse_dataframe(self, df: pd.DataFrame, ticker: str) -> List[StockPrice]:
        """Parse yfinance DataFrame into StockPrice objects."""
        if df.empty:
            return []
        
        prices = []
        df = df.reset_index()
        
        # Handle multi-level columns from yfinance
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = [col[0] if col[1] == '' or col[1] == ticker else col[0] for col in df.columns]
        
        # Rename columns to standard names
        column_map = {
            'Datetime': 'Date',
            'Stock Splits': 'Stock_Splits'
        }
        df = df.rename(columns=column_map)
        
        for _, row in df.iterrows():
            try:
                date_val = row.get('Date') or row.get('Datetime')
                if isinstance(date_val, str):
                    date_val = datetime.fromisoformat(date_val)
                
                prices.append(StockPrice(
                    date=date_val,
                    open=float(row.get('Open', 0)),
                    high=float(row.get('High', 0)),
                    low=float(row.get('Low', 0)),
                    close=float(row.get('Close', 0)),
                    volume=int(row.get('Volume', 0)),
                    dividends=float(row.get('Dividends', 0)),
                    stock_splits=float(row.get('Stock_Splits', 0))
                ))
            except Exception as e:
                logger.warning(f"Error parsing row for {ticker}: {e}")
                continue
        
        return prices
    
    # ==================== PUBLIC METHODS ====================
    
    def get_historic_data(
        self,
        ticker: str,
        period: str = None,
        interval: str = None,
        start: Optional[datetime] = None,
        end: Optional[datetime] = None
    ) -> Optional[HistoricData]:
        """
        Get historic price data for a ticker.
        
        Args:
            ticker: Stock/crypto ticker symbol
            period: Data period (1d, 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y, 10y, ytd, max)
            interval: Data interval (1m, 2m, 5m, 15m, 30m, 60m, 90m, 1h, 1d, 5d, 1wk, 1mo, 3mo)
            start: Start date (alternative to period)
            end: End date (alternative to period)
        
        Returns:
            HistoricData object or None if failed
        """
        period = period or self.config.default_period
        interval = interval or self.config.default_interval
        
        # Validate inputs
        if not start and not self.config.validate_period(period):
            raise InvalidPeriodError(period, self.config.valid_periods)
        if not self.config.validate_interval(interval):
            raise InvalidIntervalError(interval, self.config.valid_intervals)
        
        # Check cache
        cache_key = f"historic:{ticker}:{period}:{interval}:{start}:{end}"
        cached = self._get_from_cache(cache_key)
        if cached:
            logger.debug(f"Cache hit for {cache_key}")
            return cached
        
        self._rate_limit()
        
        def _fetch():
            if start and end:
                df = yf.download(
                    ticker, start=start, end=end, interval=interval,
                    progress=self.config.show_progress,
                    auto_adjust=self.config.auto_adjust,
                    prepost=self.config.prepost,
                    actions=self.config.actions
                )
            else:
                df = yf.download(
                    ticker, period=period, interval=interval,
                    progress=self.config.show_progress,
                    auto_adjust=self.config.auto_adjust,
                    prepost=self.config.prepost,
                    actions=self.config.actions
                )
            
            if df.empty:
                raise TickerNotFoundError(ticker)
            
            prices = self._parse_dataframe(df, ticker)
            
            return HistoricData(
                ticker=ticker,
                period=period,
                interval=interval,
                data=prices,
                start_date=prices[0].date if prices else None,
                end_date=prices[-1].date if prices else None
            )
        
        result = self._retry_operation(_fetch)
        
        if result:
            self._set_in_cache(cache_key, result)
        
        return result
    
    def get_live_price(self, ticker: str) -> Optional[LivePrice]:
        """
        Get current live price for a ticker.
        
        Args:
            ticker: Stock/crypto ticker symbol
        
        Returns:
            LivePrice object or None if failed
        """
        self._rate_limit()
        
        def _fetch():
            stock = yf.Ticker(ticker)
            hist = stock.history(period="1d", interval="1m")
            
            if hist.empty:
                raise TickerNotFoundError(ticker)
            
            current_price = float(hist['Close'].iloc[-1])
            
            # Get additional info
            info = stock.info
            
            return LivePrice(
                ticker=ticker,
                price=current_price,
                timestamp=datetime.now(),
                change=info.get('regularMarketChange'),
                change_percent=info.get('regularMarketChangePercent'),
                volume=info.get('regularMarketVolume'),
                market_cap=info.get('marketCap')
            )
        
        return self._retry_operation(_fetch)

    def get_quote(self, ticker: str) -> Optional[Dict[str, Any]]:
        """
        Get detailed quote information for a ticker.

        Args:
            ticker: Stock/crypto ticker symbol

        Returns:
            Dictionary with quote data or None if failed
        """
        self._rate_limit()

        def _fetch():
            stock = yf.Ticker(ticker)
            info = stock.info or {}

            price = info.get('regularMarketPrice') or info.get('currentPrice')
            if price is None:
                hist = stock.history(period="1d", interval="1m")
                if hist.empty:
                    raise TickerNotFoundError(ticker)
                price = float(hist['Close'].iloc[-1])

            return {
                'symbol': ticker,
                'price': float(price),
                'bid': info.get('bid'),
                'ask': info.get('ask'),
                'change': info.get('regularMarketChange'),
                'change_percent': info.get('regularMarketChangePercent'),
                'volume': info.get('regularMarketVolume'),
                'market_cap': info.get('marketCap'),
                'pe_ratio': info.get('trailingPE'),
                'week_52_high': info.get('fiftyTwoWeekHigh'),
                'week_52_low': info.get('fiftyTwoWeekLow'),
                'timestamp': datetime.now()
            }

        return self._retry_operation(_fetch)
    
    def get_realtime_data(
        self,
        ticker: str,
        interval: str = "1m",
        period: str = "1d"
    ) -> Optional[HistoricData]:
        """
        Get realtime intraday data.
        
        Args:
            ticker: Stock/crypto ticker symbol
            interval: Data interval (1m, 2m, 5m, 15m, 30m)
            period: Data period (1d, 5d)
        
        Returns:
            HistoricData object with intraday data
        """
        return self.get_historic_data(ticker, period=period, interval=interval)
    
    def get_ticker_info(self, ticker: str) -> Optional[TickerInfo]:
        """
        Get detailed information about a ticker.
        
        Args:
            ticker: Stock/crypto ticker symbol
        
        Returns:
            TickerInfo object or None if failed
        """
        cache_key = f"info:{ticker}"
        cached = self._get_from_cache(cache_key)
        if cached:
            return cached
        
        self._rate_limit()
        
        def _fetch():
            stock = yf.Ticker(ticker)
            info = stock.info
            
            if not info or 'symbol' not in info:
                raise TickerNotFoundError(ticker)
            
            return TickerInfo(
                ticker=ticker,
                name=info.get('longName') or info.get('shortName', ticker),
                sector=info.get('sector'),
                industry=info.get('industry'),
                country=info.get('country'),
                currency=info.get('currency'),
                exchange=info.get('exchange'),
                market_cap=info.get('marketCap'),
                pe_ratio=info.get('trailingPE'),
                dividend_yield=info.get('dividendYield'),
                fifty_two_week_high=info.get('fiftyTwoWeekHigh'),
                fifty_two_week_low=info.get('fiftyTwoWeekLow')
            )
        
        result = self._retry_operation(_fetch)
        
        if result:
            self._set_in_cache(cache_key, result, ttl=3600)  # Cache for 1 hour
        
        return result
    
    def analyze_performance(
        self,
        tickers: List[str],
        period: str = "daily"
    ) -> List[PerformanceData]:
        """
        Analyze performance for multiple tickers.
        
        Args:
            tickers: List of ticker symbols
            period: Analysis period - 'daily', 'hourly', '5min', '15min', '30min'
        
        Returns:
            List of PerformanceData sorted by percent change (descending)
        """
        results = []
        
        # Determine time range based on period
        end_date = datetime.now()
        if period == "daily":
            start_date = end_date - timedelta(days=2)
            interval = "1d"
        elif period == "hourly":
            start_date = end_date - timedelta(hours=1)
            interval = "1m"
        elif period == "5min":
            start_date = end_date - timedelta(minutes=5)
            interval = "1m"
        elif period == "15min":
            start_date = end_date - timedelta(minutes=15)
            interval = "1m"
        elif period == "30min":
            start_date = end_date - timedelta(minutes=30)
            interval = "1m"
        else:
            start_date = end_date - timedelta(days=2)
            interval = "1d"
        
        for ticker in tickers:
            try:
                self._rate_limit()
                
                df = yf.download(
                    ticker,
                    start=start_date,
                    end=end_date,
                    interval=interval,
                    progress=False
                )
                
                if df.empty or len(df) < 2:
                    continue
                
                # Handle multi-level columns
                if isinstance(df.columns, pd.MultiIndex):
                    start_price = float(df['Close'][ticker].iloc[0])
                    current_price = float(df['Close'][ticker].iloc[-1])
                else:
                    start_price = float(df['Close'].iloc[0])
                    current_price = float(df['Close'].iloc[-1])
                
                percent_change = ((current_price - start_price) / start_price) * 100
                
                results.append(PerformanceData(
                    ticker=ticker,
                    period=period,
                    start_price=round(start_price, 2),
                    current_price=round(current_price, 2),
                    percent_change=round(percent_change, 2),
                    start_time=start_date,
                    end_time=end_date
                ))
                
            except Exception as e:
                if self.config.log_errors:
                    logger.warning(f"Error analyzing {ticker}: {e}")
                continue
        
        # Sort by percent change descending
        results.sort(key=lambda x: x.percent_change, reverse=True)
        return results
    
    def get_multiple_tickers(
        self,
        tickers: List[str],
        period: str = None,
        interval: str = None
    ) -> Dict[str, Optional[HistoricData]]:
        """
        Get historic data for multiple tickers.
        
        Args:
            tickers: List of ticker symbols
            period: Data period
            interval: Data interval
        
        Returns:
            Dictionary mapping ticker to HistoricData
        """
        results = {}
        for ticker in tickers:
            results[ticker] = self.get_historic_data(ticker, period=period, interval=interval)
        return results
    
    def clear_cache(self) -> None:
        """Clear all cached data."""
        if self._cache:
            self._cache.clear()
            logger.info("Cache cleared")
