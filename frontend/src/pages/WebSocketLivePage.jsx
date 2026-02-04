import { useState, useEffect, useMemo } from 'react';
import { CurrencySelector, LoadingSpinner, ErrorMessage } from '../components';
import { useCurrencies, useWebSocket, ConnectionState } from '../hooks';
import './WebSocketLivePage.css';

/**
 * Real-time price display using WebSocket connection
 */
function WebSocketLivePage() {
  const { currencies, loading: currenciesLoading } = useCurrencies('us');
  const [selectedSymbols, setSelectedSymbols] = useState(['AAPL', 'MSFT', 'GOOGL']);
  const [selectorValue, setSelectorValue] = useState('');

  const {
    connectionState,
    connectionId,
    prices,
    error,
    subscribedSymbols,
    isConnected,
    connect,
    disconnect,
    subscribe,
    unsubscribe,
  } = useWebSocket({
    symbols: selectedSymbols,
    autoConnect: true,
    reconnectInterval: 5000,
    maxReconnectAttempts: 5,
  });

  // Subscribe to new symbols when selection changes
  useEffect(() => {
    if (isConnected && selectedSymbols.length > 0) {
      const normalizedSelected = selectedSymbols.map((s) =>
        s.toUpperCase().replace('-', '_')
      );
      const toSubscribe = normalizedSelected.filter(
        (s) => !subscribedSymbols.includes(s)
      );
      if (toSubscribe.length > 0) {
        subscribe(toSubscribe);
      }
    }
  }, [selectedSymbols, isConnected, subscribedSymbols, subscribe]);

  const handleAddSymbol = (symbol) => {
    if (symbol && !selectedSymbols.includes(symbol)) {
      setSelectedSymbols((prev) => [...prev, symbol]);
    }
    // Reset selector to placeholder
    setSelectorValue('');
  };

  const handleRemoveSymbol = (symbol) => {
    setSelectedSymbols((prev) => prev.filter((s) => s !== symbol));
    unsubscribe([symbol]);
  };

  const getConnectionStatusClass = () => {
    switch (connectionState) {
      case ConnectionState.CONNECTED:
        return 'status-connected';
      case ConnectionState.CONNECTING:
        return 'status-connecting';
      case ConnectionState.ERROR:
        return 'status-error';
      default:
        return 'status-disconnected';
    }
  };

  const getConnectionStatusText = () => {
    switch (connectionState) {
      case ConnectionState.CONNECTED:
        return 'Connected';
      case ConnectionState.CONNECTING:
        return 'Connecting...';
      case ConnectionState.ERROR:
        return 'Error';
      default:
        return 'Disconnected';
    }
  };

  const formatPrice = (price) => {
    if (price === null || price === undefined) return '-';
    return typeof price === 'number' ? price.toFixed(2) : price;
  };

  const formatChange = (change, changePercent) => {
    if (change === null || change === undefined) return '-';
    const sign = change >= 0 ? '+' : '';
    const percent = changePercent ? ` (${sign}${changePercent.toFixed(2)}%)` : '';
    return `${sign}${change.toFixed(2)}${percent}`;
  };

  const getChangeClass = (change) => {
    if (change === null || change === undefined) return '';
    return change >= 0 ? 'positive' : 'negative';
  };

  // Sort prices by symbol
  const sortedPrices = useMemo(() => {
    return Object.entries(prices)
      .filter(([symbol]) => selectedSymbols.some(
        (s) => s.toUpperCase().replace('-', '_') === symbol
      ))
      .sort(([a], [b]) => a.localeCompare(b));
  }, [prices, selectedSymbols]);

  if (currenciesLoading) {
    return <LoadingSpinner message="Loading currencies..." />;
  }

  return (
    <div className="page websocket-live-page">
      <div className="page-header">
        <h2>WebSocket Live Prices</h2>
        <p>Real-time stock prices via WebSocket connection</p>
      </div>

      {/* Connection Status */}
      <div className="connection-status">
        <div className={`status-indicator ${getConnectionStatusClass()}`}>
          <span className="status-dot"></span>
          <span className="status-text">{getConnectionStatusText()}</span>
        </div>
        {connectionId && (
          <span className="connection-id">ID: {connectionId}</span>
        )}
        <div className="connection-controls">
          {!isConnected ? (
            <button onClick={connect} className="btn btn-connect">
              Connect
            </button>
          ) : (
            <button onClick={disconnect} className="btn btn-disconnect">
              Disconnect
            </button>
          )}
        </div>
      </div>

      {error && <ErrorMessage message={error} />}

      {/* Symbol Selection */}
      <div className="controls">
        <div className="symbol-selector">
          <CurrencySelector
            currencies={currencies}
            selected={selectorValue}
            onChange={handleAddSymbol}
            loading={currenciesLoading}
            placeholder="-- Add symbol --"
            label="Add Symbol:"
          />
        </div>
        <div className="selected-symbols">
          {selectedSymbols.map((symbol) => (
            <span key={symbol} className="symbol-tag">
              {symbol}
              <button
                onClick={() => handleRemoveSymbol(symbol)}
                className="remove-btn"
                title="Remove"
              >
                x
              </button>
            </span>
          ))}
        </div>
      </div>

      {/* Subscribed Symbols Info */}
      <div className="subscription-info">
        <span>Subscribed to {subscribedSymbols.length} symbols</span>
      </div>

      {/* Price Table */}
      <div className="prices-container">
        {sortedPrices.length === 0 ? (
          <div className="no-data">
            <p>No price data yet.</p>
            <p className="hint">
              {isConnected
                ? 'Waiting for price updates...'
                : 'Connect to start receiving prices'}
            </p>
          </div>
        ) : (
          <table className="prices-table">
            <thead>
              <tr>
                <th>Symbol</th>
                <th>Price</th>
                <th>Change</th>
                <th>Bid</th>
                <th>Ask</th>
                <th>Last Update</th>
              </tr>
            </thead>
            <tbody>
              {sortedPrices.map(([symbol, data]) => (
                <tr key={symbol} className="price-row">
                  <td className="symbol-cell">{symbol}</td>
                  <td className="price-cell">${formatPrice(data.price)}</td>
                  <td className={`change-cell ${getChangeClass(data.change)}`}>
                    {formatChange(data.change, data.change_percent)}
                  </td>
                  <td className="bid-cell">${formatPrice(data.bid)}</td>
                  <td className="ask-cell">${formatPrice(data.ask)}</td>
                  <td className="timestamp-cell">
                    {data.lastUpdate
                      ? new Date(data.lastUpdate).toLocaleTimeString()
                      : '-'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {/* Stats */}
      <div className="ws-stats">
        <div className="stat">
          <span className="stat-label">Connection:</span>
          <span className="stat-value">{connectionState}</span>
        </div>
        <div className="stat">
          <span className="stat-label">Symbols:</span>
          <span className="stat-value">{subscribedSymbols.length}</span>
        </div>
        <div className="stat">
          <span className="stat-label">Prices Received:</span>
          <span className="stat-value">{Object.keys(prices).length}</span>
        </div>
      </div>
    </div>
  );
}

export default WebSocketLivePage;
