"""
WebSocket API endpoints for real-time live data.
"""

import asyncio
import logging
from typing import Optional
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, Query
from sqlalchemy.orm import Session, sessionmaker

from app.database.connection import engine
from app.features.live.websocket import ws_manager
from app.features.live.services import LiveDataService

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/live/ws",
    tags=["WebSocket Live Data"]
)

# Background task state
_price_broadcaster_task: Optional[asyncio.Task] = None
_broadcaster_running = False


def get_db():
    """Get database session dependency."""
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


async def price_broadcaster(interval_seconds: int = 5):
    """
    Background task that fetches and broadcasts live prices.

    This task runs continuously and fetches prices for all symbols
    that have active WebSocket subscribers.
    """
    global _broadcaster_running
    _broadcaster_running = True

    logger.info(f"Price broadcaster started (interval: {interval_seconds}s)")

    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    while _broadcaster_running:
        try:
            # Get all symbols with subscribers
            symbols = ws_manager.get_subscribed_symbols()

            if symbols:
                logger.debug(f"Broadcasting prices for {len(symbols)} symbols")

                # Create a new database session for this iteration
                db = SessionLocal()
                try:
                    service = LiveDataService(db)

                    # Fetch prices for all subscribed symbols
                    for symbol in symbols:
                        try:
                            # Convert back to Yahoo format for API call
                            yahoo_symbol = symbol.replace('_', '-')
                            price_data = service.fetch_live_price(yahoo_symbol, use_cache=False)

                            if price_data:
                                await ws_manager.broadcast_price(symbol, price_data)
                        except Exception as e:
                            logger.error(f"Error fetching price for {symbol}: {e}")

                finally:
                    db.close()

            # Wait for next interval
            await asyncio.sleep(interval_seconds)

        except asyncio.CancelledError:
            logger.info("Price broadcaster cancelled")
            break
        except Exception as e:
            logger.error(f"Error in price broadcaster: {e}")
            await asyncio.sleep(interval_seconds)

    _broadcaster_running = False
    logger.info("Price broadcaster stopped")


def start_broadcaster(interval_seconds: int = 5):
    """Start the price broadcaster background task."""
    global _price_broadcaster_task

    if _price_broadcaster_task is not None and not _price_broadcaster_task.done():
        logger.warning("Price broadcaster is already running")
        return

    _price_broadcaster_task = asyncio.create_task(
        price_broadcaster(interval_seconds)
    )
    logger.info("Price broadcaster task created")


def stop_broadcaster():
    """Stop the price broadcaster background task."""
    global _broadcaster_running, _price_broadcaster_task

    _broadcaster_running = False
    if _price_broadcaster_task is not None:
        _price_broadcaster_task.cancel()
        _price_broadcaster_task = None

    logger.info("Price broadcaster stopped")


@router.websocket("/prices")
async def websocket_prices(
    websocket: WebSocket,
    symbols: Optional[str] = Query(None, description="Comma-separated symbols to subscribe to")
):
    """
    WebSocket endpoint for real-time price updates.

    Connect to this endpoint to receive real-time price updates.

    Query Parameters:
        symbols: Optional comma-separated list of symbols to subscribe to immediately

    Message Protocol:
        Client -> Server:
            {"action": "subscribe", "symbols": ["AAPL", "MSFT"]}
            {"action": "unsubscribe", "symbols": ["AAPL"]}
            {"action": "ping"}

        Server -> Client:
            {"type": "connected", "connection_id": "...", "message": "..."}
            {"type": "subscribed", "symbols": [...]}
            {"type": "unsubscribed", "symbols": [...]}
            {"type": "price_update", "symbol": "AAPL", "data": {...}, "timestamp": "..."}
            {"type": "pong"}
            {"type": "error", "message": "..."}
    """
    connection_id = await ws_manager.connect(websocket)

    try:
        # Send connection confirmation
        await ws_manager.send_to_connection(connection_id, {
            "type": "connected",
            "connection_id": connection_id,
            "message": "Connected to live price stream"
        })

        # Subscribe to initial symbols if provided
        if symbols:
            symbol_list = [s.strip() for s in symbols.split(',') if s.strip()]
            if symbol_list:
                await ws_manager.subscribe(connection_id, symbol_list)
                await ws_manager.send_to_connection(connection_id, {
                    "type": "subscribed",
                    "symbols": symbol_list
                })

        # Ensure broadcaster is running
        if not _broadcaster_running:
            start_broadcaster()

        # Handle incoming messages
        while True:
            try:
                data = await websocket.receive_json()
                action = data.get("action")

                if action == "subscribe":
                    new_symbols = data.get("symbols", [])
                    if new_symbols:
                        await ws_manager.subscribe(connection_id, new_symbols)
                        await ws_manager.send_to_connection(connection_id, {
                            "type": "subscribed",
                            "symbols": new_symbols
                        })

                elif action == "unsubscribe":
                    remove_symbols = data.get("symbols", [])
                    if remove_symbols:
                        await ws_manager.unsubscribe(connection_id, remove_symbols)
                        await ws_manager.send_to_connection(connection_id, {
                            "type": "unsubscribed",
                            "symbols": remove_symbols
                        })

                elif action == "ping":
                    await ws_manager.send_to_connection(connection_id, {
                        "type": "pong"
                    })

                else:
                    await ws_manager.send_to_connection(connection_id, {
                        "type": "error",
                        "message": f"Unknown action: {action}"
                    })

            except WebSocketDisconnect:
                break

    except WebSocketDisconnect:
        pass
    except Exception as e:
        logger.error(f"WebSocket error for {connection_id}: {e}")
    finally:
        await ws_manager.disconnect(connection_id)

        # Stop broadcaster if no connections left
        if ws_manager.get_connection_count() == 0:
            stop_broadcaster()


@router.get("/stats")
async def get_websocket_stats():
    """
    Get WebSocket connection statistics.

    Returns:
        Statistics about active connections and subscriptions
    """
    return {
        "stats": ws_manager.get_stats(),
        "broadcaster_running": _broadcaster_running
    }


@router.post("/broadcast/{symbol}")
async def manual_broadcast(
    symbol: str,
    db: Session = Depends(get_db)
):
    """
    Manually trigger a price broadcast for a symbol.

    This endpoint is useful for testing or forcing an immediate update.

    Args:
        symbol: The symbol to broadcast

    Returns:
        Broadcast result
    """
    try:
        service = LiveDataService(db)
        price_data = service.fetch_live_price(symbol, use_cache=False)

        if not price_data:
            return {
                "status": "error",
                "message": f"Could not fetch price for {symbol}"
            }

        broadcast_result = await ws_manager.broadcast_price(symbol, price_data)

        return {
            "status": "success",
            "symbol": symbol,
            "subscribers": ws_manager.get_subscriber_count(symbol),
            "sent": broadcast_result.get("sent", 0),
            "price_data": price_data
        }

    except Exception as e:
        logger.error(f"Error in manual broadcast: {e}")
        return {
            "status": "error",
            "message": str(e)
        }
