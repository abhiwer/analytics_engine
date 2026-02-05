import React, { useEffect, useMemo, useState } from 'react';
import { ErrorMessage, LoadingSpinner, StockChart } from '../components';
import { useHistoricData, useSymbolOverview, useSector, useIndustry, useMarketcap } from '../hooks';
import { liveApi } from '../api';
import './SymbolPage.css';

export default function SymbolPage() {
  const [input, setInput] = useState('AAPL');
  const [symbol, setSymbol] = useState('AAPL');
  const [days, setDays] = useState(90);
  const [quote, setQuote] = useState(null);
  const [quoteError, setQuoteError] = useState(null);
  const [quoteLoading, setQuoteLoading] = useState(false);

  const {
    data: overview,
    loading: overviewLoading,
    error: overviewError,
    peers,
    peersLoading,
    peersError,
    refetchPeers
  } = useSymbolOverview(symbol);
  const startDate = useMemo(() => {
    const cutoff = new Date();
    cutoff.setDate(cutoff.getDate() - days);
    return cutoff.toISOString();
  }, [days]);
  const { data: historicData, loading: historicLoading, error: historicError } = useHistoricData(
    symbol,
    { full: true, limit: 1000, start_date: startDate }
  );
  const sectorSummaryParams = useMemo(() => ({
    sector: overview?.sector,
    days,
    maxSymbols: 200
  }), [overview?.sector, days]);
  const { data: sectorSummary, loading: sectorLoading, error: sectorError } = useSector('summary', sectorSummaryParams);
  const industrySummaryParams = useMemo(() => ({
    industry: overview?.industry_key || overview?.industry,
    days,
    maxSymbols: 200
  }), [overview?.industry_key, overview?.industry, days]);
  const { data: industrySummary, loading: industryLoading, error: industryError } = useIndustry('summary', industrySummaryParams);
  const marketcapSummaryParams = useMemo(() => ({
    bucket: overview?.marketcap_bucket,
    days,
    maxSymbols: 200
  }), [overview?.marketcap_bucket, days]);
  const { data: marketcapSummary, loading: marketcapLoading, error: marketcapError } = useMarketcap('summary', marketcapSummaryParams);

  useEffect(() => {
    let mounted = true;
    const fetchQuote = async () => {
      if (!symbol) return;
      try {
        setQuoteLoading(true);
        const data = await liveApi.getQuote(symbol);
        if (mounted) {
          setQuote(data);
          setQuoteError(null);
        }
      } catch (err) {
        if (mounted) {
          setQuoteError(err.message || 'Failed to load live quote');
        }
      } finally {
        if (mounted) {
          setQuoteLoading(false);
        }
      }
    };
    fetchQuote();
    return () => {
      mounted = false;
    };
  }, [symbol]);

  useEffect(() => {
    refetchPeers(days, 20);
  }, [days, refetchPeers]);

  const handleSubmit = (event) => {
    event.preventDefault();
    const next = input.trim().toUpperCase();
    if (next) {
      setSymbol(next);
    }
  };

  const formatValue = (value) => {
    if (value === null || value === undefined) return '—';
    return Number(value).toLocaleString(undefined, { maximumFractionDigits: 2 });
  };

  const ranges = [
    { label: '30D', value: 30 },
    { label: '3M', value: 90 },
    { label: '6M', value: 180 },
    { label: '1Y', value: 365 },
    { label: '2Y', value: 730 },
    { label: '5Y', value: 1825 },
    { label: '10Y', value: 3650 },
  ];

  const dateKey = (value) => {
    const date = value instanceof Date ? value : new Date(value);
    if (Number.isNaN(date.getTime())) return String(value);
    return date.toISOString().slice(0, 10);
  };

  const filteredSymbolSeries = useMemo(() => {
    if (!historicData?.dates?.length) return { dates: [], close: [] };
    const cutoff = new Date();
    cutoff.setDate(cutoff.getDate() - days);
    const dates = [];
    const close = [];
    for (let i = 0; i < historicData.dates.length; i += 1) {
      const date = new Date(historicData.dates[i]);
      if (!Number.isNaN(date.getTime()) && date >= cutoff) {
        dates.push(historicData.dates[i]);
        close.push(historicData.close[i]);
      }
    }
    return { dates, close };
  }, [historicData, days]);

  const comparisonSeries = useMemo(() => {
    const rows = Array.isArray(sectorSummary?.overall) ? sectorSummary.overall : [];
    if (!rows.length || !filteredSymbolSeries.dates.length) {
      return { dates: [], symbol: [], compare: [] };
    }
    const symbolMap = new Map(
      filteredSymbolSeries.dates.map((date, index) => [dateKey(date), filteredSymbolSeries.close[index]])
    );
    const dates = rows.map((row) => row.date);
    const symbol = dates.map((date) => symbolMap.get(dateKey(date)) ?? null);
    const compare = rows.map((row) => row.avg_close ?? null);

    return {
      dates,
      symbol,
      compare
    };
  }, [sectorSummary, filteredSymbolSeries]);

  const industryComparisonSeries = useMemo(() => {
    const rows = Array.isArray(industrySummary?.overall) ? industrySummary.overall : [];
    if (!rows.length || !filteredSymbolSeries.dates.length) {
      return { dates: [], symbol: [], compare: [] };
    }
    const symbolMap = new Map(
      filteredSymbolSeries.dates.map((date, index) => [dateKey(date), filteredSymbolSeries.close[index]])
    );
    const dates = rows.map((row) => row.date);
    const symbol = dates.map((date) => symbolMap.get(dateKey(date)) ?? null);
    const compare = rows.map((row) => row.avg_close ?? null);

    return {
      dates,
      symbol,
      compare
    };
  }, [industrySummary, filteredSymbolSeries]);

  const marketcapComparisonSeries = useMemo(() => {
    const rows = Array.isArray(marketcapSummary?.overall) ? marketcapSummary.overall : [];
    if (!rows.length || !filteredSymbolSeries.dates.length) {
      return { dates: [], symbol: [], compare: [] };
    }
    const symbolMap = new Map(
      filteredSymbolSeries.dates.map((date, index) => [dateKey(date), filteredSymbolSeries.close[index]])
    );
    const dates = rows.map((row) => row.date);
    const symbol = dates.map((date) => symbolMap.get(dateKey(date)) ?? null);
    const compare = rows.map((row) => row.avg_close ?? null);

    return {
      dates,
      symbol,
      compare
    };
  }, [marketcapSummary, filteredSymbolSeries]);

  const overlaySeries = useMemo(() => {
    if (!filteredSymbolSeries.dates.length) return [];
    const mapSeries = (rows) => {
      const map = new Map();
      rows.forEach((row) => map.set(dateKey(row.date), row.avg_close ?? null));
      return filteredSymbolSeries.dates.map((date) => map.get(dateKey(date)) ?? null);
    };

    const series = [];
    if (Array.isArray(sectorSummary?.overall) && sectorSummary.overall.length) {
      series.push({
        label: `${overview?.sector || 'Sector'} Avg`,
        data: mapSeries(sectorSummary.overall),
        color: '#111827',
        dashed: true,
      });
    }
    if (Array.isArray(industrySummary?.overall) && industrySummary.overall.length) {
      series.push({
        label: `${overview?.industry || 'Industry'} Avg`,
        data: mapSeries(industrySummary.overall),
        color: '#7c3aed',
        dashed: true,
      });
    }
    if (Array.isArray(marketcapSummary?.overall) && marketcapSummary.overall.length) {
      series.push({
        label: `${overview?.marketcap_bucket || 'Market Cap'} Avg`,
        data: mapSeries(marketcapSummary.overall),
        color: '#f97316',
        dashed: true,
      });
    }
    return series;
  }, [filteredSymbolSeries.dates, overview?.sector, overview?.industry, overview?.marketcap_bucket, sectorSummary, industrySummary, marketcapSummary]);

  const badges = useMemo(() => ([
    { label: 'Sector', value: overview?.sector },
    { label: 'Industry', value: overview?.industry },
    { label: 'Market Cap', value: overview?.marketcap_bucket },
    { label: 'Category View', value: overview?.category_view },
  ]), [overview]);

  return (
    <div className="page page-wide symbol-page">
      <div className="symbol-header">
        <div>
          <h2>Symbol 360</h2>
          <p>Overview, context, and performance for a single symbol.</p>
        </div>
        <form className="symbol-search" onSubmit={handleSubmit}>
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Enter symbol (e.g. AAPL)"
          />
          <button type="submit">Load</button>
        </form>
      </div>

      {(overviewLoading || historicLoading || quoteLoading || sectorLoading || industryLoading || marketcapLoading || peersLoading) && (
        <LoadingSpinner message="Loading symbol data..." />
      )}
      {overviewError && <ErrorMessage message="Error loading symbol overview." />}
      {historicError && <ErrorMessage message="Error loading historic data." />}
      {quoteError && <ErrorMessage message="Error loading live quote." />}
      {sectorError && <ErrorMessage message="Error loading sector comparison." />}
      {industryError && <ErrorMessage message="Error loading industry comparison." />}
      {marketcapError && <ErrorMessage message="Error loading marketcap comparison." />}
      {peersError && <ErrorMessage message="Error loading peer list." />}

      <div className="symbol-grid">
        <div className="symbol-card">
          <h3>Profile</h3>
          <div className="symbol-meta">
            <span className="symbol-code">{symbol}</span>
            {overview?.name && <span className="symbol-name">{overview.name}</span>}
          </div>
          <div className="badge-grid">
            {badges.map((badge) => (
              <div key={badge.label} className="badge-item">
                <span>{badge.label}</span>
                <strong>{badge.value || '—'}</strong>
              </div>
            ))}
          </div>
        </div>

        <div className="symbol-card">
          <h3>Live Snapshot</h3>
          <div className="snapshot-grid">
            <div>
              <span>Price</span>
              <strong>{formatValue(quote?.price || quote?.last || quote?.regularMarketPrice)}</strong>
            </div>
            <div>
              <span>Change</span>
              <strong>{formatValue(quote?.change)}</strong>
            </div>
            <div>
              <span>Change %</span>
              <strong>{quote?.change_percent ?? quote?.changePercent ?? '—'}</strong>
            </div>
            <div>
              <span>Volume</span>
              <strong>{formatValue(quote?.volume)}</strong>
            </div>
            <div>
              <span>Market Cap</span>
              <strong>{formatValue(quote?.market_cap)}</strong>
            </div>
            <div>
              <span>PE Ratio</span>
              <strong>{formatValue(quote?.pe_ratio)}</strong>
            </div>
          </div>
        </div>
      </div>

      <div className="symbol-controls">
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

      {filteredSymbolSeries.dates.length > 0 && (
        <div className="chart-container">
          <StockChart
            dates={filteredSymbolSeries.dates}
            prices={filteredSymbolSeries.close}
            compareSeries={overlaySeries}
            title={`${symbol} - Historic Price`}
            color="#0f766e"
            valueLabel="Close"
            valueFormatter={formatValue}
          />
        </div>
      )}

      {comparisonSeries.dates.length > 0 && (
        <div className="chart-container">
          <StockChart
            dates={comparisonSeries.dates}
            prices={comparisonSeries.symbol}
            comparePrices={comparisonSeries.compare}
            compareLabel={`${overview?.sector || 'Sector'} Avg`}
            title={`${symbol} vs ${overview?.sector || 'Sector'}`}
            color="#0ea5e9"
            valueLabel="Close"
            valueFormatter={formatValue}
          />
        </div>
      )}

      {industryComparisonSeries.dates.length > 0 && (
        <div className="chart-container">
          <StockChart
            dates={industryComparisonSeries.dates}
            prices={industryComparisonSeries.symbol}
            comparePrices={industryComparisonSeries.compare}
            compareLabel={`${overview?.industry || 'Industry'} Avg`}
            title={`${symbol} vs ${overview?.industry || 'Industry'}`}
            color="#7c3aed"
            valueLabel="Close"
            valueFormatter={formatValue}
          />
        </div>
      )}

      {marketcapComparisonSeries.dates.length > 0 && (
        <div className="chart-container">
          <StockChart
            dates={marketcapComparisonSeries.dates}
            prices={marketcapComparisonSeries.symbol}
            comparePrices={marketcapComparisonSeries.compare}
            compareLabel={`${overview?.marketcap_bucket || 'Market Cap'} Avg`}
            title={`${symbol} vs ${overview?.marketcap_bucket || 'Market Cap'}`}
            color="#f97316"
            valueLabel="Close"
            valueFormatter={formatValue}
          />
        </div>
      )}

      {peers && (
        <div className="peer-grid">
          <div className="peer-card">
            <h3>Sector Peers ({overview?.sector || 'N/A'})</h3>
            <PeerTable
              rows={peers.sector || []}
              onSymbolClick={(sym) => {
                setInput(sym);
                setSymbol(sym);
              }}
            />
          </div>
          <div className="peer-card">
            <h3>Industry Peers ({overview?.industry || 'N/A'})</h3>
            <PeerTable
              rows={peers.industry || []}
              onSymbolClick={(sym) => {
                setInput(sym);
                setSymbol(sym);
              }}
            />
          </div>
          <div className="peer-card">
            <h3>Market Cap Peers ({overview?.marketcap_bucket || 'N/A'})</h3>
            <PeerTable
              rows={peers.marketcap || []}
              onSymbolClick={(sym) => {
                setInput(sym);
                setSymbol(sym);
              }}
            />
          </div>
        </div>
      )}
    </div>
  );
}

function PeerTable({ rows, onSymbolClick }) {
  const [sortBy, setSortBy] = useState('return_pct');
  const [sortOrder, setSortOrder] = useState('desc');

  const sortedRows = useMemo(() => {
    if (!rows.length) return [];
    const sorted = [...rows].sort((a, b) => {
      const aVal = a[sortBy] ?? 0;
      const bVal = b[sortBy] ?? 0;
      if (sortOrder === 'asc') return aVal - bVal;
      return bVal - aVal;
    });
    return sorted;
  }, [rows, sortBy, sortOrder]);

  const toggleSort = (field) => {
    if (sortBy === field) {
      setSortOrder(sortOrder === 'asc' ? 'desc' : 'asc');
    } else {
      setSortBy(field);
      setSortOrder('desc');
    }
  };

  if (!rows.length) {
    return <p className="peer-empty">No peer data available.</p>;
  }

  return (
    <div className="peer-table">
      <div className="peer-row peer-header">
        <span
          className="peer-header-cell sortable"
          onClick={() => toggleSort('symbol')}
          role="button"
          tabIndex={0}
        >
          Symbol {sortBy === 'symbol' && (sortOrder === 'asc' ? '↑' : '↓')}
        </span>
        <span
          className="peer-header-cell sortable"
          onClick={() => toggleSort('return_pct')}
          role="button"
          tabIndex={0}
        >
          Return {sortBy === 'return_pct' && (sortOrder === 'asc' ? '↑' : '↓')}
        </span>
        <span className="peer-header-cell">Range</span>
      </div>
      {sortedRows.map((row, idx) => (
        <div
          key={row.symbol}
          className={`peer-row ${onSymbolClick ? 'clickable' : ''}`}
          onClick={() => onSymbolClick && onSymbolClick(row.symbol)}
          role={onSymbolClick ? 'button' : undefined}
          tabIndex={onSymbolClick ? 0 : undefined}
        >
          <span className="peer-rank">{idx + 1}</span>
          <span className="peer-symbol">{row.symbol}</span>
          <span className={`peer-return ${row.return_pct >= 0 ? 'peer-up' : 'peer-down'}`}>
            <span className="peer-arrow">{row.return_pct >= 0 ? '▲' : '▼'}</span>
            {row.return_pct >= 0 ? '+' : ''}{row.return_pct.toFixed(2)}%
          </span>
          <span className="peer-range">
            {String(row.start_date).slice(0, 10)} → {String(row.end_date).slice(0, 10)}
          </span>
        </div>
      ))}
    </div>
  );
}
