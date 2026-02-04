"""
WebSocket Manager for Real-time Live Data.
Manages WebSocket connections and broadcasts price updates to subscribers.
"""

import asyncio
import logging
from datetime import datetime
from typing import Dict, Set, Optional, List, Any
from dataclasses import dataclass, field
from fastapi import WebSocket, WebSocketDisconnect
import json

logger = logging.getLogger(__name__)


@dataclass
class ConnectionInfo:
    """Information about a WebSocket connection."""
    websocket: WebSocket
    subscribed_symbols: Set[str] = field(default_factory=set)
    connected_at: datetime = field(default_factory=datetime.utcnow)
    last_message_at: Optional[datetime] = None

    def to_dict(self) -> dict:
        return {
            "subscribed_symbols": list(self.subscribed_symbols),
            "connected_at": self.connected_at.isoformat(),
            "last_message_at": self.last_message_at.isoformat() if self.last_message_at else None
        }


class WebSocketManager:
    """
    Manages WebSocket connections for real-time price updates.

    Features:
    - Per-symbol subscription (clients only receive updates for symbols they care about)
    - Broadcast to all subscribers of a symbol
    - Connection health tracking
    - Automatic cleanup of dead connections
    """

    def __init__(self):
        # Map of connection_id -> ConnectionInfo
        self._connections: Dict[str, ConnectionInfo] = {}
        # Map of symbol -> set of connection_ids
        self._symbol_subscribers: Dict[str, Set[str]] = {}
        # Counter for generating connection IDs
        self._connection_counter = 0
        # Lock for thread-safe operations
        self._lock = asyncio.Lock()

    def _generate_connection_id(self) -> str:
        """Generate a unique connection ID."""
        self._connection_counter += 1
        return f"conn_{self._connection_counter}_{datetime.utcnow().timestamp()}"

    async def connect(self, websocket: WebSocket) -> str:
        """
        Accept a new WebSocket connection.

        Args:
            websocket: The WebSocket connection to accept

        Returns:
            Connection ID for the new connection
        """
        await websocket.accept()

        async with self._lock:
            connection_id = self._generate_connection_id()
            self._connections[connection_id] = ConnectionInfo(websocket=websocket)

        logger.info(f"WebSocket connected: {connection_id}")
        return connection_id

    async def disconnect(self, connection_id: str):
        """
        Remove a WebSocket connection and clean up subscriptions.

        Args:
            connection_id: The connection to remove
        """
        async with self._lock:
            if connection_id not in self._connections:
                return

            conn_info = self._connections[connection_id]

            # Remove from all symbol subscriptions
            for symbol in conn_info.subscribed_symbols:
                if symbol in self._symbol_subscribers:
                    self._symbol_subscribers[symbol].discard(connection_id)
                    # Clean up empty sets
                    if not self._symbol_subscribers[symbol]:
                        del self._symbol_subscribers[symbol]

            # Remove connection
            del self._connections[connection_id]

        logger.info(f"WebSocket disconnected: {connection_id}")

    async def subscribe(self, connection_id: str, symbols: List[str]):
        """
        Subscribe a connection to receive updates for specific symbols.

        Args:
            connection_id: The connection to subscribe
            symbols: List of symbols to subscribe to
        """
        async with self._lock:
            if connection_id not in self._connections:
                logger.warning(f"Cannot subscribe unknown connection: {connection_id}")
                return

            conn_info = self._connections[connection_id]

            for symbol in symbols:
                symbol_upper = symbol.upper().replace('-', '_')
                conn_info.subscribed_symbols.add(symbol_upper)

                if symbol_upper not in self._symbol_subscribers:
                    self._symbol_subscribers[symbol_upper] = set()
                self._symbol_subscribers[symbol_upper].add(connection_id)

        logger.debug(f"Connection {connection_id} subscribed to: {symbols}")

    async def unsubscribe(self, connection_id: str, symbols: List[str]):
        """
        Unsubscribe a connection from specific symbols.

        Args:
            connection_id: The connection to unsubscribe
            symbols: List of symbols to unsubscribe from
        """
        async with self._lock:
            if connection_id not in self._connections:
                return

            conn_info = self._connections[connection_id]

            for symbol in symbols:
                symbol_upper = symbol.upper().replace('-', '_')
                conn_info.subscribed_symbols.discard(symbol_upper)

                if symbol_upper in self._symbol_subscribers:
                    self._symbol_subscribers[symbol_upper].discard(connection_id)
                    if not self._symbol_subscribers[symbol_upper]:
                        del self._symbol_subscribers[symbol_upper]

        logger.debug(f"Connection {connection_id} unsubscribed from: {symbols}")

    async def broadcast_price(self, symbol: str, price_data: Dict[str, Any]) -> dict:
        """
        Broadcast price update to all subscribers of a symbol.

        Args:
            symbol: The symbol to broadcast
            price_data: The price data to send

        Returns:
            Dict with broadcast results
        """
        symbol_upper = symbol.upper().replace('-', '_')
        result = {"symbol": symbol_upper, "sent": 0, "failed": 0, "errors": []}

        async with self._lock:
            if symbol_upper not in self._symbol_subscribers:
                result["message"] = "No subscribers"
                return result

            subscribers = list(self._symbol_subscribers[symbol_upper])

        # Serialize datetime objects in price_data for JSON compatibility
        serialized_data = {}
        for key, value in price_data.items():
            if isinstance(value, datetime):
                serialized_data[key] = value.isoformat()
            else:
                serialized_data[key] = value

        message = {
            "type": "price_update",
            "symbol": symbol_upper,
            "data": serialized_data,
            "timestamp": datetime.utcnow().isoformat()
        }

        dead_connections = []

        for connection_id in subscribers:
            try:
                if connection_id in self._connections:
                    websocket = self._connections[connection_id].websocket
                    await websocket.send_json(message)
                    self._connections[connection_id].last_message_at = datetime.utcnow()
                    result["sent"] += 1
                else:
                    result["errors"].append(f"{connection_id}: not in connections")
                    dead_connections.append(connection_id)
                    result["failed"] += 1
            except Exception as e:
                error_msg = f"{connection_id}: {type(e).__name__}: {e}"
                result["errors"].append(error_msg)
                dead_connections.append(connection_id)
                result["failed"] += 1

        # Clean up dead connections
        for conn_id in dead_connections:
            await self.disconnect(conn_id)

        return result

    async def broadcast_batch(self, prices: Dict[str, Dict[str, Any]]):
        """
        Broadcast multiple price updates efficiently.

        Args:
            prices: Dictionary of symbol -> price_data
        """
        for symbol, price_data in prices.items():
            await self.broadcast_price(symbol, price_data)

    async def send_to_connection(self, connection_id: str, message: Dict[str, Any]):
        """
        Send a message to a specific connection.

        Args:
            connection_id: The connection to send to
            message: The message to send
        """
        if connection_id not in self._connections:
            return

        try:
            websocket = self._connections[connection_id].websocket
            await websocket.send_json(message)
            self._connections[connection_id].last_message_at = datetime.utcnow()
        except Exception as e:
            logger.warning(f"Failed to send to {connection_id}: {e}")
            await self.disconnect(connection_id)

    def get_subscribed_symbols(self) -> Set[str]:
        """Get all symbols that have at least one subscriber."""
        return set(self._symbol_subscribers.keys())

    def get_subscriber_count(self, symbol: str) -> int:
        """Get the number of subscribers for a symbol."""
        symbol_upper = symbol.upper().replace('-', '_')
        return len(self._symbol_subscribers.get(symbol_upper, set()))

    def get_connection_count(self) -> int:
        """Get total number of active connections."""
        return len(self._connections)

    def get_stats(self) -> Dict[str, Any]:
        """Get WebSocket manager statistics."""
        return {
            "total_connections": len(self._connections),
            "total_subscriptions": sum(len(s) for s in self._symbol_subscribers.values()),
            "symbols_with_subscribers": len(self._symbol_subscribers),
            "subscribed_symbols": list(self._symbol_subscribers.keys()),
            "connections": {
                conn_id: conn_info.to_dict()
                for conn_id, conn_info in self._connections.items()
            }
        }


# Global WebSocket manager instance
ws_manager = WebSocketManager()
