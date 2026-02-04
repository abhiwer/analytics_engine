"""
Repository layer for Historic Data.
Handles all database operations for historic price data.
"""

from datetime import datetime, timedelta
from typing import List, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import and_, desc
from app.database.models import HistoricPrice, HistoricMetadata


class HistoricRepository:
    """Repository for historic price data operations."""

    def __init__(self, db: Session):
        """Initialize with database session."""
        self.db = db

    def create_historic_price(self,
                             symbol: str,
                             date: datetime,
                             open_price: float,
                             high: float,
                             low: float,
                             close: float,
                             volume: int = None,
                             adj_close: float = None) -> HistoricPrice:
        """Create a new historic price record."""
        price = HistoricPrice(
            symbol=symbol,
            date=date,
            open=open_price,
            high=high,
            low=low,
            close=close,
            volume=volume,
            adj_close=adj_close or close
        )
        self.db.add(price)
        self.db.commit()
        self.db.refresh(price)
        return price

    def get_price_by_symbol_and_date(self,
                                     symbol: str,
                                     date: datetime) -> Optional[HistoricPrice]:
        """Get historic price for a symbol on a specific date."""
        return self.db.query(HistoricPrice).filter(
            and_(
                HistoricPrice.symbol == symbol,
                HistoricPrice.date == date
            )
        ).first()

    def get_prices_for_symbol(self,
                              symbol: str,
                              start_date: Optional[datetime] = None,
                              end_date: Optional[datetime] = None,
                              limit: int = 100,
                              offset: int = 0) -> Tuple[List[HistoricPrice], int]:
        """Get historic prices for a symbol within date range."""
        query = self.db.query(HistoricPrice).filter(
            HistoricPrice.symbol == symbol
        )

        if start_date:
            query = query.filter(HistoricPrice.date >= start_date)
        if end_date:
            query = query.filter(HistoricPrice.date <= end_date)

        # Get total count before pagination
        total = query.count()

        # Apply pagination and sorting
        prices = query.order_by(HistoricPrice.date).limit(limit).offset(offset).all()

        return prices, total

    def get_latest_price_for_symbol(self, symbol: str) -> Optional[HistoricPrice]:
        """Get the most recent price for a symbol."""
        return self.db.query(HistoricPrice).filter(
            HistoricPrice.symbol == symbol
        ).order_by(desc(HistoricPrice.date)).first()

    def get_all_symbols(self) -> List[str]:
        """Get list of all symbols in database."""
        results = self.db.query(HistoricPrice.symbol).distinct().all()
        return [r[0] for r in results]

    def check_symbol_exists(self, symbol: str) -> bool:
        """Check if a symbol exists in database."""
        return self.db.query(HistoricPrice).filter(
            HistoricPrice.symbol == symbol
        ).first() is not None

    def check_duplicate_exists(self, symbol: str, date: datetime) -> bool:
        """Check if a price record already exists for symbol and date."""
        return self.get_price_by_symbol_and_date(symbol, date) is not None

    def bulk_create_prices(self, prices: List[dict]) -> int:
        """Bulk insert price records (optimized for performance)."""
        if not prices:
            return 0

        # Convert dict to HistoricPrice objects
        price_objects = [
            HistoricPrice(**price) for price in prices
        ]

        self.db.bulk_save_objects(price_objects)
        self.db.commit()

        return len(price_objects)

    def delete_prices_for_symbol(self, symbol: str) -> int:
        """Delete all price records for a symbol."""
        count = self.db.query(HistoricPrice).filter(
            HistoricPrice.symbol == symbol
        ).delete()
        self.db.commit()
        return count

    def update_historic_metadata(self, symbol: str) -> HistoricMetadata:
        """Update metadata for a symbol based on current data."""
        # Get data stats
        prices = self.db.query(HistoricPrice).filter(
            HistoricPrice.symbol == symbol
        ).all()

        if not prices:
            return None

        # Calculate stats
        dates = [p.date for p in prices]
        first_date = min(dates)
        last_date = max(dates)
        count = len(prices)

        # Update or create metadata
        metadata = self.db.query(HistoricMetadata).filter(
            HistoricMetadata.symbol == symbol
        ).first()

        if metadata:
            metadata.last_updated = datetime.utcnow()
            metadata.data_points_count = count
            metadata.first_date = first_date
            metadata.last_date = last_date
        else:
            metadata = HistoricMetadata(
                symbol=symbol,
                last_updated=datetime.utcnow(),
                data_points_count=count,
                first_date=first_date,
                last_date=last_date
            )
            self.db.add(metadata)

        self.db.commit()
        self.db.refresh(metadata)
        return metadata

    def get_symbol_date_range(self, symbol: str) -> Optional[Tuple[datetime, datetime]]:
        """Get first and last date available for a symbol."""
        result = self.db.query(
            HistoricPrice.date
        ).filter(
            HistoricPrice.symbol == symbol
        ).order_by(
            HistoricPrice.date.asc(), HistoricPrice.date.desc()
        ).all()

        if not result:
            return None

        dates = [r[0] for r in result]
        return (min(dates), max(dates))

    def get_symbol_stats(self, symbol: str) -> dict:
        """Get statistics for a symbol."""
        metadata = self.db.query(HistoricMetadata).filter(
            HistoricMetadata.symbol == symbol
        ).first()

        if not metadata:
            return None

        return {
            "symbol": symbol,
            "data_points_count": metadata.data_points_count,
            "first_date": metadata.first_date,
            "last_date": metadata.last_date,
            "last_updated": metadata.last_updated,
            "days_of_data": (metadata.last_date - metadata.first_date).days if metadata.last_date and metadata.first_date else 0
        }

