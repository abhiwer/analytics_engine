"""
Service layer for correlation calculations.
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional

import numpy as np
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database.table_manager import SymbolMetadataManager, TableManager

logger = logging.getLogger(__name__)


class CorrelationService:
    """Service for correlation calculations."""

    def __init__(self, db: Session):
        self.db = db

    def _get_symbol_prices(self, symbol: str, start_date: str, end_date: str) -> Dict[str, float]:
        """
        Get price data from per-symbol table.

        Returns dict of {date_str: close_price}
        """
        table_name = TableManager.sanitize_table_name(symbol)

        # Check if table exists
        exists = self.db.execute(text("""
            SELECT EXISTS (
                SELECT 1 FROM information_schema.tables
                WHERE table_schema = 'public' AND table_name = :table_name
            )
        """), {"table_name": table_name}).scalar()

        if not exists:
            return {}

        # Query price data
        rows = self.db.execute(text(f"""
            SELECT date, close FROM {table_name}
            WHERE date >= :start_date AND date <= :end_date
            ORDER BY date
        """), {"start_date": start_date, "end_date": end_date}).fetchall()

        return {
            row[0].strftime('%Y-%m-%d') if hasattr(row[0], 'strftime') else str(row[0]): float(row[1])
            for row in rows
            if row[1] is not None
        }

    def get_correlation_matrix(
        self,
        group: str,
        value: str,
        days: int = 90,
        limit: int = 20
    ) -> Dict:
        """
        Calculate Pearson correlation matrix for symbols in a group.

        Args:
            group: 'sector' or 'industry'
            value: The group value (e.g., 'Technology')
            days: Number of days to analyze
            limit: Maximum number of symbols to include

        Returns:
            Dictionary with symbols, matrix, and metadata
        """
        try:
            # Get symbols in the group
            if group == "sector":
                symbols = SymbolMetadataManager.get_symbols_by_filter(sector=value)
            elif group == "industry":
                symbols = SymbolMetadataManager.get_symbols_by_filter(industry=value)
            else:
                return {"status": "error", "message": "Invalid group. Use 'sector' or 'industry'"}

            if not symbols:
                return {"status": "error", "message": f"No symbols found for {group}={value}"}

            # Limit symbols
            symbols = symbols[:limit]

            # Get price data for each symbol
            end_date = datetime.utcnow()
            start_date = end_date - timedelta(days=days)

            price_data = {}
            for symbol in symbols:
                prices = self._get_symbol_prices(
                    symbol,
                    start_date=start_date.strftime('%Y-%m-%d'),
                    end_date=end_date.strftime('%Y-%m-%d')
                )
                if len(prices) >= 20:  # Need at least 20 data points
                    price_data[symbol] = prices

            if len(price_data) < 2:
                return {"status": "error", "message": "Not enough symbols with data for correlation"}

            # Find common dates
            all_dates = set()
            for symbol_prices in price_data.values():
                all_dates.update(symbol_prices.keys())

            common_dates = sorted(all_dates)

            # Build price matrix (dates x symbols)
            valid_symbols = list(price_data.keys())
            price_matrix = []

            for symbol in valid_symbols:
                prices = []
                for date in common_dates:
                    price = price_data[symbol].get(date)
                    prices.append(price)
                price_matrix.append(prices)

            # Convert to numpy array, handling missing values
            price_array = np.array(price_matrix, dtype=float)

            # Calculate returns (percentage change)
            returns = np.diff(price_array, axis=1) / price_array[:, :-1] * 100

            # Replace NaN/Inf with 0 for correlation calculation
            returns = np.nan_to_num(returns, nan=0.0, posinf=0.0, neginf=0.0)

            # Calculate correlation matrix
            correlation_matrix = np.corrcoef(returns)

            # Replace NaN with 0 in correlation matrix
            correlation_matrix = np.nan_to_num(correlation_matrix, nan=0.0)

            # Convert to list for JSON serialization
            matrix_list = correlation_matrix.tolist()

            return {
                "group": group,
                "value": value,
                "days": days,
                "symbols": valid_symbols,
                "matrix": matrix_list,
                "data_points": len(common_dates),
                "timestamp": datetime.utcnow()
            }

        except Exception as e:
            logger.error(f"Error calculating correlation matrix: {e}")
            return {"status": "error", "message": str(e)}

    def get_similar_symbols(
        self,
        symbol: str,
        days: int = 90,
        limit: int = 10
    ) -> Dict:
        """
        Find symbols most correlated with the given symbol.

        Args:
            symbol: The target symbol
            days: Number of days to analyze
            limit: Maximum number of similar symbols to return

        Returns:
            Dictionary with similar symbols and correlation values
        """
        try:
            symbol = symbol.upper()

            # Get symbol's sector and industry
            metadata = SymbolMetadataManager.get_symbol(symbol)
            if not metadata:
                return {"status": "error", "message": f"Symbol {symbol} not found"}

            sector = metadata.get('sector')
            industry = metadata.get('industry')

            # Get peers from same sector
            peer_symbols = []
            if sector:
                peer_symbols = SymbolMetadataManager.get_symbols_by_filter(sector=sector)
            if len(peer_symbols) < 20 and industry:
                industry_peers = SymbolMetadataManager.get_symbols_by_filter(industry=industry)
                peer_symbols = list(set(peer_symbols + industry_peers))

            if symbol in peer_symbols:
                peer_symbols.remove(symbol)

            if not peer_symbols:
                return {"status": "error", "message": "No peer symbols found"}

            # Limit to 50 for performance
            peer_symbols = peer_symbols[:50]

            # Get target symbol's price data
            end_date = datetime.utcnow()
            start_date = end_date - timedelta(days=days)

            target_prices = self._get_symbol_prices(
                symbol,
                start_date=start_date.strftime('%Y-%m-%d'),
                end_date=end_date.strftime('%Y-%m-%d')
            )

            if len(target_prices) < 20:
                return {"status": "error", "message": f"Not enough data for {symbol}"}

            # Calculate correlation with each peer
            correlations = []

            for peer in peer_symbols:
                peer_prices = self._get_symbol_prices(
                    peer,
                    start_date=start_date.strftime('%Y-%m-%d'),
                    end_date=end_date.strftime('%Y-%m-%d')
                )

                if len(peer_prices) < 20:
                    continue

                # Find common dates
                common_dates = sorted(set(target_prices.keys()) & set(peer_prices.keys()))

                if len(common_dates) < 20:
                    continue

                # Build price arrays
                target_arr = np.array([target_prices[d] for d in common_dates])
                peer_arr = np.array([peer_prices[d] for d in common_dates])

                # Calculate returns
                target_returns = np.diff(target_arr) / target_arr[:-1]
                peer_returns = np.diff(peer_arr) / peer_arr[:-1]

                # Handle NaN/Inf
                target_returns = np.nan_to_num(target_returns, nan=0.0, posinf=0.0, neginf=0.0)
                peer_returns = np.nan_to_num(peer_returns, nan=0.0, posinf=0.0, neginf=0.0)

                # Calculate correlation
                if np.std(target_returns) > 0 and np.std(peer_returns) > 0:
                    corr = np.corrcoef(target_returns, peer_returns)[0, 1]
                    if not np.isnan(corr):
                        correlations.append({
                            "symbol": peer,
                            "correlation": float(corr),
                            "data_points": len(common_dates)
                        })

            # Sort by absolute correlation (highest first)
            correlations.sort(key=lambda x: abs(x["correlation"]), reverse=True)

            # Return top N
            similar = correlations[:limit]

            return {
                "symbol": symbol,
                "sector": sector,
                "industry": industry,
                "days": days,
                "similar": similar,
                "timestamp": datetime.utcnow()
            }

        except Exception as e:
            logger.error(f"Error finding similar symbols: {e}")
            return {"status": "error", "message": str(e)}
