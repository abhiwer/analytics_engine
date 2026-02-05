"""
Service layer for alerts and anomaly detection.
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional

from sqlalchemy.orm import Session

from app.database.table_manager import SymbolMetadataManager
from app.features.live.services import LiveDataService

logger = logging.getLogger(__name__)


class AlertService:
    """Service for alert detection and management."""

    def __init__(self, db: Session):
        self.db = db
        self.live_service = LiveDataService(db)

    def get_all_alerts(
        self,
        deviation_threshold: float = 5.0,
        volume_threshold: float = 2.0,
        limit: int = 50
    ) -> Dict:
        """
        Get all active alerts across sectors.

        Args:
            deviation_threshold: Percentage deviation to trigger price alert
            volume_threshold: Volume multiplier to trigger volume alert
            limit: Maximum alerts to return

        Returns:
            Dictionary with categorized alerts
        """
        try:
            alerts = []

            # Get all sectors
            sectors = SymbolMetadataManager.get_all_sectors()

            for sector in sectors[:10]:  # Limit to prevent timeout
                if not sector:
                    continue

                # Check for price deviations
                deviations = self.live_service.get_price_deviations(
                    "sector", sector, deviation_threshold
                )
                if deviations.get("deviations"):
                    for dev in deviations["deviations"][:5]:  # Limit per sector
                        alerts.append({
                            "type": "price_deviation",
                            "severity": "high" if abs(dev["delta_pct"]) > 10 else "medium",
                            "symbol": dev["symbol"],
                            "sector": sector,
                            "message": f"{dev['symbol']} {dev['deviation_type']} by {abs(dev['delta_pct']):.2f}%",
                            "details": {
                                "price": dev["price"],
                                "change_pct": dev["change_pct"],
                                "group_avg_pct": dev["group_avg_pct"],
                                "delta_pct": dev["delta_pct"]
                            },
                            "timestamp": datetime.utcnow()
                        })

                # Check for volume spikes
                spikes = self.live_service.get_volume_spikes(
                    "sector", sector, volume_threshold
                )
                if spikes.get("spikes"):
                    for spike in spikes["spikes"][:5]:  # Limit per sector
                        alerts.append({
                            "type": "volume_spike",
                            "severity": "high" if spike["volume_ratio"] > 5 else "medium",
                            "symbol": spike["symbol"],
                            "sector": sector,
                            "message": f"{spike['symbol']} volume {spike['volume_ratio']:.1f}x average",
                            "details": {
                                "price": spike["price"],
                                "change_pct": spike["change_pct"],
                                "volume": spike["volume"],
                                "avg_volume": spike["avg_volume"],
                                "volume_ratio": spike["volume_ratio"]
                            },
                            "timestamp": datetime.utcnow()
                        })

            # Sort by severity (high first) then by timestamp
            severity_order = {"high": 0, "medium": 1, "low": 2}
            alerts.sort(key=lambda x: (severity_order.get(x["severity"], 2), x["timestamp"]))

            return {
                "total_alerts": len(alerts),
                "alerts": alerts[:limit],
                "deviation_threshold": deviation_threshold,
                "volume_threshold": volume_threshold,
                "timestamp": datetime.utcnow()
            }

        except Exception as e:
            logger.error(f"Error getting all alerts: {e}")
            return {"status": "error", "message": str(e)}

    def get_symbol_alerts(self, symbol: str) -> Dict:
        """
        Get alerts for a specific symbol.

        Args:
            symbol: Stock symbol

        Returns:
            Dictionary with symbol-specific alerts
        """
        try:
            symbol = symbol.upper()
            alerts = []

            # Get symbol metadata
            metadata = SymbolMetadataManager.get_symbol(symbol)
            if not metadata:
                return {"status": "error", "message": f"Symbol {symbol} not found"}

            sector = metadata.get("sector")
            industry = metadata.get("industry")

            # Check deviations vs sector
            if sector:
                deviations = self.live_service.get_price_deviations("sector", sector, 3.0)
                if deviations.get("deviations"):
                    for dev in deviations["deviations"]:
                        if dev["symbol"] == symbol:
                            alerts.append({
                                "type": "price_deviation",
                                "context": f"vs {sector} sector",
                                "severity": "high" if abs(dev["delta_pct"]) > 10 else "medium",
                                "message": f"{dev['deviation_type']} by {abs(dev['delta_pct']):.2f}%",
                                "details": dev
                            })

            # Check deviations vs industry
            if industry:
                deviations = self.live_service.get_price_deviations("industry", industry, 3.0)
                if deviations.get("deviations"):
                    for dev in deviations["deviations"]:
                        if dev["symbol"] == symbol:
                            alerts.append({
                                "type": "price_deviation",
                                "context": f"vs {industry} industry",
                                "severity": "high" if abs(dev["delta_pct"]) > 10 else "medium",
                                "message": f"{dev['deviation_type']} by {abs(dev['delta_pct']):.2f}%",
                                "details": dev
                            })

            # Check volume spikes
            if sector:
                spikes = self.live_service.get_volume_spikes("sector", sector, 1.5)
                if spikes.get("spikes"):
                    for spike in spikes["spikes"]:
                        if spike["symbol"] == symbol:
                            alerts.append({
                                "type": "volume_spike",
                                "context": f"vs {sector} sector",
                                "severity": "high" if spike["volume_ratio"] > 5 else "medium",
                                "message": f"Volume {spike['volume_ratio']:.1f}x sector average",
                                "details": spike
                            })

            return {
                "symbol": symbol,
                "sector": sector,
                "industry": industry,
                "alerts_count": len(alerts),
                "alerts": alerts,
                "timestamp": datetime.utcnow()
            }

        except Exception as e:
            logger.error(f"Error getting symbol alerts: {e}")
            return {"status": "error", "message": str(e)}
