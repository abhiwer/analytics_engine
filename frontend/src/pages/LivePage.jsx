import { useState } from 'react';
import { StockChart, CurrencySelector, LoadingSpinner, ErrorMessage } from '../components';
import { useCurrencies, useLiveData } from '../hooks';
import './LivePage.css';

function LivePage() {
  const { currencies, loading: currenciesLoading } = useCurrencies('us');
  const [selectedCurrency, setSelectedCurrency] = useState('AAPL');
  
  const tableName = selectedCurrency.replace('-', '_');
  const { data, loading, error, refetch } = useLiveData(tableName, false);

  const handleCurrencyChange = (currency) => {
    setSelectedCurrency(currency);
  };

  if (currenciesLoading) {
    return <LoadingSpinner message="Loading currencies..." />;
  }

  return (
    <div className="page live-page">
      <div className="page-header">
        <h2>Live Data</h2>
        <p>View live stock price data from database</p>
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
      </div>

      {loading && <LoadingSpinner message="Loading live data..." />}
      
      {error && <ErrorMessage message={error} onRetry={refetch} />}
      
      {!loading && !error && data.dates.length > 0 && (
        <div className="chart-container">
          <StockChart
            dates={data.dates}
            prices={data.close}
            title={`${selectedCurrency} - Live Price`}
            color="#10b981"
          />
        </div>
      )}

      {!loading && !error && data.dates.length === 0 && (
        <div className="no-data">
          <p>No live data available for {selectedCurrency}</p>
        </div>
      )}
    </div>
  );
}

export default LivePage;
