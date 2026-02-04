"""
Service layer for Market Cap feature.
Provides symbol lists and aggregated summaries by market cap bucket.
"""

import logging
import re
from typing import Dict, List, Optional

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database.table_manager import TableManager
from app.features.utils.services import UtilsService

logger = logging.getLogger(__name__)


class MarketcapService:
    """Service for market cap operations."""

    def __init__(self, db: Session):
        self.db = db

    @staticmethod
    def get_buckets() -> List[str]:
        """Return available market cap buckets."""
        return list(UtilsService.MARKETCAP_FILES.keys())

    def get_symbols(self, bucket: str) -> List[str]:
        """Return symbols for a bucket."""
        return UtilsService.get_symbols_by_marketcap(bucket)

    def get_summary(
        self,
        bucket: str,
        days: int = 30,
        max_symbols: int = 200
    ) -> Dict:
        """
        Aggregate average close per day for a market cap bucket.
        """
        bucket_key = re.sub(r"[^a-z0-9]+", "_", bucket.lower()).strip("_")
        agg_table = f"marketcap_{bucket_key}_agg"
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
                "bucket": bucket,
                "symbols_used": None,
                "symbols_total": None,
                "days": days,
                "overall": data,
                "source": "precomputed"
            }

        symbols = self.get_symbols(bucket)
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
            "bucket": bucket,
            "symbols_used": len(table_names),
            "symbols_total": len(symbols),
            "days": days,
            "overall": data
        }
