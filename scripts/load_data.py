#!/usr/bin/env python3
"""
Historic Data Loader
Loads historic stock data from Yahoo Finance into PostgreSQL database.
"""

import sys
from pathlib import Path
import yfinance as yf
from datetime import datetime
import logging

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from app.config import settings
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.database.models import HistoricPrice, HistoricMetadata, Base

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class HistoricDataLoader:
    """Load historic data from Yahoo Finance into PostgreSQL."""

    def __init__(self):
        """Initialize database connection."""
        self.engine = create_engine(settings.DATABASE_URL)
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)

    def load_symbol(self, symbol: str, period: str = "max") -> int:
        """
        Load historic data for a single symbol.

        Returns:
            Number of records loaded
        """
        try:
            logger.info(f"Loading {symbol} (period: {period})...")

            # Fetch data from Yahoo Finance
            ticker = yf.Ticker(symbol)
            df = ticker.history(period=period)

            if df.empty:
                logger.warning(f"No data found for {symbol}")
                return 0

            # Prepare data
            db = self.SessionLocal()
            records_added = 0

            try:
                # Check for existing data to avoid duplicates
                existing_dates = set()
                existing = db.query(HistoricPrice).filter(
                    HistoricPrice.symbol == symbol
                ).all()
                for rec in existing:
                    existing_dates.add(rec.date)

                # Insert new records
                for date, row in df.iterrows():
                    if date not in existing_dates:
                        record = HistoricPrice(
                            symbol=symbol,
                            date=date,
                            open=float(row['Open']),
                            high=float(row['High']),
                            low=float(row['Low']),
                            close=float(row['Close']),
                            volume=int(row['Volume']) if row['Volume'] > 0 else None,
                            adj_close=float(row['Adj Close']) if 'Adj Close' in row else None
                        )
                        db.add(record)
                        records_added += 1

                # Update metadata
                metadata = db.query(HistoricMetadata).filter(
                    HistoricMetadata.symbol == symbol
                ).first()

                if not metadata:
                    metadata = HistoricMetadata(symbol=symbol)
                    db.add(metadata)

                metadata.last_updated = datetime.utcnow()
                metadata.data_points_count = len(df)
                metadata.first_date = df.index.min()
                metadata.last_date = df.index.max()

                db.commit()
                logger.info(f"✅ {symbol}: {records_added} new records, total: {len(df)}")
                return records_added

            except Exception as e:
                logger.error(f"Error loading {symbol}: {e}")
                db.rollback()
                return 0
            finally:
                db.close()

        except Exception as e:
            logger.error(f"Failed to fetch {symbol}: {e}")
            return 0

    def load_symbols_from_file(self, file_path: str, period: str = "max") -> dict:
        """
        Load symbols from a file (one symbol per line).

        Returns:
            Dictionary with statistics
        """
        symbols = []
        try:
            with open(file_path, 'r') as f:
                symbols = [line.strip() for line in f if line.strip()]
        except FileNotFoundError:
            logger.error(f"File not found: {file_path}")
            return {"error": "File not found"}

        return self.load_symbols_batch(symbols, period)

    def load_symbols_batch(self, symbols: list, period: str = "max") -> dict:
        """Load a batch of symbols."""
        stats = {
            'total': len(symbols),
            'success': 0,
            'failed': 0,
            'total_records': 0
        }

        logger.info(f"\n{'='*70}")
        logger.info(f"📊 Loading {len(symbols)} symbols...")
        logger.info(f"{'='*70}\n")

        for i, symbol in enumerate(symbols, 1):
            records = self.load_symbol(symbol, period)
            stats['total_records'] += records

            if records > 0:
                stats['success'] += 1
            else:
                stats['failed'] += 1

            if i % 10 == 0:
                logger.info(f"Progress: {i}/{len(symbols)} ({(i/len(symbols)*100):.1f}%)")

        logger.info(f"\n{'='*70}")
        logger.info(f"✅ Load Complete!")
        logger.info(f"   Total Symbols: {stats['total']}")
        logger.info(f"   Success: {stats['success']}")
        logger.info(f"   Failed: {stats['failed']}")
        logger.info(f"   Total Records: {stats['total_records']:,}")
        logger.info(f"{'='*70}\n")

        return stats


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Load historic stock data")
    parser.add_argument("--symbols", nargs="+", help="Symbols to load (e.g., AAPL MSFT)")
    parser.add_argument("--file", help="File with symbols (one per line)")
    parser.add_argument("--period", default="max", help="Period (1mo, 3mo, 6mo, 1y, 5y, max)")
    parser.add_argument("--test", action="store_true", help="Test with 5 symbols")

    args = parser.parse_args()

    loader = HistoricDataLoader()

    if args.test:
        test_symbols = ["AAPL", "MSFT", "GOOGL", "TSLA", "AMZN"]
        logger.info(f"Testing with {test_symbols}...")
        loader.load_symbols_batch(test_symbols, args.period)

    elif args.symbols:
        loader.load_symbols_batch(args.symbols, args.period)

    elif args.file:
        loader.load_symbols_from_file(args.file, args.period)

    else:
        print("Usage:")
        print("  python load_historic.py --test")
        print("  python load_historic.py --symbols AAPL MSFT GOOGL")
        print("  python load_historic.py --file symbols.txt")
        print("\nOptions:")
        print("  --period    : Time period (max, 5y, 1y, etc.) - default: max")

