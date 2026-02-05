"""
Service layer for relative performance dashboards.
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List

from sqlalchemy.orm import Session

from app.database.table_manager import SymbolMetadataManager, TableManager
from app.features.symbol.services import SymbolService

logger = logging.getLogger(__name__)


class RelativePerformanceService:
    """Relative performance metrics service."""

    def __init__(self, db: Session):
        self.db = db

    def get_rolling_returns(self, symbol: str) -> Dict:
        symbol = symbol.upper()
        windows = {
            "1M": 30,
            "3M": 90,
            "6M": 180,
            "1Y": 365,
        }
        results = {}
        for label, days in windows.items():
            perf = SymbolService._get_symbol_return(self.db, symbol, datetime.utcnow() - timedelta(days=days))
            results[label] = perf["return_pct"] if perf else None
        return {
            "symbol": symbol,
            "returns": results
        }

    def get_rankings(self, group: str, value: str, days: int = 90, limit: int = 20) -> Dict:
        start_date = datetime.utcnow() - timedelta(days=days)
        if group == "sector":
            symbols = SymbolMetadataManager.get_symbols_by_filter(sector=value)
        elif group == "industry":
            symbols = SymbolMetadataManager.get_symbols_by_filter(industry=value)
        elif group == "marketcap":
            symbols = SymbolMetadataManager.get_symbols_by_filter(market_cap_category=value)
        else:
            return {"status": "error", "message": "Unsupported group"}

        rows = []
        for symbol in symbols:
            perf = SymbolService._get_symbol_return(self.db, symbol, start_date)
            if not perf:
                continue
            rows.append({
                "symbol": symbol,
                "return_pct": perf["return_pct"],
                "start_date": perf["start_date"],
                "end_date": perf["end_date"]
            })

        rows.sort(key=lambda r: r["return_pct"], reverse=True)
        top = rows[:limit]
        bottom = []
        if rows:
            bottom = sorted(rows, key=lambda r: r["return_pct"])[:limit]
        return {
            "group": group,
            "value": value,
            "days": days,
            "top": top,
            "bottom": bottom
        }

    def get_outperformance(self, group: str, value: str, days: int = 90, limit: int = 20) -> Dict:
        start_date = datetime.utcnow() - timedelta(days=days)
        if group == "sector":
            symbols = SymbolMetadataManager.get_symbols_by_filter(sector=value)
        elif group == "industry":
            symbols = SymbolMetadataManager.get_symbols_by_filter(industry=value)
        elif group == "marketcap":
            symbols = SymbolMetadataManager.get_symbols_by_filter(market_cap_category=value)
        else:
            return {"status": "error", "message": "Unsupported group"}

        rows = []
        returns = []
        for symbol in symbols:
            perf = SymbolService._get_symbol_return(self.db, symbol, start_date)
            if not perf:
                continue
            returns.append(perf["return_pct"])
            rows.append({
                "symbol": symbol,
                "return_pct": perf["return_pct"],
                "start_date": perf["start_date"],
                "end_date": perf["end_date"]
            })

        if not returns:
            return {
                "group": group,
                "value": value,
                "days": days,
                "group_avg": None,
                "top": [],
                "bottom": []
            }

        group_avg = sum(returns) / len(returns)
        for row in rows:
            row["delta_pct"] = row["return_pct"] - group_avg

        rows.sort(key=lambda r: r["delta_pct"], reverse=True)
        top = rows[:limit]
        bottom = []
        if rows:
            bottom = sorted(rows, key=lambda r: r["delta_pct"])[:limit]
        return {
            "group": group,
            "value": value,
            "days": days,
            "group_avg": group_avg,
            "top": top,
            "bottom": bottom
        }

    def get_best_worst(self, group: str, value: str, window: str = "1D", limit: int = 10) -> Dict:
        """Get best and worst performers for a group within a time window."""
        window_days = {
            "1D": 1,
            "1W": 7,
            "1M": 30,
            "3M": 90,
            "6M": 180,
            "1Y": 365,
        }
        days = window_days.get(window, 1)
        start_date = datetime.utcnow() - timedelta(days=days)

        if group == "sector":
            symbols = SymbolMetadataManager.get_symbols_by_filter(sector=value)
        elif group == "industry":
            symbols = SymbolMetadataManager.get_symbols_by_filter(industry=value)
        elif group == "marketcap":
            symbols = SymbolMetadataManager.get_symbols_by_filter(market_cap_category=value)
        else:
            return {"status": "error", "message": "Unsupported group"}

        rows = []
        for symbol in symbols:
            perf = SymbolService._get_symbol_return(self.db, symbol, start_date)
            if not perf:
                continue
            rows.append({
                "symbol": symbol,
                "return_pct": perf["return_pct"],
                "start_price": perf.get("start_price"),
                "end_price": perf.get("end_price"),
            })

        rows.sort(key=lambda r: r["return_pct"], reverse=True)
        best = rows[:limit]
        worst = sorted(rows, key=lambda r: r["return_pct"])[:limit] if rows else []

        return {
            "group": group,
            "value": value,
            "window": window,
            "days": days,
            "total_symbols": len(rows),
            "best": best,
            "worst": worst
        }
