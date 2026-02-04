#!/usr/bin/env python3
"""
Consolidation Script: Migrate per-symbol historic tables to centralized structure.

This script reads from the ~5,500 per-symbol hist_* tables and consolidates
all data into the new centralized historic_prices table.
"""

import sys
from pathlib import Path
import logging

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from app.config import settings
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from app.database.models import HistoricPrice, HistoricMetadata

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class HistoricDataMigration:
    """Migrate historic data from per-symbol tables to centralized structure."""

    def __init__(self):
        """Initialize database connection."""
        self.engine = create_engine(settings.DATABASE_URL)
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)

    def get_all_hist_tables(self) -> list:
        """Get all hist_* tables from the database."""
        conn = self.engine.connect()
        result = conn.execute(text("""
            SELECT tablename FROM pg_tables 
            WHERE schemaname = 'public' 
            AND tablename LIKE 'hist_%'
            ORDER BY tablename
        """))
        tables = [row[0] for row in result.fetchall()]
        conn.close()
        return tables

    def migrate_single_table(self, table_name: str, dry_run: bool = False) -> int:
        """
        Migrate data from a single hist_* table to historic_prices.

        Returns:
            Number of records migrated
        """
        symbol = table_name.replace("hist_", "").upper()

        try:
            conn = self.engine.connect()

            # Get column info for the source table
            result = conn.execute(text(f"SELECT column_name FROM information_schema.columns WHERE table_name = '{table_name}'"))
            columns = [row[0] for row in result.fetchall()]

            # Build SELECT query based on available columns
            # hist_* tables have different structures, so we need to be flexible
            query = f"""
                SELECT * FROM "{table_name}" 
                LIMIT 1000000
            """

            result = conn.execute(text(query))
            rows = result.fetchall()

            if not dry_run and rows:
                db = self.SessionLocal()

                # Map source columns to HistoricPrice columns
                # Typically: date, open, high, low, close, volume, adj_close
                for row in rows:
                    row_dict = dict(row._mapping) if hasattr(row, '_mapping') else dict(zip(columns, row))

                    record = HistoricPrice(
                        symbol=symbol,
                        date=row_dict.get('date'),
                        open=float(row_dict.get('open', 0)) if row_dict.get('open') else None,
                        high=float(row_dict.get('high', 0)) if row_dict.get('high') else None,
                        low=float(row_dict.get('low', 0)) if row_dict.get('low') else None,
                        close=float(row_dict.get('close', 0)) if row_dict.get('close') else None,
                        volume=int(row_dict.get('volume', 0)) if row_dict.get('volume') else None,
                        adj_close=float(row_dict.get('adj_close', 0)) if row_dict.get('adj_close') else None
                    )
                    db.add(record)

                db.commit()
                db.close()

            conn.close()
            return len(rows)

        except Exception as e:
            logger.error(f"Error migrating {table_name}: {e}")
            return 0

    def migrate_all(self, dry_run: bool = False, limit: int = None) -> dict:
        """
        Migrate all historic data from per-symbol tables.

        Args:
            dry_run: If True, only count records without inserting
            limit: Maximum number of tables to process (for testing)

        Returns:
            Migration statistics
        """
        tables = self.get_all_hist_tables()

        if limit:
            tables = tables[:limit]

        stats = {
            'total_tables': len(tables),
            'migrated_tables': 0,
            'failed_tables': 0,
            'total_records': 0,
            'mode': 'dry-run' if dry_run else 'migrate'
        }

        logger.info(f"\n{'='*70}")
        logger.info(f"🔄 HISTORIC DATA MIGRATION")
        logger.info(f"{'='*70}")
        logger.info(f"Mode: {stats['mode'].upper()}")
        logger.info(f"Total tables to process: {len(tables)}")
        logger.info(f"{'='*70}\n")

        for i, table in enumerate(tables, 1):
            count = self.migrate_single_table(table, dry_run=dry_run)

            if count > 0:
                stats['migrated_tables'] += 1
                stats['total_records'] += count
                logger.info(f"[{i:4}/{len(tables)}] {table:30} ✅ {count:6,} records")
            else:
                stats['failed_tables'] += 1
                logger.warning(f"[{i:4}/{len(tables)}] {table:30} ⚠️  No data")

            # Progress indicator every 50 tables
            if i % 50 == 0:
                logger.info(f"Progress: {i}/{len(tables)} ({(i/len(tables)*100):.1f}%)")

        logger.info(f"\n{'='*70}")
        logger.info(f"✅ MIGRATION COMPLETE!")
        logger.info(f"   Tables processed: {stats['migrated_tables']}")
        logger.info(f"   Tables with no data: {stats['failed_tables']}")
        logger.info(f"   Total records migrated: {stats['total_records']:,}")
        logger.info(f"   Mode: {stats['mode']}")
        logger.info(f"{'='*70}\n")

        return stats


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Migrate historic data to centralized structure")
    parser.add_argument("--dry-run", action="store_true", help="Count records without migrating")
    parser.add_argument("--limit", type=int, help="Process only N tables (for testing)")
    parser.add_argument("--test", action="store_true", help="Test with 10 tables")

    args = parser.parse_args()

    migration = HistoricDataMigration()

    limit = None
    if args.test:
        limit = 10
    elif args.limit:
        limit = args.limit

    stats = migration.migrate_all(dry_run=args.dry_run, limit=limit)

