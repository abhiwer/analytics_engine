import { useState, useEffect, useCallback, useRef } from 'react';

const WS_BASE_URL = import.meta.env.VITE_WS_URL || 'ws://localhost:5000';

/**
 * WebSocket connection states
 */
export const ConnectionState = {
  CONNECTING: 'connecting',
  CONNECTED: 'connected',
  DISCONNECTED: 'disconnected',
  ERROR: 'error',
};

/**
 * Hook for managing WebSocket connection to live price stream
 *
 * @param {Object} options - Configuration options
 * @param {string[]} options.symbols - Initial symbols to subscribe to
 * @param {boolean} options.autoConnect - Whether to connect automatically (default: true)
 * @param {number} options.reconnectInterval - Reconnection interval in ms (default: 5000)
 * @param {number} options.maxReconnectAttempts - Max reconnect attempts (default: 5)
 * @returns {Object} WebSocket state and controls
 */
export function useWebSocket({
  symbols = [],
  autoConnect = true,
  reconnectInterval = 5000,
  maxReconnectAttempts = 5,
} = {}) {
  const [connectionState, setConnectionState] = useState(ConnectionState.DISCONNECTED);
  const [connectionId, setConnectionId] = useState(null);
  const [prices, setPrices] = useState({});
  const [error, setError] = useState(null);
  const [subscribedSymbols, setSubscribedSymbols] = useState(new Set(symbols));

  const wsRef = useRef(null);
  const reconnectAttemptsRef = useRef(0);
  const reconnectTimeoutRef = useRef(null);
  const pendingSubscriptionsRef = useRef([]);

  // Refs to hold latest callback references for use in event handlers
  const connectRef = useRef(null);

  /**
   * Handle incoming WebSocket messages
   */
  const handleMessage = useCallback((message) => {
    switch (message.type) {
      case 'connected':
        setConnectionId(message.connection_id);
        break;

      case 'subscribed':
        setSubscribedSymbols((prev) => {
          const newSet = new Set(prev);
          message.symbols.forEach((s) => newSet.add(s.toUpperCase().replace('-', '_')));
          return newSet;
        });
        break;

      case 'unsubscribed':
        setSubscribedSymbols((prev) => {
          const newSet = new Set(prev);
          message.symbols.forEach((s) => newSet.delete(s.toUpperCase().replace('-', '_')));
          return newSet;
        });
        break;

      case 'price_update':
        setPrices((prev) => ({
          ...prev,
          [message.symbol]: {
            ...message.data,
            lastUpdate: message.timestamp,
          },
        }));
        break;

      case 'pong':
        // Heartbeat response
        break;

      case 'error':
        console.error('WebSocket server error:', message.message);
        setError(message.message);
        break;

      default:
        console.log('Unknown message type:', message.type);
    }
  }, []);

  /**
   * Subscribe to symbols - defined before connect so it can be used
   */
  const subscribe = useCallback((newSymbols) => {
    if (!Array.isArray(newSymbols) || newSymbols.length === 0) return;

    // Normalize symbols
    const normalized = newSymbols.map((s) => s.toUpperCase().replace('-', '_'));

    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({
        action: 'subscribe',
        symbols: normalized,
      }));
    } else {
      // Queue for later
      pendingSubscriptionsRef.current.push(...normalized);
    }
  }, []);

  /**
   * Connect to WebSocket server
   */
  const connect = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      return;
    }

    setConnectionState(ConnectionState.CONNECTING);
    setError(null);

    // Build URL with initial symbols
    const initialSymbols = Array.from(subscribedSymbols);
    const url = initialSymbols.length > 0
      ? `${WS_BASE_URL}/api/live/ws/prices?symbols=${initialSymbols.join(',')}`
      : `${WS_BASE_URL}/api/live/ws/prices`;

    try {
      wsRef.current = new WebSocket(url);

      wsRef.current.onopen = () => {
        console.log('WebSocket connected');
        setConnectionState(ConnectionState.CONNECTED);
        reconnectAttemptsRef.current = 0;

        // Process any pending subscriptions
        if (pendingSubscriptionsRef.current.length > 0) {
          const pending = pendingSubscriptionsRef.current;
          pendingSubscriptionsRef.current = [];
          subscribe(pending);
        }
      };

      wsRef.current.onmessage = (event) => {
        try {
          const message = JSON.parse(event.data);
          handleMessage(message);
        } catch (e) {
          console.error('Error parsing WebSocket message:', e);
        }
      };

      wsRef.current.onerror = (event) => {
        console.error('WebSocket error:', event);
        setError('WebSocket connection error');
        setConnectionState(ConnectionState.ERROR);
      };

      wsRef.current.onclose = (event) => {
        console.log('WebSocket closed:', event.code, event.reason);
        setConnectionState(ConnectionState.DISCONNECTED);
        setConnectionId(null);

        // Attempt reconnection if not a clean close
        if (event.code !== 1000 && reconnectAttemptsRef.current < maxReconnectAttempts) {
          reconnectAttemptsRef.current += 1;
          console.log(`Reconnecting... (attempt ${reconnectAttemptsRef.current}/${maxReconnectAttempts})`);

          reconnectTimeoutRef.current = setTimeout(() => {
            // Use ref to get latest connect function
            if (connectRef.current) {
              connectRef.current();
            }
          }, reconnectInterval);
        }
      };
    } catch (e) {
      console.error('Error creating WebSocket:', e);
      setError(e.message);
      setConnectionState(ConnectionState.ERROR);
    }
  }, [subscribedSymbols, reconnectInterval, maxReconnectAttempts, subscribe, handleMessage]);

  // Keep connectRef updated with latest connect function
  useEffect(() => {
    connectRef.current = connect;
  }, [connect]);

  /**
   * Disconnect from WebSocket server
   */
  const disconnect = useCallback(() => {
    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current);
      reconnectTimeoutRef.current = null;
    }

    if (wsRef.current) {
      wsRef.current.close(1000, 'User disconnected');
      wsRef.current = null;
    }

    setConnectionState(ConnectionState.DISCONNECTED);
    setConnectionId(null);
    reconnectAttemptsRef.current = maxReconnectAttempts; // Prevent auto-reconnect
  }, [maxReconnectAttempts]);

  /**
   * Unsubscribe from symbols
   */
  const unsubscribe = useCallback((removeSymbols) => {
    if (!Array.isArray(removeSymbols) || removeSymbols.length === 0) return;

    const normalized = removeSymbols.map((s) => s.toUpperCase().replace('-', '_'));

    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({
        action: 'unsubscribe',
        symbols: normalized,
      }));
    }
  }, []);

  /**
   * Send ping to keep connection alive
   */
  const ping = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ action: 'ping' }));
    }
  }, []);

  /**
   * Get price for a specific symbol
   */
  const getPrice = useCallback((symbol) => {
    const normalizedSymbol = symbol.toUpperCase().replace('-', '_');
    return prices[normalizedSymbol] || null;
  }, [prices]);

  // Auto-connect on mount
  useEffect(() => {
    if (autoConnect) {
      connect();
    }

    return () => {
      disconnect();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [autoConnect]); // Only run on mount/unmount

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (reconnectTimeoutRef.current) {
        clearTimeout(reconnectTimeoutRef.current);
      }
    };
  }, []);

  return {
    // State
    connectionState,
    connectionId,
    prices,
    error,
    subscribedSymbols: Array.from(subscribedSymbols),
    isConnected: connectionState === ConnectionState.CONNECTED,

    // Actions
    connect,
    disconnect,
    subscribe,
    unsubscribe,
    ping,
    getPrice,
  };
}

export default useWebSocket;
