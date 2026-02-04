"""
Historic Data Service (New Architecture)

Uses per-symbol tables for historic data storage.
"""
import csv
from typing import Tuple, List, Optional, Dict, Any
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import pandas as pd

from app.config import settings
from app.database import HistoricDataManager, TableManager, SymbolMetadataManager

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


class HistoricServiceV2:
    """
    Service class for historic stock data using per-symbol tables.
    
    Architecture:
    - Each symbol has its own table: hist_aapl, hist_msft, etc.
    - Tables are created dynamically when data is first inserted
    - Uses daily OHLCV data
    """
    
    @staticmethod
    def get_historic_data(symbol: str, limit: int = 10) -> Tuple[List[str], List[float]]:
        """
        Fetch the latest N records for a symbol.
        
        Args:
            symbol: Stock symbol (e.g., 'AAPL')
            limit: Number of records to fetch
            
        Returns:
            Tuple of (dates, close_prices)
        """
        data = HistoricDataManager.get_historic_data(symbol, limit=limit)
        
        if not data:
            return [], []
        
        dates = []
        close = []
        for row in reversed(data):  # Oldest first for charting
            date_val = row['date']
            if isinstance(date_val, datetime):
                date_val = date_val.strftime('%Y-%m-%d')
            elif hasattr(date_val, 'strftime'):
                date_val = date_val.strftime('%Y-%m-%d')
            dates.append(str(date_val))
            close.append(float(row['close']))
        
        return dates, close
    
    @staticmethod
    def get_full_history(symbol: str) -> List[Dict[str, Any]]:
        """Get all historic data for a symbol."""
        return HistoricDataManager.get_historic_data(symbol)
    
    @staticmethod
    def get_date_range(symbol: str) -> Optional[Dict[str, Any]]:
        """Get the date range and row count for a symbol."""
        return HistoricDataManager.get_date_range(symbol)
    
    @staticmethod
    def fetch_and_store(symbol: str, period: str = "max") -> Dict[str, Any]:
        """
        Fetch historic data from yfinance and store in database.
        
        Args:
            symbol: Stock symbol
            period: Time period (1mo, 3mo, 6mo, 1y, 2y, 5y, 10y, max)
            
        Returns:
            Dict with status and details
        """
        try:
            # Fetch data using yfinance_api
            historic_data = _yf_client.get_historic_data(symbol, period=period)
            
            if not historic_data or not historic_data.data:
                return {
                    'status': 'error',
                    'symbol': symbol,
                    'message': 'No data returned from yfinance'
                }
            
            # Convert to list of dicts for insertion
            data_list = [{
                'date': p.date.date() if isinstance(p.date, datetime) else p.date,
                'open': p.open,
                'high': p.high,
                'low': p.low,
                'close': p.close,
                'volume': p.volume
            } for p in historic_data.data]
            
            # Insert into per-symbol table
            inserted = HistoricDataManager.insert_historic_data(symbol, data_list)
            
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
    
    @staticmethod
    def update_symbol(symbol: str) -> Dict[str, Any]:
        """
        Update historic data for a symbol (fetch only new data).
        
        Gets the last date in DB and fetches data from that date onwards.
        """
        try:
            # Get current date range
            date_info = HistoricDataManager.get_date_range(symbol)
            
            if date_info and date_info['end_date']:
                # Fetch recent data (1mo should cover any gaps)
                result = HistoricServiceV2.fetch_and_store(symbol, period="1mo")
            else:
                # No existing data, fetch all
                result = HistoricServiceV2.fetch_and_store(symbol, period="max")
            
            return result
            
        except Exception as e:
            return {
                'status': 'error',
                'symbol': symbol,
                'message': str(e)
            }
    
    @classmethod
    def update_multiple(cls, symbols: List[str], max_workers: int = 5) -> Dict[str, Any]:
        """
        Update historic data for multiple symbols in parallel.
        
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
            return cls.update_symbol(symbol)
        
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
        Update all symbols in a market cap category.
        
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
    def get_all_historic_tables() -> List[str]:
        """Get list of all historic tables."""
        return TableManager.get_all_historic_tables()
    
    @staticmethod
    def delete_symbol_history(symbol: str) -> bool:
        """Delete all historic data for a symbol."""
        return TableManager.drop_historic_table(symbol)


# Backward compatible alias
HistoricService = HistoricServiceV2
