"""
Service layer for symbol overview.
"""

import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database.table_manager import SymbolMetadataManager, TableManager

logger = logging.getLogger(__name__)


DATA_ROOT = Path(__file__).resolve().parents[2] / "data" / "symbols" / "nasdaq"


def _sanitize_category(name: str) -> str:
    return (
        name.lower()
        .replace("&", "and")
        .replace("-", "_")
        .replace(" ", "_")
        .replace("/", "_")
        .replace(".", "_")
        .replace("__", "_")
    )


def _find_symbol_in_dir(symbol: str, directory: Path) -> Optional[str]:
    if not directory.exists():
        return None
    for path in directory.glob("*.txt"):
        try:
            with path.open() as handle:
                for line in handle:
                    if line.strip().upper() == symbol:
                        return path.stem.replace("_", " ")
        except Exception:
            continue
    return None


def _find_symbol_file_stem(symbol: str, directory: Path) -> Optional[str]:
    if not directory.exists():
        return None
    for path in directory.glob("*.txt"):
        try:
            with path.open() as handle:
                for line in handle:
                    if line.strip().upper() == symbol:
                        return path.stem
        except Exception:
            continue
    return None


class SymbolService:
    """Service for symbol overview data."""

    @staticmethod
    def get_overview(symbol: str) -> Dict:
        symbol = symbol.upper()
        metadata = SymbolMetadataManager.get_symbol(symbol) or {}

        sector = metadata.get("sector") or _find_symbol_in_dir(symbol, DATA_ROOT / "sector")
        industry = metadata.get("industry") or _find_symbol_in_dir(symbol, DATA_ROOT / "industry")
        industry_key = _find_symbol_file_stem(symbol, DATA_ROOT / "industry")
        marketcap_bucket = metadata.get("market_cap_category") or _find_symbol_in_dir(
            symbol, DATA_ROOT / "marketcap"
        )

        category_view = None
        if sector:
            category_view = f"nasdaq_{_sanitize_category(sector)}_agg3y"

        return {
            "symbol": symbol,
            "name": metadata.get("name"),
            "sector": sector,
            "industry": industry,
            "industry_key": industry_key,
            "marketcap_bucket": marketcap_bucket,
            "category_view": category_view,
        }

    @staticmethod
    def _get_symbol_return(db: Session, symbol: str, start_date: datetime) -> Optional[Dict]:
        table_name = TableManager.sanitize_table_name(symbol)
        exists = db.execute(text("""
            SELECT EXISTS (
                SELECT 1
                FROM information_schema.tables
                WHERE table_schema = 'public'
                  AND table_name = :table_name
            )
        """), {"table_name": table_name}).scalar()
        if not exists:
            return None

        first_row = db.execute(text(f"""
            SELECT date, close
            FROM {table_name}
            WHERE date >= :start_date
            ORDER BY date ASC
            LIMIT 1
        """), {"start_date": start_date}).fetchone()

        last_row = db.execute(text(f"""
            SELECT date, close
            FROM {table_name}
            WHERE date >= :start_date
            ORDER BY date DESC
            LIMIT 1
        """), {"start_date": start_date}).fetchone()

        if not first_row or not last_row:
            return None
        first_close = first_row[1]
        last_close = last_row[1]
        if first_close in (None, 0) or last_close is None:
            return None
        return {
            "start_date": first_row[0],
            "end_date": last_row[0],
            "start_close": float(first_close),
            "end_close": float(last_close),
            "return_pct": (float(last_close) - float(first_close)) / float(first_close) * 100,
        }

    @staticmethod
    def get_peer_lists(db: Session, symbol: str, days: int = 90, limit: int = 20) -> Dict[str, List[Dict]]:
        overview = SymbolService.get_overview(symbol)
        start_date = datetime.utcnow() - timedelta(days=days)

        def build_list(symbols: List[str]) -> List[Dict]:
            rows = []
            for peer in symbols:
                if peer.upper() == symbol.upper():
                    continue
                perf = SymbolService._get_symbol_return(db, peer, start_date)
                if not perf:
                    continue
                meta = SymbolMetadataManager.get_symbol(peer) or {}
                rows.append({
                    "symbol": peer,
                    "name": meta.get("name"),
                    "return_pct": perf["return_pct"],
                    "start_date": perf["start_date"],
                    "end_date": perf["end_date"],
                })
                if len(rows) >= limit:
                    break
            return rows

        sector_peers = []
        industry_peers = []
        marketcap_peers = []

        if overview.get("sector"):
            sector_peers = build_list(
                SymbolMetadataManager.get_symbols_by_filter(sector=overview["sector"])
            )
        if overview.get("industry"):
            industry_peers = build_list(
                SymbolMetadataManager.get_symbols_by_filter(industry=overview["industry"])
            )
        if overview.get("marketcap_bucket"):
            marketcap_peers = build_list(
                SymbolMetadataManager.get_symbols_by_filter(market_cap_category=overview["marketcap_bucket"])
            )

        return {
            "sector": sector_peers,
            "industry": industry_peers,
            "marketcap": marketcap_peers,
            "days": days,
        }
