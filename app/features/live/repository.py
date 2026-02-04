"""
Repository layer for Live Data.
Handles all database operations for real-time price data.
"""

from datetime import datetime, timedelta
from typing import List, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import desc, and_

from app.database.models import LivePrice, LiveSnapshot, LiveError


class LiveRepository:
    """Repository for live price data operations."""

    def __init__(self, db: Session):
        """Initialize with database session."""
        self.db = db

    def update_or_create_live_price(self,
                                   symbol: str,
                                   price: float,
                                   bid: Optional[float] = None,
                                   ask: Optional[float] = None,
                                   volume: Optional[int] = None,
                                   change: Optional[float] = None,
                                   change_percent: Optional[float] = None,
                                   market_cap: Optional[float] = None,
                                   pe_ratio: Optional[float] = None) -> LivePrice:
        """Create or update live price record."""
        live_price = self.db.query(LivePrice).filter(
            LivePrice.symbol == symbol
        ).first()

        if live_price:
            live_price.price = price
            live_price.bid = bid
            live_price.ask = ask
            live_price.volume = volume
            live_price.change = change
            live_price.change_percent = change_percent
            live_price.market_cap = market_cap
            live_price.pe_ratio = pe_ratio
            live_price.timestamp = datetime.utcnow()
            live_price.updated_at = datetime.utcnow()
        else:
            live_price = LivePrice(
                symbol=symbol,
                price=price,
                bid=bid,
                ask=ask,
                volume=volume,
                change=change,
                change_percent=change_percent,
                market_cap=market_cap,
                pe_ratio=pe_ratio,
                timestamp=datetime.utcnow()
            )
            self.db.add(live_price)

        self.db.commit()
        self.db.refresh(live_price)
        return live_price

    def get_live_price(self, symbol: str) -> Optional[LivePrice]:
        """Get current live price for a symbol."""
        return self.db.query(LivePrice).filter(
            LivePrice.symbol == symbol
        ).first()

    def get_multiple_live_prices(self, symbols: List[str]) -> List[LivePrice]:
        """Get live prices for multiple symbols."""
        return self.db.query(LivePrice).filter(
            LivePrice.symbol.in_(symbols)
        ).all()

    def save_snapshot(self,
                     symbol: str,
                     price: float,
                     open_price: Optional[float] = None,
                     high: Optional[float] = None,
                     low: Optional[float] = None,
                     volume: Optional[int] = None) -> LiveSnapshot:
        """Save a price snapshot for historical tracking."""
        snapshot = LiveSnapshot(
            symbol=symbol,
            price=price,
            open=open_price,
            high=high,
            low=low,
            volume=volume,
            timestamp=datetime.utcnow()
        )
        self.db.add(snapshot)
        self.db.commit()
        self.db.refresh(snapshot)
        return snapshot

    def get_snapshots_for_symbol(self,
                                symbol: str,
                                hours: int = 24,
                                limit: int = 100) -> List[LiveSnapshot]:
        """Get snapshots for a symbol from last N hours."""
        time_threshold = datetime.utcnow() - timedelta(hours=hours)
        return self.db.query(LiveSnapshot).filter(
            and_(
                LiveSnapshot.symbol == symbol,
                LiveSnapshot.timestamp >= time_threshold
            )
        ).order_by(desc(LiveSnapshot.timestamp)).limit(limit).all()

    def cleanup_old_snapshots(self, days: int = 30) -> int:
        """Delete snapshots older than N days."""
        time_threshold = datetime.utcnow() - timedelta(days=days)
        count = self.db.query(LiveSnapshot).filter(
            LiveSnapshot.timestamp < time_threshold
        ).delete()
        self.db.commit()
        return count

    def log_error(self,
                 symbol: str,
                 error_type: str,
                 error_message: Optional[str] = None) -> LiveError:
        """Log an error in live data fetching."""
        error = LiveError(
            symbol=symbol,
            error_type=error_type,
            error_message=error_message,
            timestamp=datetime.utcnow()
        )
        self.db.add(error)
        self.db.commit()
        self.db.refresh(error)
        return error

    def get_recent_errors(self, symbol: str, hours: int = 1) -> List[LiveError]:
        """Get recent errors for a symbol."""
        time_threshold = datetime.utcnow() - timedelta(hours=hours)
        return self.db.query(LiveError).filter(
            and_(
                LiveError.symbol == symbol,
                LiveError.timestamp >= time_threshold
            )
        ).order_by(desc(LiveError.timestamp)).all()

    def get_all_symbols_with_prices(self) -> List[Tuple[str, float]]:
        """Get all symbols with their latest prices."""
        results = self.db.query(LivePrice.symbol, LivePrice.price).all()
        return results

    def get_data_freshness(self) -> dict:
        """Get freshness status of all symbols."""
        prices = self.db.query(LivePrice).all()
        now = datetime.utcnow()

        freshness = {}
        for price in prices:
            age_seconds = (now - price.updated_at).total_seconds()
            freshness[price.symbol] = {
                'last_update': price.updated_at,
                'age_seconds': int(age_seconds),
                'is_stale': age_seconds > 300  # 5 minutes
            }

        return freshness

