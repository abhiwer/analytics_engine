"""
Live Data Service (New Architecture)

Uses single live_prices table with 7-day rolling window.
"""
import csv
from typing import Tuple, List, Dict, Any
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import pandas as pd

from app.config import settings
from app.database import LivePricesManager, SymbolMetadataManager

# Import the yfinance_api module
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))
from yfinance_api import YFinanceClient, YFinanceConfig

# Create a configured client instance
_yf_config = YFinanceConfig(
    cache_enabled=False,
    show_progress=False,
    max_retries=3,
    raise_on_error=False
)
_yf_client = YFinanceClient(config=_yf_config)


class LiveServiceV2:
    """
    Service class for live stock data using single live_prices table.
    
    Architecture:
    - Single table 'live_prices' holds all minute-level data
    - Data is kept for 7 days rolling window
    - Older data is archived to per-symbol historic tables via cron job
    """
    
    @staticmethod
    def get_live_data(symbol: str, limit: int = 10) -> Tuple[List[str], List[float]]:
        """
        Fetch the latest N records for a symbol from live_prices.
        
        Args:
            symbol: Stock symbol (e.g., 'AAPL')
            limit: Number of records to fetch
            
        Returns:
            Tuple of (dates, close_prices)
        """
        data = LivePricesManager.get_live_data(symbol, limit=limit)
        
        if not data:
            return [], []
        
        dates = []
        close = []
        for row in reversed(data):  # Oldest first for charting
            date_val = row['date']
            if isinstance(date_val, datetime):
                date_val = date_val.strftime('%Y-%m-%d %H:%M:%S')
            dates.append(str(date_val))
            close.append(float(row['close']))
        
        return dates, close
    
    @staticmethod
    def get_realtime_price(symbol: str) -> Tuple[List[str], List[float]]:
        """
        Get the last 10 data points directly from yfinance API.
        
        Use this for real-time display without DB latency.
        """
        try:
            data = _yf_client.get_realtime_data(symbol, interval="1m", period="1d")
            if not data or not data.data:
                return [], []
            
            prices = data.data[-10:]
            dates = [
                p.date.strftime('%Y-%m-%d %H:%M:%S') if isinstance(p.date, datetime) else str(p.date)
                for p in prices
            ]
            close = [p.close for p in prices]
            return dates, close
            
        except Exception as e:
            print(f"Error fetching realtime data for {symbol}: {e}")
            return [], []
    
    @staticmethod
    def fetch_and_store(symbol: str) -> Dict[str, Any]:
        """
        Fetch live data from yfinance and store in live_prices table.
        
        Args:
            symbol: Stock symbol
            
        Returns:
            Dict with status and details
        """
        try:
            # Fetch minute data for today
            data = _yf_client.get_realtime_data(symbol, interval="1m", period="1d")
            
            if not data or not data.data:
                return {
                    'status': 'error',
                    'symbol': symbol,
                    'message': 'No data returned from yfinance'
                }
            
            # Convert to list of dicts for insertion
            data_list = [{
                'date': p.date,
                'open': p.open,
                'high': p.high,
                'low': p.low,
                'close': p.close,
                'volume': p.volume
            } for p in data.data]
            
            # Insert into live_prices table
            inserted = LivePricesManager.insert_live_data(symbol, data_list)
            
            return {
                'status': 'success',
                'symbol': symbol,
                'rows_inserted': inserted,
                'total_rows': len(data_list)
            }
            
        except Exception as e:
            return {
                'status': 'error',
                'symbol': symbol,
                'message': str(e)
            }
    
    @classmethod
    def update_multiple(cls, symbols: List[str], max_workers: int = 5) -> Dict[str, Any]:
        """
        Update live data for multiple symbols in parallel.
        
        Args:
            symbols: List of stock symbols
            max_workers: Number of parallel workers
            
        Returns:
            Summary of results
        """
        results = {
            'total': len(symbols),
            'success': 0,
            'failed': 0,
            'details': []
        }
        
        def update_single(symbol):
            return cls.fetch_and_store(symbol)
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            for result in executor.map(update_single, symbols):
                results['details'].append(result)
                if result['status'] == 'success':
                    results['success'] += 1
                else:
                    results['failed'] += 1
        
        return results
    
    @classmethod
    def update_by_category(cls, category: str = None, max_workers: int = 5) -> Dict[str, Any]:
        """
        Update live data for all symbols in a market cap category.
        
        Args:
            category: Market cap category (mega, large, mid, small, micro)
            max_workers: Number of parallel workers
        """
        symbols = SymbolMetadataManager.get_symbols_by_filter(market_cap_category=category)
        
        if not symbols:
            return {
                'status': 'error',
                'message': f'No symbols found for category: {category}'
            }
        
        return cls.update_multiple(symbols, max_workers)
    
    @staticmethod
    def get_stats() -> Dict[str, Any]:
        """Get live_prices table statistics."""
        return {
            'total_rows': LivePricesManager.get_live_data_count(),
            'distinct_symbols': len(LivePricesManager.get_distinct_symbols()),
            'symbols': LivePricesManager.get_distinct_symbols()
        }
    
    @staticmethod
    def cleanup_old_data(days_to_keep: int = 7) -> int:
        """
        Delete data older than specified days.
        
        Note: Use the archive_cron.py script instead to archive before deleting.
        """
        return LivePricesManager.cleanup_old_data(days_to_keep)


# Backward compatible alias
LiveService = LiveServiceV2
