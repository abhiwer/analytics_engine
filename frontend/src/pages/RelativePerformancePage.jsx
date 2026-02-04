import React, { useEffect, useMemo, useState } from 'react';
import { ErrorMessage, LoadingSpinner, StockChart } from '../components';
import { useHistoricData, useSymbolOverview, useByCategory, useSector, useIndustry, useMarketcap } from '../hooks';
import useRelativePerformance from '../hooks/useRelativePerformance';
import './RelativePerformancePage.css';

export default function RelativePerformancePage() {
  const [input, setInput] = useState('AAPL');
  const [symbol, setSymbol] = useState('AAPL');
  const [days, setDays] = useState(90);

  const { data: overview, loading: overviewLoading, error: overviewError } = useSymbolOverview(symbol);
  const startDate = useMemo(() => {
    const cutoff = new Date();
    cutoff.setDate(cutoff.getDate() - days);
    return cutoff.toISOString();
  }, [days]);
  const useFull = days >= 365;
  const { data: historicData, loading: historicLoading, error: historicError } = useHistoricData(
    symbol,
    { full: useFull, limit: 1000, start_date: startDate }
  );

  const categorySummaryParams = useMemo(() => ({
    view: overview?.category_view,
    days
  }), [overview?.category_view, days]);
  const { data: categorySummary } = useByCategory('agg3y-summary', overview?.category_view || '', categorySummaryParams);

  const sectorSummaryParams = useMemo(() => ({
    sector: overview?.sector,
    days,
    maxSymbols: 200
  }), [overview?.sector, days]);
  const { data: sectorSummary } = useSector('summary', sectorSummaryParams);

  const industrySummaryParams = useMemo(() => ({
    industry: overview?.industry_key || overview?.industry,
    days,
    maxSymbols: 200
  }), [overview?.industry_key, overview?.industry, days]);
  const { data: industrySummary } = useIndustry('summary', industrySummaryParams);

  const marketcapSummaryParams = useMemo(() => ({
    bucket: overview?.marketcap_bucket,
    days,
    maxSymbols: 200
  }), [overview?.marketcap_bucket, days]);
  const { data: marketcapSummary } = useMarketcap('summary', marketcapSummaryParams);

  const { data: rollingData, loading: rollingLoading } = useRelativePerformance('rolling', { symbol });
  const { data: sectorRankings } = useRelativePerformance('rankings', {
    group: 'sector',
    value: overview?.sector,
    days,
    limit: 10
  });
  const { data: industryRankings } = useRelativePerformance('rankings', {
    group: 'industry',
    value: overview?.industry,
    days,
    limit: 10
  });
  const { data: marketcapRankings } = useRelativePerformance('rankings', {
    group: 'marketcap',
    value: overview?.marketcap_bucket,
    days,
    limit: 10
  });
  const { data: sectorOutperformance } = useRelativePerformance('outperformance', {
    group: 'sector',
    value: overview?.sector,
    days,
    limit: 10
  });
  const { data: industryOutperformance } = useRelativePerformance('outperformance', {
    group: 'industry',
    value: overview?.industry,
    days,
    limit: 10
  });
  const { data: marketcapOutperformance } = useRelativePerformance('outperformance', {
    group: 'marketcap',
    value: overview?.marketcap_bucket,
    days,
    limit: 10
  });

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

  const formatPercent = (value) => {
    if (value === null || value === undefined) return '—';
    return `${Number(value).toFixed(2)}%`;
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

  const indexedSeries = useMemo(() => {
    const symbolDates = historicData?.dates || [];
    const symbolClose = historicData?.close || [];
    if (!symbolDates.length) return { dates: [], symbol: [], overlays: [] };

    const symbolMap = new Map(symbolDates.map((date, idx) => [dateKey(date), symbolClose[idx]]));
    const dates = symbolDates.filter((date) => {
      const parsed = new Date(date);
      return !Number.isNaN(parsed.getTime()) && parsed >= new Date(startDate);
    });
    const symbol = dates.map((date) => symbolMap.get(dateKey(date)) ?? null);

    const indexSeries = (values) => {
      const base = values.find((value) => value !== null && value !== undefined);
      if (!base) return values.map(() => null);
      return values.map((value) => value === null || value === undefined ? null : (value / base) * 100);
    };

    const overlays = [];
    const addOverlay = (rows, label, color) => {
      if (!Array.isArray(rows) || !rows.length) return;
      const map = new Map(rows.map((row) => [dateKey(row.date), row.avg_close ?? null]));
      const values = dates.map((date) => map.get(dateKey(date)) ?? null);
      overlays.push({ label, data: indexSeries(values), color, dashed: true });
    };

    addOverlay(categorySummary?.overall, `${overview?.sector || 'Category'} Avg`, '#111827');
    addOverlay(sectorSummary?.overall, `${overview?.sector || 'Sector'} Avg`, '#0f766e');
    addOverlay(industrySummary?.overall, `${overview?.industry || 'Industry'} Avg`, '#7c3aed');
    addOverlay(marketcapSummary?.overall, `${overview?.marketcap_bucket || 'Market Cap'} Avg`, '#f97316');

    return {
      dates,
      symbol: indexSeries(symbol),
      overlays
    };
  }, [historicData, startDate, categorySummary, sectorSummary, industrySummary, marketcapSummary, overview]);

  return (
    <div className="page page-wide relative-page">
      <div className="relative-header">
        <div>
          <h2>Relative Performance</h2>
          <p>Compare a symbol versus its category, sector, industry, and market cap.</p>
        </div>
        <form className="relative-search" onSubmit={handleSubmit}>
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Enter symbol (e.g. AAPL)"
          />
          <button type="submit">Load</button>
        </form>
      </div>

      <div className="relative-controls">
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

      {(overviewLoading || historicLoading || rollingLoading) && (
        <LoadingSpinner message="Loading relative performance data..." />
      )}
      {overviewError && <ErrorMessage message="Error loading symbol overview." />}
      {historicError && <ErrorMessage message="Error loading historic data." />}

      {indexedSeries.dates.length > 0 && (
        <div className="chart-container">
          <StockChart
            dates={indexedSeries.dates}
            prices={indexedSeries.symbol}
            compareSeries={indexedSeries.overlays}
            title={`${symbol} - Indexed Performance`}
            color="#2563eb"
            valueLabel="Indexed"
            valueFormatter={formatPercent}
          />
        </div>
      )}

      {rollingData?.returns && (
        <div className="rolling-grid">
          {Object.entries(rollingData.returns).map(([label, value]) => (
            <div key={label} className="rolling-card">
              <span>{label}</span>
              <strong>{formatPercent(value)}</strong>
            </div>
          ))}
        </div>
      )}

      <div className="ranking-grid">
        <RankingTable title="Sector Leaders" rows={sectorRankings?.top || []} />
        <RankingTable title="Sector Laggards" rows={sectorRankings?.bottom || []} />
        <RankingTable title="Industry Leaders" rows={industryRankings?.top || []} />
        <RankingTable title="Industry Laggards" rows={industryRankings?.bottom || []} />
        <RankingTable title="Market Cap Leaders" rows={marketcapRankings?.top || []} />
        <RankingTable title="Market Cap Laggards" rows={marketcapRankings?.bottom || []} />
      </div>

      <div className="ranking-grid">
        <DeltaTable title="Sector Outperformance" rows={sectorOutperformance?.top || []} />
        <DeltaTable title="Sector Underperformance" rows={sectorOutperformance?.bottom || []} />
        <DeltaTable title="Industry Outperformance" rows={industryOutperformance?.top || []} />
        <DeltaTable title="Industry Underperformance" rows={industryOutperformance?.bottom || []} />
        <DeltaTable title="Market Cap Outperformance" rows={marketcapOutperformance?.top || []} />
        <DeltaTable title="Market Cap Underperformance" rows={marketcapOutperformance?.bottom || []} />
      </div>
    </div>
  );
}

function RankingTable({ title, rows }) {
  return (
    <div className="ranking-card">
      <h3>{title}</h3>
      {rows.length === 0 ? (
        <p className="ranking-empty">No data.</p>
      ) : (
        <div className="ranking-table">
          {rows.map((row) => (
            <div key={row.symbol} className="ranking-row">
              <span className="ranking-symbol">{row.symbol}</span>
              <span className={row.return_pct >= 0 ? 'ranking-up' : 'ranking-down'}>
                {row.return_pct.toFixed(2)}%
              </span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

function DeltaTable({ title, rows }) {
  return (
    <div className="ranking-card">
      <h3>{title}</h3>
      {rows.length === 0 ? (
        <p className="ranking-empty">No data.</p>
      ) : (
        <div className="ranking-table">
          {rows.map((row) => (
            <div key={row.symbol} className="ranking-row">
              <span className="ranking-symbol">{row.symbol}</span>
              <span className={row.delta_pct >= 0 ? 'ranking-up' : 'ranking-down'}>
                {row.delta_pct.toFixed(2)}%
              </span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
