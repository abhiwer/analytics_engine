"""
Service layer for Live Data.
Contains business logic for fetching, validating, and serving real-time data.
"""

import logging
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Tuple
from decimal import Decimal
from sqlalchemy.orm import Session

from yfinance_api import YFinanceClient
from app.features.live.repository import LiveRepository
from app.core.symbols import to_db_symbol, to_yahoo_symbol

logger = logging.getLogger(__name__)


class LiveDataService:
    """Service for live data operations."""

    def __init__(self, db: Session):
        """Initialize service with database session and YFinance client."""
        self.db = db
        self.repo = LiveRepository(db)
        self.yfinance_client = YFinanceClient()
        self.cache = {}  # Simple in-memory cache
        self.cache_ttl = 5  # 5 seconds

    @staticmethod
    def _to_db_symbol(symbol: str) -> str:
        """Normalize symbol for database storage."""
        return to_db_symbol(symbol)

    @staticmethod
    def _to_yahoo_symbol(symbol: str) -> str:
        """Normalize symbol for Yahoo Finance queries."""
        return to_yahoo_symbol(symbol)

    def validate_price_data(self, symbol: str, price: float,
                           bid: Optional[float] = None,
                           ask: Optional[float] = None) -> bool:
        """Validate live price data."""
        try:
            # Price should be positive
            if price <= 0:
                logger.warning(f"Invalid price for {symbol}: {price}")
                return False

            # Bid and Ask should form a valid spread
            if bid and ask:
                if bid > ask:
                    logger.warning(f"Invalid bid-ask spread for {symbol}: bid({bid}) > ask({ask})")
                    return False
                # Bid-ask spread shouldn't be too large
                spread_pct = ((ask - bid) / bid) * 100
                if spread_pct > 50:  # 50% spread is too large
                    logger.warning(f"Suspicious bid-ask spread for {symbol}: {spread_pct}%")
                    return False

            return True
        except (TypeError, ValueError) as e:
            logger.error(f"Error validating price data: {e}")
            return False

    def detect_anomaly(self, symbol: str, current_price: float) -> bool:
        """Detect unusual price movements (anomalies)."""
        try:
            # Get last price from database
            last_price_obj = self.repo.get_live_price(symbol)

            if not last_price_obj:
                return False  # No previous price, can't detect anomaly

            last_price = float(last_price_obj.price)

            # Calculate percentage change
            change_pct = ((current_price - last_price) / last_price) * 100

            # Flag if change > 10% (configurable threshold)
            if abs(change_pct) > 10:
                logger.warning(f"Anomaly detected for {symbol}: {change_pct}% change")
                return True

            return False
        except Exception as e:
            logger.error(f"Error detecting anomaly: {e}")
            return False

    def _get_cached_price(self, symbol: str) -> Optional[Dict]:
        """Get price from cache if not expired."""
        if symbol in self.cache:
            cached_data, cached_time = self.cache[symbol]
            age = (datetime.utcnow() - cached_time).total_seconds()
            if age < self.cache_ttl:
                return cached_data
            else:
                del self.cache[symbol]  # Expired, remove
        return None

    def _set_cached_price(self, symbol: str, data: Dict):
        """Cache price data."""
        self.cache[symbol] = (data, datetime.utcnow())

    def fetch_live_price(self, symbol: str, use_cache: bool = True) -> Optional[Dict]:
        """
        Fetch current price for a symbol.

        Returns:
            Dictionary with price data or None on error
        """
        db_symbol = self._to_db_symbol(symbol)
        yahoo_symbol = self._to_yahoo_symbol(symbol)

        # Check cache first
        if use_cache:
            cached = self._get_cached_price(db_symbol)
            if cached:
                return cached

        try:
            logger.info(f"Fetching live price for {db_symbol}")

            # Fetch from Yahoo Finance
            price_data = self.yfinance_client.get_live_price(yahoo_symbol)

            if price_data is None:
                logger.warning(f"No price data returned for {db_symbol}")
                self.repo.log_error(db_symbol, "NO_DATA", "No data returned from Yahoo Finance")
                return None

            if hasattr(price_data, "to_dict"):
                price_data = price_data.to_dict()

            if not isinstance(price_data, dict):
                self.repo.log_error(db_symbol, "INVALID_DATA", f"Unexpected data type: {type(price_data)}")
                return None

            # Validate data
            if not self.validate_price_data(db_symbol, price_data.get('price')):
                self.repo.log_error(db_symbol, "INVALID_DATA", f"Invalid price data: {price_data}")
                return None

            # Store the latest price in database
            updated = self.update_live_price(db_symbol, price_data)
            if not updated:
                self.repo.log_error(db_symbol, "STORE_ERROR", "Failed to persist live price")
                return None

            # Cache the result
            self._set_cached_price(db_symbol, updated)

            return updated

        except Exception as e:
            logger.error(f"Error fetching live price for {db_symbol}: {e}")
            self.repo.log_error(db_symbol, "FETCH_ERROR", str(e))
            return None

    def fetch_quote(self, symbol: str) -> Optional[Dict]:
        """
        Fetch detailed quote for a symbol.

        Returns:
            Dictionary with full quote data or None on error
        """
        try:
            db_symbol = self._to_db_symbol(symbol)
            yahoo_symbol = self._to_yahoo_symbol(symbol)

            logger.info(f"Fetching quote for {db_symbol}")

            # Fetch from Yahoo Finance
            quote_data = self.yfinance_client.get_quote(yahoo_symbol)

            if quote_data is None:
                logger.warning(f"No quote data returned for {db_symbol}")
                self.repo.log_error(db_symbol, "NO_QUOTE", "No quote returned from Yahoo Finance")
                return None

            if 'symbol' not in quote_data:
                quote_data['symbol'] = db_symbol

            if 'timestamp' not in quote_data:
                quote_data['timestamp'] = datetime.utcnow()

            return quote_data

        except Exception as e:
            logger.error(f"Error fetching quote for {db_symbol}: {e}")
            self.repo.log_error(db_symbol, "QUOTE_ERROR", str(e))
            return None

    def fetch_batch_prices(self, symbols: List[str], use_cache: bool = True) -> Tuple[Dict, List[str]]:
        """
        Fetch prices for multiple symbols.

        Returns:
            Tuple of (prices_dict, failed_symbols)
        """
        prices = {}
        failed_symbols = []
        db_symbols = [self._to_db_symbol(symbol) for symbol in symbols]

        try:
            logger.info(f"Fetching batch prices for {len(symbols)} symbols")

            # Fetch from Yahoo Finance
            yahoo_symbols = [self._to_yahoo_symbol(symbol) for symbol in symbols]
            batch_data = self.yfinance_client.get_multiple_tickers(yahoo_symbols)

            for symbol, price_data in batch_data.items():
                try:
                    if price_data and self.validate_price_data(symbol, price_data.get('price')):
                        # Update database
                        self.repo.update_or_create_live_price(symbol, **price_data)
                        prices[symbol] = price_data
                    else:
                        failed_symbols.append(symbol)
                        self.repo.log_error(symbol, "INVALID_DATA", f"Invalid data: {price_data}")
                except Exception as e:
                    logger.error(f"Error processing {symbol}: {e}")
                    failed_symbols.append(symbol)
                    self.repo.log_error(symbol, "PROCESS_ERROR", str(e))

            return prices, failed_symbols

        except Exception as e:
            logger.error(f"Error in batch fetch: {e}")
            return prices, db_symbols

    def update_live_price(self, symbol: str, price_data: Dict) -> Optional[Dict]:
        """
        Update live price in database with validation.

        Returns:
            Updated price data or None on error
        """
        try:
            db_symbol = self._to_db_symbol(symbol)
            allowed_keys = {
                'price',
                'bid',
                'ask',
                'volume',
                'change',
                'change_percent',
                'market_cap',
                'pe_ratio'
            }
            cleaned_data = {k: v for k, v in price_data.items() if k in allowed_keys}

            # Validate first
            if not self.validate_price_data(db_symbol, cleaned_data.get('price')):
                return None

            # Check for anomaly
            is_anomaly = self.detect_anomaly(db_symbol, cleaned_data.get('price'))

            # Update in database
            live_price = self.repo.update_or_create_live_price(db_symbol, **cleaned_data)

            return {
                'symbol': db_symbol,
                'price': float(live_price.price),
                'bid': float(live_price.bid) if live_price.bid else None,
                'ask': float(live_price.ask) if live_price.ask else None,
                'change': float(live_price.change) if live_price.change else None,
                'change_percent': float(live_price.change_percent) if live_price.change_percent else None,
                'timestamp': live_price.timestamp,
                'is_anomaly': is_anomaly
            }

        except Exception as e:
            self.db.rollback()
            logger.error(f"Error updating price for {db_symbol}: {e}")
            return None

    def get_price_data(self, symbol: str, include_history: bool = False) -> Optional[Dict]:
        """
        Get current price data for a symbol.

        Args:
            symbol: Stock/crypto symbol
            include_history: Whether to include recent snapshots

        Returns:
            Dictionary with price data and optional history
        """
        try:
            db_symbol = self._to_db_symbol(symbol)
            live_price = self.repo.get_live_price(db_symbol)

            if not live_price:
                return None

            data = {
                'symbol': db_symbol,
                'price': float(live_price.price),
                'bid': float(live_price.bid) if live_price.bid else None,
                'ask': float(live_price.ask) if live_price.ask else None,
                'change': float(live_price.change) if live_price.change else None,
                'change_percent': float(live_price.change_percent) if live_price.change_percent else None,
                'volume': live_price.volume,
                'market_cap': float(live_price.market_cap) if live_price.market_cap else None,
                'pe_ratio': float(live_price.pe_ratio) if live_price.pe_ratio else None,
                'timestamp': live_price.timestamp,
                'age_seconds': int((datetime.utcnow() - live_price.updated_at).total_seconds())
            }

            if include_history:
                snapshots = self.repo.get_snapshots_for_symbol(db_symbol, hours=24)
                data['history'] = [
                    {
                        'timestamp': s.timestamp,
                        'price': float(s.price),
                        'open': float(s.open) if s.open else None,
                        'high': float(s.high) if s.high else None,
                        'low': float(s.low) if s.low else None,
                        'volume': s.volume
                    }
                    for s in snapshots
                ]

            return data

        except Exception as e:
            logger.error(f"Error getting price data for {db_symbol}: {e}")
            return None

    def get_batch_prices(self, symbols: List[str]) -> Dict:
        """Get prices for multiple symbols."""
        try:
            db_symbols = [self._to_db_symbol(symbol) for symbol in symbols]
            live_prices = self.repo.get_multiple_live_prices(db_symbols)

            data = {}
            for price in live_prices:
                data[price.symbol] = {
                    'symbol': price.symbol,
                    'price': float(price.price),
                    'bid': float(price.bid) if price.bid else None,
                    'ask': float(price.ask) if price.ask else None,
                    'change_percent': float(price.change_percent) if price.change_percent else None,
                    'timestamp': price.timestamp
                }

            return data

        except Exception as e:
            logger.error(f"Error getting batch prices: {e}")
            return {}

    def get_status(self) -> Dict:
        """Get data freshness and system status."""
        try:
            freshness = self.repo.get_data_freshness()

            stale_count = sum(1 for s in freshness.values() if s['is_stale'])

            return {
                'status': 'healthy',
                'total_symbols': len(freshness),
                'stale_symbols': stale_count,
                'cache_size': len(self.cache),
                'last_update': datetime.utcnow(),
                'freshness': freshness
            }

        except Exception as e:
            logger.error(f"Error getting status: {e}")
            return {'status': 'error', 'error': str(e)}

    def get_heatmap_data(self, group_by: str = "sector") -> Dict:
        """
        Get heatmap data grouped by sector or industry.

        Returns:
            Dictionary with groups, each containing avg change and symbol details
        """
        from app.database.table_manager import SymbolMetadataManager

        try:
            # Get all groups (sectors or industries)
            if group_by == "sector":
                groups = SymbolMetadataManager.get_all_sectors()
            elif group_by == "industry":
                groups = SymbolMetadataManager.get_all_industries()
            else:
                return {"status": "error", "message": "Invalid group_by. Use 'sector' or 'industry'"}

            result = {
                "group_by": group_by,
                "groups": [],
                "timestamp": datetime.utcnow()
            }

            for group_name in groups:
                if not group_name:
                    continue

                # Get symbols in this group
                if group_by == "sector":
                    symbols = SymbolMetadataManager.get_symbols_by_filter(sector=group_name)
                else:
                    symbols = SymbolMetadataManager.get_symbols_by_filter(industry=group_name)

                if not symbols:
                    continue

                # Get live prices for symbols
                live_prices = self.repo.get_multiple_live_prices(symbols)

                group_data = {
                    "name": group_name,
                    "symbol_count": len(symbols),
                    "symbols": [],
                    "avg_change_pct": None,
                    "positive_count": 0,
                    "negative_count": 0
                }

                changes = []
                for price in live_prices:
                    change_pct = float(price.change_percent) if price.change_percent else 0
                    changes.append(change_pct)

                    symbol_data = {
                        "symbol": price.symbol,
                        "price": float(price.price) if price.price else None,
                        "change_pct": change_pct
                    }
                    group_data["symbols"].append(symbol_data)

                    if change_pct > 0:
                        group_data["positive_count"] += 1
                    elif change_pct < 0:
                        group_data["negative_count"] += 1

                if changes:
                    group_data["avg_change_pct"] = sum(changes) / len(changes)
                    # Sort symbols by change_pct descending
                    group_data["symbols"].sort(key=lambda x: x["change_pct"] or 0, reverse=True)

                result["groups"].append(group_data)

            # Sort groups by avg_change_pct descending
            result["groups"].sort(key=lambda x: x["avg_change_pct"] or 0, reverse=True)

            return result

        except Exception as e:
            logger.error(f"Error getting heatmap data: {e}")
            return {"status": "error", "message": str(e)}

    def get_price_deviations(self, group: str, value: str, threshold_pct: float = 5.0) -> Dict:
        """
        Find symbols with price changes deviating from group average.

        Args:
            group: 'sector', 'industry', or 'marketcap'
            value: The group value (e.g., 'Technology')
            threshold_pct: Deviation threshold percentage

        Returns:
            Dictionary with deviating symbols and their delta from group average
        """
        from app.database.table_manager import SymbolMetadataManager

        try:
            # Get symbols in the group
            if group == "sector":
                symbols = SymbolMetadataManager.get_symbols_by_filter(sector=value)
            elif group == "industry":
                symbols = SymbolMetadataManager.get_symbols_by_filter(industry=value)
            elif group == "marketcap":
                symbols = SymbolMetadataManager.get_symbols_by_filter(market_cap_category=value)
            else:
                return {"status": "error", "message": "Invalid group. Use 'sector', 'industry', or 'marketcap'"}

            if not symbols:
                return {"status": "error", "message": f"No symbols found for {group}={value}"}

            # Get live prices
            live_prices = self.repo.get_multiple_live_prices(symbols)

            if not live_prices:
                return {"status": "error", "message": "No live price data available"}

            # Calculate changes
            changes = []
            symbol_changes = {}
            for price in live_prices:
                change_pct = float(price.change_percent) if price.change_percent else 0
                changes.append(change_pct)
                symbol_changes[price.symbol] = {
                    "symbol": price.symbol,
                    "price": float(price.price) if price.price else None,
                    "change_pct": change_pct,
                    "volume": price.volume
                }

            if not changes:
                return {"status": "error", "message": "No price change data available"}

            # Calculate group average
            group_avg = sum(changes) / len(changes)

            # Find deviations
            deviations = []
            for symbol, data in symbol_changes.items():
                delta = data["change_pct"] - group_avg
                if abs(delta) >= threshold_pct:
                    deviations.append({
                        "symbol": symbol,
                        "price": data["price"],
                        "change_pct": data["change_pct"],
                        "group_avg_pct": group_avg,
                        "delta_pct": delta,
                        "deviation_type": "outperforming" if delta > 0 else "underperforming"
                    })

            # Sort by absolute delta descending
            deviations.sort(key=lambda x: abs(x["delta_pct"]), reverse=True)

            return {
                "group": group,
                "value": value,
                "threshold_pct": threshold_pct,
                "group_avg_pct": group_avg,
                "total_symbols": len(symbols),
                "symbols_with_data": len(changes),
                "deviations_count": len(deviations),
                "deviations": deviations,
                "timestamp": datetime.utcnow()
            }

        except Exception as e:
            logger.error(f"Error getting price deviations: {e}")
            return {"status": "error", "message": str(e)}

    def get_volume_spikes(self, group: str, value: str, threshold_multiplier: float = 2.0) -> Dict:
        """
        Find symbols with volume spikes compared to average.

        Args:
            group: 'sector', 'industry', or 'marketcap'
            value: The group value
            threshold_multiplier: Volume must be > threshold * average to be a spike

        Returns:
            Dictionary with symbols showing volume spikes
        """
        from app.database.table_manager import SymbolMetadataManager

        try:
            # Get symbols in the group
            if group == "sector":
                symbols = SymbolMetadataManager.get_symbols_by_filter(sector=value)
            elif group == "industry":
                symbols = SymbolMetadataManager.get_symbols_by_filter(industry=value)
            elif group == "marketcap":
                symbols = SymbolMetadataManager.get_symbols_by_filter(market_cap_category=value)
            else:
                return {"status": "error", "message": "Invalid group. Use 'sector', 'industry', or 'marketcap'"}

            if not symbols:
                return {"status": "error", "message": f"No symbols found for {group}={value}"}

            # Get live prices with volume data
            live_prices = self.repo.get_multiple_live_prices(symbols)

            if not live_prices:
                return {"status": "error", "message": "No live price data available"}

            # Collect volume data
            volumes = []
            symbol_volumes = {}
            for price in live_prices:
                volume = price.volume if price.volume else 0
                if volume > 0:
                    volumes.append(volume)
                    symbol_volumes[price.symbol] = {
                        "symbol": price.symbol,
                        "price": float(price.price) if price.price else None,
                        "change_pct": float(price.change_percent) if price.change_percent else 0,
                        "volume": volume
                    }

            if not volumes:
                return {"status": "error", "message": "No volume data available"}

            # Calculate average volume for the group
            avg_volume = sum(volumes) / len(volumes)

            # Find volume spikes
            spikes = []
            for symbol, data in symbol_volumes.items():
                if avg_volume > 0:
                    volume_ratio = data["volume"] / avg_volume
                    if volume_ratio >= threshold_multiplier:
                        spikes.append({
                            "symbol": symbol,
                            "price": data["price"],
                            "change_pct": data["change_pct"],
                            "volume": data["volume"],
                            "avg_volume": avg_volume,
                            "volume_ratio": volume_ratio
                        })

            # Sort by volume ratio descending
            spikes.sort(key=lambda x: x["volume_ratio"], reverse=True)

            return {
                "group": group,
                "value": value,
                "threshold_multiplier": threshold_multiplier,
                "avg_volume": avg_volume,
                "total_symbols": len(symbols),
                "symbols_with_volume": len(volumes),
                "spikes_count": len(spikes),
                "spikes": spikes,
                "timestamp": datetime.utcnow()
            }

        except Exception as e:
            logger.error(f"Error getting volume spikes: {e}")
            return {"status": "error", "message": str(e)}
