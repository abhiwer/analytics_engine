"""
Service layer for Historic Data.
Contains business logic for fetching, validating, and storing historic data.
"""

import logging
from datetime import datetime, timedelta
from typing import List, Optional, Tuple, Dict
from decimal import Decimal
from sqlalchemy.orm import Session

from yfinance_api import YFinanceClient
from app.features.historic.repository import HistoricRepository
from app.database import HistoricDataManager
from app.core.symbols import to_db_symbol, to_yahoo_symbol

logger = logging.getLogger(__name__)


class HistoricDataService:
    """Service for historic data operations."""

    def __init__(self, db: Session):
        """Initialize service with database session and YFinance client."""
        self.db = db
        self.repo = HistoricRepository(db)
        self.yfinance_client = YFinanceClient()

    @staticmethod
    def _to_db_symbol(symbol: str) -> str:
        """Normalize symbol for database storage."""
        return to_db_symbol(symbol)

    @staticmethod
    def _to_yahoo_symbol(symbol: str) -> str:
        """Normalize symbol for Yahoo Finance queries."""
        return to_yahoo_symbol(symbol)

    def validate_ohlc(self, open_price: float, high: float, low: float, close: float) -> bool:
        """
        Validate OHLC prices maintain logical order.
        High should be >= all others, Low should be <= all others.
        """
        try:
            high_val = float(high)
            low_val = float(low)
            open_val = float(open_price)
            close_val = float(close)

            # High should be >= all prices
            if high_val < max(open_val, close_val):
                logger.warning(f"Invalid OHLC: High({high}) < Open({open_val}) or Close({close_val})")
                return False

            # Low should be <= all prices
            if low_val > min(open_val, close_val):
                logger.warning(f"Invalid OHLC: Low({low}) > Open({open_val}) or Close({close_val})")
                return False

            # Open and Close should be within High-Low range
            if open_val > high_val or open_val < low_val:
                logger.warning(f"Invalid OHLC: Open({open_val}) outside High-Low range")
                return False

            if close_val > high_val or close_val < low_val:
                logger.warning(f"Invalid OHLC: Close({close_val}) outside High-Low range")
                return False

            return True

        except (TypeError, ValueError) as e:
            logger.error(f"Error validating OHLC: {e}")
            return False

    def validate_volume(self, volume: int) -> bool:
        """Validate volume is non-negative."""
        if volume is None:
            return True
        return volume >= 0

    def validate_historic_data(self, data: dict) -> bool:
        """Validate a historic data record."""
        required_fields = ['symbol', 'date', 'open', 'high', 'low', 'close']

        # Check required fields
        if not all(field in data for field in required_fields):
            logger.warning(f"Missing required fields in data: {data}")
            return False

        # Validate OHLC
        if not self.validate_ohlc(data['open'], data['high'], data['low'], data['close']):
            return False

        # Validate volume if present
        if 'volume' in data and not self.validate_volume(data['volume']):
            return False

        return True

    def fetch_historic_data(self,
                           symbol: str,
                           period: str = "max") -> Tuple[List[dict], List[str]]:
        """
        Fetch historic data from Yahoo Finance.

        Args:
            symbol: Stock/crypto symbol (e.g., 'AAPL', 'BTC-USD')
            period: Time period ('max', '1y', '6mo', etc.)

        Returns:
            Tuple of (data_list, errors_list)
        """
        db_symbol = self._to_db_symbol(symbol)
        yahoo_symbol = self._to_yahoo_symbol(symbol)
        logger.info(f"Fetching historic data for {db_symbol} (period: {period})")

        errors = []
        data = []

        try:
            # Fetch from Yahoo Finance
            historic_data = self.yfinance_client.get_historic_data(yahoo_symbol, period=period)

            if historic_data is None or historic_data.empty:
                logger.warning(f"No data returned for {db_symbol}")
                errors.append(f"No data available for symbol {db_symbol}")
                return data, errors

            # Process data
            for date, row in historic_data.iterrows():
                try:
                    price_record = {
                        'symbol': db_symbol,
                        'date': date,
                        'open': float(row['Open']),
                        'high': float(row['High']),
                        'low': float(row['Low']),
                        'close': float(row['Close']),
                        'volume': int(row.get('Volume', 0)),
                        'adj_close': float(row.get('Adj Close', row['Close']))
                    }

                    # Validate before adding
                    if self.validate_historic_data(price_record):
                        data.append(price_record)
                    else:
                        errors.append(f"Invalid OHLC for {db_symbol} on {date}")

                except (ValueError, TypeError) as e:
                    logger.error(f"Error processing data for {db_symbol} on {date}: {e}")
                    errors.append(f"Data processing error for {date}: {str(e)}")

            logger.info(f"Successfully processed {len(data)} records for {db_symbol}")

        except Exception as e:
            logger.error(f"Error fetching historic data for {db_symbol}: {e}")
            errors.append(f"Failed to fetch data: {str(e)}")

        return data, errors

    def store_historic_data(self, symbol: str, data: List[dict]) -> Tuple[int, List[str]]:
        """
        Store historic data in database.
        Handles deduplication and updates.

        Returns:
            Tuple of (records_stored, errors)
        """
        db_symbol = self._to_db_symbol(symbol)
        logger.info(f"Storing {len(data)} records for {db_symbol}")

        errors = []
        stored_count = 0
        updated_count = 0

        try:
            for record in data:
                try:
                    # Check for duplicate
                    existing = self.repo.get_price_by_symbol_and_date(
                        db_symbol,
                        record['date']
                    )

                    if existing:
                        # Update existing record
                        existing.open = record['open']
                        existing.high = record['high']
                        existing.low = record['low']
                        existing.close = record['close']
                        existing.volume = record.get('volume')
                        existing.adj_close = record.get('adj_close')
                        existing.updated_at = datetime.utcnow()
                        updated_count += 1
                    else:
                        # Create new record
                        record['symbol'] = db_symbol
                        self.repo.create_historic_price(**record)
                        stored_count += 1

                except Exception as e:
                    logger.error(f"Error storing record for {db_symbol}: {e}")
                    errors.append(f"Storage error: {str(e)}")

            # Update metadata
            self.repo.update_historic_metadata(db_symbol)

            logger.info(f"Stored {stored_count} new, updated {updated_count} records for {db_symbol}")

        except Exception as e:
            logger.error(f"Error in store_historic_data: {e}")
            errors.append(f"Transaction error: {str(e)}")
            self.db.rollback()

        return stored_count, errors

    def fetch_and_store_historic_data(self, symbol: str, period: str = "max") -> dict:
        """
        Fetch and store historic data in one operation.

        Returns:
            Dictionary with operation results
        """
        db_symbol = self._to_db_symbol(symbol)
        logger.info(f"Starting fetch and store for {db_symbol}")

        result = {
            'symbol': db_symbol,
            'fetched': 0,
            'stored': 0,
            'updated': 0,
            'errors': []
        }

        # Fetch data
        data, fetch_errors = self.fetch_historic_data(db_symbol, period)
        result['fetched'] = len(data)
        result['errors'].extend(fetch_errors)

        if data:
            # Store data
            stored, store_errors = self.store_historic_data(db_symbol, data)
            result['stored'] = stored
            result['errors'].extend(store_errors)

        return result

    def get_symbol_data(self,
                       symbol: str,
                       start_date: Optional[datetime] = None,
                       end_date: Optional[datetime] = None,
                       limit: int = 100,
                       offset: int = 0) -> dict:
        """
        Get historic data for a symbol with pagination.

        Returns:
            Dictionary with data and metadata
        """
        db_symbol = self._to_db_symbol(symbol)
        prices, total = self.repo.get_prices_for_symbol(
            db_symbol,
            start_date,
            end_date,
            limit,
            offset
        )

        if total == 0:
            all_rows = HistoricDataManager.get_historic_data(db_symbol)
            total = len(all_rows)
            if offset:
                rows = all_rows[offset:offset + limit]
            else:
                rows = all_rows[:limit]

            return {
                'symbol': db_symbol,
                'data': [
                    {
                        'date': row['date'],
                        'open': float(row['open']),
                        'high': float(row['high']),
                        'low': float(row['low']),
                        'close': float(row['close']),
                        'volume': row.get('volume'),
                        'adj_close': None
                    }
                    for row in rows
                ],
                'pagination': {
                    'limit': limit,
                    'offset': offset,
                    'total': total,
                    'has_next': (offset + limit) < total
                }
            }

        return {
            'symbol': db_symbol,
            'data': [
                {
                    'date': p.date,
                    'open': float(p.open),
                    'high': float(p.high),
                    'low': float(p.low),
                    'close': float(p.close),
                    'volume': p.volume,
                    'adj_close': float(p.adj_close) if p.adj_close else None
                }
                for p in prices
            ],
            'pagination': {
                'limit': limit,
                'offset': offset,
                'total': total,
                'has_next': (offset + limit) < total
            }
        }

    def get_all_symbols(self) -> List[str]:
        """Get list of all symbols in database."""
        return self.repo.get_all_symbols()

    def get_symbol_stats(self, symbol: str) -> Optional[dict]:
        """Get statistics for a symbol."""
        db_symbol = self._to_db_symbol(symbol)
        return self.repo.get_symbol_stats(db_symbol)
