import { useState, useEffect } from 'react';
import { useAlerts } from '../hooks/useAlerts';
import './AlertsPage.css';

function AlertsPage() {
  const [deviationThreshold, setDeviationThreshold] = useState(5.0);
  const [volumeThreshold, setVolumeThreshold] = useState(2.0);
  const [symbol, setSymbol] = useState('');
  const [searchSymbol, setSearchSymbol] = useState('');
  const [view, setView] = useState('all'); // 'all' or 'symbol'

  const { data: allAlerts, loading: allLoading, error: allError, refetch: refetchAll } = useAlerts('all', {
    deviationThreshold,
    volumeThreshold,
    limit: 100,
  });

  const { data: symbolAlerts, loading: symbolLoading, error: symbolError, refetch: refetchSymbol } = useAlerts('symbol', {
    symbol: searchSymbol,
  });

  const handleSymbolSearch = (e) => {
    e.preventDefault();
    setSearchSymbol(symbol.toUpperCase());
    setView('symbol');
  };

  const getSeverityClass = (severity) => {
    switch (severity) {
      case 'high': return 'alert-high';
      case 'medium': return 'alert-medium';
      case 'low': return 'alert-low';
      default: return '';
    }
  };

  const getTypeIcon = (type) => {
    switch (type) {
      case 'price_deviation': return '📈';
      case 'volume_spike': return '📊';
      default: return '⚠️';
    }
  };

  const formatTimestamp = (ts) => {
    if (!ts) return '';
    const date = new Date(ts);
    return date.toLocaleString();
  };

  return (
    <div className="alerts-page">
      <h1>🔔 Alerts & Anomalies</h1>
      <p className="page-description">
        Real-time detection of price deviations and volume spikes across all sectors.
      </p>

      <div className="alerts-controls">
        <div className="view-tabs">
          <button
            className={view === 'all' ? 'active' : ''}
            onClick={() => setView('all')}
          >
            All Alerts
          </button>
          <button
            className={view === 'symbol' ? 'active' : ''}
            onClick={() => setView('symbol')}
          >
            Symbol Alerts
          </button>
        </div>

        {view === 'all' && (
          <div className="threshold-controls">
            <label>
              Price Deviation %:
              <input
                type="number"
                min="0.1"
                max="50"
                step="0.5"
                value={deviationThreshold}
                onChange={(e) => setDeviationThreshold(parseFloat(e.target.value))}
              />
            </label>
            <label>
              Volume Multiplier:
              <input
                type="number"
                min="1.1"
                max="10"
                step="0.1"
                value={volumeThreshold}
                onChange={(e) => setVolumeThreshold(parseFloat(e.target.value))}
              />
            </label>
            <button onClick={refetchAll} className="refresh-btn">
              🔄 Refresh
            </button>
          </div>
        )}

        {view === 'symbol' && (
          <form onSubmit={handleSymbolSearch} className="symbol-search">
            <input
              type="text"
              placeholder="Enter symbol (e.g., AAPL)"
              value={symbol}
              onChange={(e) => setSymbol(e.target.value)}
            />
            <button type="submit">Search</button>
          </form>
        )}
      </div>

      {view === 'all' && (
        <div className="alerts-section">
          {allLoading && <p className="loading">Loading alerts...</p>}
          {allError && <p className="error">Error: {allError}</p>}

          {allAlerts && (
            <>
              <div className="alerts-summary">
                <span className="total-count">
                  {allAlerts.total_alerts} total alerts
                </span>
                <span className="thresholds">
                  (Deviation ≥ {allAlerts.deviation_threshold}%, Volume ≥ {allAlerts.volume_threshold}x)
                </span>
              </div>

              <div className="alerts-list">
                {allAlerts.alerts?.length === 0 && (
                  <p className="no-alerts">No alerts match the current thresholds.</p>
                )}

                {allAlerts.alerts?.map((alert, idx) => (
                  <div key={idx} className={`alert-card ${getSeverityClass(alert.severity)}`}>
                    <div className="alert-header">
                      <span className="alert-icon">{getTypeIcon(alert.type)}</span>
                      <span className="alert-symbol">{alert.symbol}</span>
                      <span className={`alert-severity ${alert.severity}`}>
                        {alert.severity.toUpperCase()}
                      </span>
                    </div>
                    <div className="alert-message">{alert.message}</div>
                    <div className="alert-details">
                      <span className="alert-sector">{alert.sector}</span>
                      {alert.details && (
                        <>
                          <span className="alert-price">
                            ${alert.details.price?.toFixed(2)}
                          </span>
                          <span className={`alert-change ${alert.details.change_pct >= 0 ? 'positive' : 'negative'}`}>
                            {alert.details.change_pct >= 0 ? '+' : ''}{alert.details.change_pct?.toFixed(2)}%
                          </span>
                        </>
                      )}
                    </div>
                    <div className="alert-timestamp">
                      {formatTimestamp(alert.timestamp)}
                    </div>
                  </div>
                ))}
              </div>
            </>
          )}
        </div>
      )}

      {view === 'symbol' && (
        <div className="symbol-alerts-section">
          {!searchSymbol && (
            <p className="prompt">Enter a symbol to view its alerts.</p>
          )}

          {symbolLoading && <p className="loading">Loading alerts for {searchSymbol}...</p>}
          {symbolError && <p className="error">Error: {symbolError}</p>}

          {symbolAlerts && (
            <>
              <div className="symbol-info">
                <h2>{symbolAlerts.symbol}</h2>
                <div className="symbol-meta">
                  <span>Sector: {symbolAlerts.sector || 'N/A'}</span>
                  <span>Industry: {symbolAlerts.industry || 'N/A'}</span>
                </div>
              </div>

              <div className="alerts-count">
                {symbolAlerts.alerts_count} active alert{symbolAlerts.alerts_count !== 1 ? 's' : ''}
              </div>

              <div className="alerts-list">
                {symbolAlerts.alerts?.length === 0 && (
                  <p className="no-alerts">No alerts for {symbolAlerts.symbol}.</p>
                )}

                {symbolAlerts.alerts?.map((alert, idx) => (
                  <div key={idx} className={`alert-card ${getSeverityClass(alert.severity)}`}>
                    <div className="alert-header">
                      <span className="alert-icon">{getTypeIcon(alert.type)}</span>
                      <span className="alert-type">{alert.type.replace('_', ' ')}</span>
                      <span className={`alert-severity ${alert.severity}`}>
                        {alert.severity.toUpperCase()}
                      </span>
                    </div>
                    <div className="alert-context">{alert.context}</div>
                    <div className="alert-message">{alert.message}</div>
                    {alert.details && (
                      <div className="alert-details-expanded">
                        {alert.type === 'price_deviation' && (
                          <>
                            <div>Price: ${alert.details.price?.toFixed(2)}</div>
                            <div>Change: {alert.details.change_pct?.toFixed(2)}%</div>
                            <div>Group Avg: {alert.details.group_avg_pct?.toFixed(2)}%</div>
                            <div>Delta: {alert.details.delta_pct?.toFixed(2)}%</div>
                          </>
                        )}
                        {alert.type === 'volume_spike' && (
                          <>
                            <div>Volume: {(alert.details.volume / 1e6).toFixed(2)}M</div>
                            <div>Avg Volume: {(alert.details.avg_volume / 1e6).toFixed(2)}M</div>
                            <div>Ratio: {alert.details.volume_ratio?.toFixed(1)}x</div>
                          </>
                        )}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </>
          )}
        </div>
      )}
    </div>
  );
}

export default AlertsPage;
