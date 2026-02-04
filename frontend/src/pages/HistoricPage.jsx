import { useState, useEffect, useMemo } from 'react';
import { StockChart, CurrencySelector, LoadingSpinner, ErrorMessage } from '../components';
import { useCurrencies, useHistoricData } from '../hooks';
import { utilsApi } from '../api';
import './HistoricPage.css';

function HistoricPage() {
  const [selectedCategory, setSelectedCategory] = useState('us');
  const { currencies, categories, loading: currenciesLoading, refetch } = useCurrencies(selectedCategory);
  const [selectedCurrency, setSelectedCurrency] = useState('AAPL');
  const [days, setDays] = useState(7);
  
  const startDate = useMemo(() => {
    const cutoff = new Date();
    cutoff.setDate(cutoff.getDate() - days);
    return cutoff.toISOString();
  }, [days]);
  const endDate = useMemo(() => new Date().toISOString(), [days]);
  const useFull = days >= 365;
  const { data, loading, error, refetch: refetchData } = useHistoricData(
    selectedCurrency,
    { full: useFull, limit: 1000, start_date: startDate, end_date: endDate }
  );

  const ranges = [
    { label: '7D', value: 7 },
    { label: '30D', value: 30 },
    { label: '3M', value: 90 },
    { label: '6M', value: 180 },
    { label: '1Y', value: 365 },
    { label: '2Y', value: 730 },
    { label: '5Y', value: 1825 },
    { label: '10Y', value: 3650 },
  ];

  // Update currency list when category changes
  const handleCategoryChange = async (category) => {
    setSelectedCategory(category);
    try {
      const data = await utilsApi.getCurrencies(category);
      if (data.currencies.length > 0) {
        setSelectedCurrency(data.currencies[0]);
      }
    } catch (err) {
      console.error('Failed to fetch currencies for category:', err);
    }
    refetch(category);
  };

  const handleCurrencyChange = (currency) => {
    setSelectedCurrency(currency);
  };

  // Set initial currency when currencies load
  useEffect(() => {
    if (currencies.length > 0 && !currencies.includes(selectedCurrency)) {
      setSelectedCurrency(currencies[0]);
    }
  }, [currencies, selectedCurrency]);

  if (currenciesLoading && currencies.length === 0) {
    return <LoadingSpinner message="Loading currencies..." />;
  }

  return (
    <div className="page historic-page">
      <div className="page-header">
        <h2>📊 Historic Data</h2>
        <p>View historical stock and crypto price data</p>
      </div>

      <CurrencySelector
        currencies={currencies}
        selected={selectedCurrency}
        onChange={handleCurrencyChange}
        loading={loading}
        categories={categories}
        selectedCategory={selectedCategory}
        onCategoryChange={handleCategoryChange}
        showCategories={true}
      />

      <div className="historic-controls">
        <div className="filter-field">
          <label>Range</label>
          <div className="range-tabs" role="tablist" aria-label="Date range">
            {ranges.map((range) => (
              <button
                key={range.value}
                type="button"
                className={days === range.value ? 'active' : ''}
                onClick={() => setDays(range.value)}
              >
                {range.label}
              </button>
            ))}
          </div>
        </div>
      </div>

      {loading && <LoadingSpinner message="Loading chart data..." />}
      
      {error && <ErrorMessage message={error} onRetry={refetchData} />}
      
      {!loading && !error && data.dates.length > 0 && (
        <div className="chart-container">
          <StockChart
            dates={data.dates.filter((date) => {
              const parsed = new Date(date);
              if (Number.isNaN(parsed.getTime())) return false;
              return parsed >= new Date(startDate);
            })}
            prices={data.dates
              .map((date, index) => ({ date, close: data.close[index] }))
              .filter(({ date }) => {
                const parsed = new Date(date);
                if (Number.isNaN(parsed.getTime())) return false;
                return parsed >= new Date(startDate);
              })
              .map(({ close }) => close)}
            title={`${selectedCurrency} - Historic Price`}
            color="#3b82f6"
          />
        </div>
      )}

      {!loading && !error && data.dates.length === 0 && (
        <div className="no-data">
          <p>No data available for {selectedCurrency}</p>
          <small>Try updating the database from the Admin panel</small>
        </div>
      )}
    </div>
  );
}

export default HistoricPage;
