"""
Service layer for Industry feature.
Provides symbol lists and aggregated summaries by industry.
"""

import logging
import re
from typing import Dict, List

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database.table_manager import TableManager
from app.features.utils.services import UtilsService

logger = logging.getLogger(__name__)


class IndustryService:
    """Service for industry operations."""

    def __init__(self, db: Session):
        self.db = db

    @staticmethod
    def get_industries() -> List[str]:
        """Return available industries."""
        return UtilsService.get_industries()

    def get_symbols(self, industry: str) -> List[str]:
        """Return symbols for an industry."""
        return UtilsService.get_symbols_by_industry(industry)

    def get_summary(
        self,
        industry: str,
        days: int = 30,
        max_symbols: int = 200
    ) -> Dict:
        """Aggregate average close per day for an industry."""
        industry_key = re.sub(r"[^a-z0-9]+", "_", industry.lower()).strip("_")
        agg_table = f"industry_{industry_key}_agg"
        agg_exists = self.db.execute(text("""
            SELECT EXISTS (
                SELECT 1
                FROM information_schema.tables
                WHERE table_schema = 'public'
                  AND table_name = :table_name
            )
        """), {"table_name": agg_table}).scalar()
        if agg_exists:
            rows = self.db.execute(text("""
                SELECT date::date AS date, avg_close
                FROM {agg_table}
                WHERE date >= (CURRENT_DATE - (:days || ' days')::interval)
                ORDER BY date::date
            """.format(agg_table=agg_table)), {"days": days}).fetchall()
            data = [
                {"date": r[0], "avg_close": float(r[1]) if r[1] is not None else None}
                for r in rows
            ]
            return {
                "status": "success",
                "industry": industry,
                "symbols_used": None,
                "symbols_total": None,
                "days": days,
                "overall": data,
                "source": "precomputed"
            }

        symbols = self.get_symbols(industry)
        if not symbols:
            return {"status": "error", "message": "No symbols found"}

        selected = symbols[:max_symbols]
        table_names = []
        for symbol in selected:
            table_name = TableManager.sanitize_table_name(symbol)
            exists = self.db.execute(text("""
                SELECT EXISTS (
                    SELECT 1
                    FROM information_schema.tables
                    WHERE table_schema = 'public'
                      AND table_name = :table_name
                )
            """), {"table_name": table_name}).scalar()
            if exists:
                table_names.append(table_name)

        if not table_names:
            return {"status": "error", "message": "No data tables found"}

        union_sql = " UNION ALL ".join([
            f"SELECT date, close FROM {name}" for name in table_names
        ])

        rows = self.db.execute(text(f"""
            SELECT date::date AS date, AVG(close) AS avg_close
            FROM ({union_sql}) AS combined
            WHERE date >= (CURRENT_DATE - (:days || ' days')::interval)
            GROUP BY date::date
            ORDER BY date::date
        """), {"days": days}).fetchall()

        data = [
            {"date": r[0], "avg_close": float(r[1]) if r[1] is not None else None}
            for r in rows
        ]

        return {
            "status": "success",
            "industry": industry,
            "symbols_used": len(table_names),
            "symbols_total": len(symbols),
            "days": days,
            "overall": data
        }

    def refresh_aggregates(self, industry: str, days: int = 7) -> Dict:
        """
        Incrementally refresh aggregate table for an industry.

        Args:
            industry: Industry name
            days: Number of days to refresh (default 7 for recent data)

        Returns:
            Dictionary with refresh status and stats
        """
        from datetime import datetime

        industry_key = re.sub(r"[^a-z0-9]+", "_", industry.lower()).strip("_")
        agg_table = f"industry_{industry_key}_agg"

        symbols = self.get_symbols(industry)
        if not symbols:
            return {"status": "error", "message": "No symbols found"}

        # Check existing tables
        table_names = []
        for symbol in symbols:
            table_name = TableManager.sanitize_table_name(symbol)
            exists = self.db.execute(text("""
                SELECT EXISTS (
                    SELECT 1
                    FROM information_schema.tables
                    WHERE table_schema = 'public'
                      AND table_name = :table_name
                )
            """), {"table_name": table_name}).scalar()
            if exists:
                table_names.append(table_name)

        if not table_names:
            return {"status": "error", "message": "No data tables found"}

        # Create aggregate table if it doesn't exist
        self.db.execute(text(f"""
            CREATE TABLE IF NOT EXISTS {agg_table} (
                date DATE PRIMARY KEY,
                avg_close NUMERIC(18, 6),
                symbol_count INTEGER,
                updated_at TIMESTAMP DEFAULT NOW()
            )
        """))
        self.db.commit()

        # Build union query for recent days
        union_sql = " UNION ALL ".join([
            f"SELECT date, close FROM {name}" for name in table_names
        ])

        # Compute aggregates for recent days
        rows = self.db.execute(text(f"""
            SELECT date::date AS date, AVG(close) AS avg_close, COUNT(*) AS symbol_count
            FROM ({union_sql}) AS combined
            WHERE date >= (CURRENT_DATE - (:days || ' days')::interval)
            GROUP BY date::date
            ORDER BY date::date
        """), {"days": days}).fetchall()

        # Upsert aggregates
        rows_updated = 0
        for row in rows:
            self.db.execute(text(f"""
                INSERT INTO {agg_table} (date, avg_close, symbol_count, updated_at)
                VALUES (:date, :avg_close, :symbol_count, NOW())
                ON CONFLICT (date)
                DO UPDATE SET avg_close = :avg_close, symbol_count = :symbol_count, updated_at = NOW()
            """), {
                "date": row[0],
                "avg_close": float(row[1]) if row[1] else None,
                "symbol_count": row[2]
            })
            rows_updated += 1

        self.db.commit()

        return {
            "status": "success",
            "industry": industry,
            "aggregate_table": agg_table,
            "days_refreshed": days,
            "rows_updated": rows_updated,
            "symbols_used": len(table_names),
            "timestamp": datetime.utcnow().isoformat()
        }
