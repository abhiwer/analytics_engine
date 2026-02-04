import { useState, useEffect } from 'react';
import { StockChart, CurrencySelector, LoadingSpinner, ErrorMessage } from '../components';
import { useCurrencies, useLiveData } from '../hooks';
import './RealtimePage.css';

function RealtimePage() {
  const { currencies, loading: currenciesLoading } = useCurrencies('us');
  const [selectedCurrency, setSelectedCurrency] = useState('AAPL');
  const [autoRefresh, setAutoRefresh] = useState(false);
  
  const { data, loading, error, refetch } = useLiveData(selectedCurrency, true);

  // Auto refresh every 30 seconds when enabled
  useEffect(() => {
    let interval;
    if (autoRefresh) {
      interval = setInterval(() => {
        refetch();
      }, 30000);
    }
    return () => clearInterval(interval);
  }, [autoRefresh, refetch]);

  const handleCurrencyChange = (currency) => {
    setSelectedCurrency(currency);
  };

  if (currenciesLoading) {
    return <LoadingSpinner message="Loading currencies..." />;
  }

  return (
    <div className="page realtime-page">
      <div className="page-header">
        <h2>Realtime Data</h2>
        <p>View real-time stock price data directly from market</p>
      </div>

      <div className="controls">
        <CurrencySelector
          currencies={currencies}
          selected={selectedCurrency}
          onChange={handleCurrencyChange}
          loading={loading}
        />
        <button onClick={refetch} className="refresh-btn" disabled={loading}>
          🔄 Refresh
        </button>
        <label className="auto-refresh">
          <input
            type="checkbox"
            checked={autoRefresh}
            onChange={(e) => setAutoRefresh(e.target.checked)}
          />
          Auto-refresh (30s)
        </label>
      </div>

      {loading && <LoadingSpinner message="Fetching realtime data..." />}
      
      {error && <ErrorMessage message={error} onRetry={refetch} />}
      
      {!loading && !error && data.dates.length > 0 && (
        <div className="chart-container">
          <StockChart
            dates={data.dates}
            prices={data.close}
            title={`${selectedCurrency} - Realtime Price`}
            color="#f59e0b"
          />
        </div>
      )}

      {!loading && !error && data.dates.length === 0 && (
        <div className="no-data">
          <p>No realtime data available for {selectedCurrency}</p>
          <p className="hint">Market might be closed</p>
        </div>
      )}
    </div>
  );
}

export default RealtimePage;
