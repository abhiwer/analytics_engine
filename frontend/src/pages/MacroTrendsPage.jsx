import React, { useEffect, useMemo, useState } from 'react';
import { ErrorMessage, LoadingSpinner, StockChart } from '../components';
import { useSector, useMarketcap } from '../hooks';
import './MacroTrendsPage.css';

export default function MacroTrendsPage() {
  const [selectedSector, setSelectedSector] = useState('');
  const [selectedMarketcap, setSelectedMarketcap] = useState('');
  const [days, setDays] = useState(90);

  // Fetch available options
  const { data: sectors, loading: sectorsLoading } = useSector('sectors');
  const { data: marketcaps, loading: marketcapsLoading } = useMarketcap('buckets');

  // Set defaults when data loads
  useEffect(() => {
    if (!selectedSector && sectors?.length > 0) {
      setSelectedSector(sectors[0]);
    }
  }, [selectedSector, sectors]);

  useEffect(() => {
    if (!selectedMarketcap && marketcaps?.length > 0) {
      setSelectedMarketcap(marketcaps[0]);
    }
  }, [selectedMarketcap, marketcaps]);

  // Fetch sector summary
  const sectorParams = useMemo(() => ({
    sector: selectedSector,
    days,
    maxSymbols: 200
  }), [selectedSector, days]);
  const { data: sectorData, loading: sectorLoading, error: sectorError } = useSector('summary', sectorParams);

  // Fetch marketcap summary
  const marketcapParams = useMemo(() => ({
    bucket: selectedMarketcap,
    days,
    maxSymbols: 200
  }), [selectedMarketcap, days]);
  const { data: marketcapData, loading: marketcapLoading, error: marketcapError } = useMarketcap('summary', marketcapParams);

  const ranges = [
    { label: '30D', value: 30 },
    { label: '3M', value: 90 },
    { label: '6M', value: 180 },
    { label: '1Y', value: 365 },
    { label: '2Y', value: 730 },
  ];

  const formatValue = (value) => {
    if (value === null || value === undefined) return '—';
    return Number(value).toLocaleString(undefined, { maximumFractionDigits: 2 });
  };

  const formatPercent = (value) => {
    if (value === null || value === undefined) return '—';
    const sign = value >= 0 ? '+' : '';
    return `${sign}${value.toFixed(2)}%`;
  };

  const dateKey = (value) => {
    const date = value instanceof Date ? value : new Date(value);
    if (Number.isNaN(date.getTime())) return String(value);
    return date.toISOString().slice(0, 10);
  };

  // Combined comparison series
  const comparisonSeries = useMemo(() => {
    const sectorRows = Array.isArray(sectorData?.overall) ? sectorData.overall : [];
    const marketcapRows = Array.isArray(marketcapData?.overall) ? marketcapData.overall : [];

    if (!sectorRows.length && !marketcapRows.length) {
      return { dates: [], sector: [], marketcap: [] };
    }

    // Get all unique dates
    const allDates = new Set();
    sectorRows.forEach(row => allDates.add(dateKey(row.date)));
    marketcapRows.forEach(row => allDates.add(dateKey(row.date)));
    const dates = [...allDates].sort();

    // Build maps
    const sectorMap = new Map(sectorRows.map(row => [dateKey(row.date), row.avg_close]));
    const marketcapMap = new Map(marketcapRows.map(row => [dateKey(row.date), row.avg_close]));

    // Align data
    const sectorValues = dates.map(d => sectorMap.get(d) ?? null);
    const marketcapValues = dates.map(d => marketcapMap.get(d) ?? null);

    return { dates, sector: sectorValues, marketcap: marketcapValues };
  }, [sectorData, marketcapData]);

  // Indexed comparison (percent change from start)
  const indexedSeries = useMemo(() => {
    const { dates, sector, marketcap } = comparisonSeries;
    if (!dates.length) return { dates: [], sector: [], marketcap: [] };

    const indexSeries = (values) => {
      const base = values.find(v => v !== null && v !== undefined);
      if (!base) return values.map(() => null);
      return values.map(v => v === null || v === undefined ? null : ((v / base) - 1) * 100);
    };

    return {
      dates,
      sector: indexSeries(sector),
      marketcap: indexSeries(marketcap)
    };
  }, [comparisonSeries]);

  // Calculate change metrics
  const getChange = (values) => {
    if (!values || values.length < 2) return null;
    const first = values.find(v => v !== null);
    const last = [...values].reverse().find(v => v !== null);
    if (!first || !last) return null;
    return ((last - first) / first) * 100;
  };

  const sectorChange = getChange(comparisonSeries.sector);
  const marketcapChange = getChange(comparisonSeries.marketcap);

  const isLoading = sectorsLoading || marketcapsLoading || sectorLoading || marketcapLoading;

  return (
    <div className="page page-wide macro-trends-page">
      <div className="macro-header">
        <div>
          <h2>Macro Trends</h2>
          <p>Compare sector performance against market cap bucket trends.</p>
        </div>
      </div>

      <div className="macro-controls">
        <div className="filter-field">
          <label>Sector</label>
          <select
            value={selectedSector}
            onChange={(e) => setSelectedSector(e.target.value)}
            disabled={sectorsLoading}
          >
            {sectors?.map(s => (
              <option key={s} value={s}>{s}</option>
            ))}
          </select>
        </div>

        <div className="filter-field">
          <label>Market Cap</label>
          <select
            value={selectedMarketcap}
            onChange={(e) => setSelectedMarketcap(e.target.value)}
            disabled={marketcapsLoading}
          >
            {marketcaps?.map(m => (
              <option key={m} value={m}>{m}</option>
            ))}
          </select>
        </div>

        <div className="filter-field">
          <label>Period</label>
          <div className="range-tabs" role="tablist">
            {ranges.map(range => (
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

      {isLoading && <LoadingSpinner message="Loading trend data..." />}
      {sectorError && <ErrorMessage message={sectorError} />}
      {marketcapError && <ErrorMessage message={marketcapError} />}

      {!isLoading && comparisonSeries.dates.length > 0 && (
        <>
          <div className="macro-metrics">
            <div className={`metric-card ${sectorChange >= 0 ? 'up' : 'down'}`}>
              <span className="metric-label">{selectedSector} Sector</span>
              <span className="metric-value">{formatPercent(sectorChange)}</span>
              <span className="metric-period">{days} day change</span>
            </div>
            <div className={`metric-card ${marketcapChange >= 0 ? 'up' : 'down'}`}>
              <span className="metric-label">{selectedMarketcap} Cap</span>
              <span className="metric-value">{formatPercent(marketcapChange)}</span>
              <span className="metric-period">{days} day change</span>
            </div>
            <div className={`metric-card ${(sectorChange - marketcapChange) >= 0 ? 'up' : 'down'}`}>
              <span className="metric-label">Relative Performance</span>
              <span className="metric-value">{formatPercent(sectorChange - marketcapChange)}</span>
              <span className="metric-period">Sector vs Market Cap</span>
            </div>
          </div>

          <div className="chart-section">
            <h3>Absolute Price Comparison</h3>
            <div className="chart-container">
              <StockChart
                dates={comparisonSeries.dates}
                prices={comparisonSeries.sector}
                comparePrices={comparisonSeries.marketcap}
                compareLabel={`${selectedMarketcap} Avg`}
                title={`${selectedSector} vs ${selectedMarketcap}`}
                color="#0f766e"
                valueLabel="Avg Close"
                valueFormatter={formatValue}
              />
            </div>
          </div>

          <div className="chart-section">
            <h3>Indexed Performance (% Change)</h3>
            <div className="chart-container">
              <StockChart
                dates={indexedSeries.dates}
                prices={indexedSeries.sector}
                comparePrices={indexedSeries.marketcap}
                compareLabel={`${selectedMarketcap} Cap`}
                title={`${selectedSector} vs ${selectedMarketcap} - Indexed`}
                color="#2563eb"
                valueLabel="Change %"
                valueFormatter={formatPercent}
              />
            </div>
          </div>
        </>
      )}

      {!isLoading && comparisonSeries.dates.length === 0 && (
        <div className="no-data">
          <p>No trend data available for the selected options.</p>
        </div>
      )}
    </div>
  );
}
