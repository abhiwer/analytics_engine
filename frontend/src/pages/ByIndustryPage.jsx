import React, { useEffect, useMemo, useState } from 'react';
import { LoadingSpinner, ErrorMessage, StockChart } from '../components';
import { useHistoricData } from '../hooks';
import useIndustry from '../hooks/useIndustry';
import './ByIndustryPage.css';

export default function ByIndustryPage() {
  const [industry, setIndustry] = useState('');
  const [days, setDays] = useState(30);
  const [symbol, setSymbol] = useState('');
  const [activeChart, setActiveChart] = useState(null);

  const { data: industryData, loading: industriesLoading } = useIndustry('industries');
  const industries = Array.isArray(industryData?.industries) ? industryData.industries : [];
  const defaultIndustry = industries[0] || '';

  useEffect(() => {
    if (!industry && defaultIndustry) {
      setIndustry(defaultIndustry);
    }
  }, [industry, defaultIndustry]);

  const symbolsParams = useMemo(() => ({ industry }), [industry]);
  const { data: symbolsData } = useIndustry('symbols', symbolsParams);
  const symbols = Array.isArray(symbolsData?.symbols) ? symbolsData.symbols : [];

  useEffect(() => {
    if (!symbol && symbols.length > 0) {
      setSymbol(symbols[0]);
    }
  }, [symbol, symbols]);

  const summaryParams = useMemo(() => ({
    industry,
    days,
    maxSymbols: 200
  }), [industry, days]);
  const { data: summaryData, loading: summaryLoading, error: summaryError } = useIndustry('summary', summaryParams);
  const overallSeries = Array.isArray(summaryData?.overall) ? summaryData.overall : [];

  const { data: symbolData, loading: symbolLoading, error: symbolError } = useHistoricData(symbol);

  const ranges = [
    { label: '30D', value: 30 },
    { label: '3M', value: 90 },
    { label: '6M', value: 180 },
    { label: '1Y', value: 365 },
    { label: '2Y', value: 730 },
    { label: '5Y', value: 1825 },
    { label: '10Y', value: 3650 },
  ];

  const formatValue = (value) => {
    if (value === null || value === undefined) return '—';
    return Number(value).toLocaleString(undefined, { maximumFractionDigits: 2 });
  };

  const getChangeBadge = (series, valueKey = 'avg_close') => {
    if (!series || series.length < 2) return null;
    const first = series[0]?.[valueKey];
    const last = series[series.length - 1]?.[valueKey];
    if (!first || !last) return null;
    const change = ((last - first) / first) * 100;
    return {
      value: `${change >= 0 ? '+' : ''}${change.toFixed(2)}%`,
      positive: change >= 0
    };
  };

  const overallBadge = getChangeBadge(overallSeries, 'avg_close');
  const overallLast = overallSeries[overallSeries.length - 1]?.avg_close;
  const symbolBadge = getChangeBadge(
    symbolData?.dates?.map((date, index) => ({
      date,
      close: symbolData.close?.[index]
    })),
    'close'
  );
  const symbolLast = symbolData?.close?.[symbolData.close.length - 1];

  return (
    <div className="page page-wide industry-page">
      <div className="filters">
        <div className="filter-field">
          <label htmlFor="industry-select">Industry</label>
          <select
            id="industry-select"
            value={industry}
            onChange={(e) => setIndustry(e.target.value)}
            disabled={industriesLoading || industries.length === 0}
          >
            {industries.length === 0 && <option value="">Loading industries...</option>}
            {industries.map((item) => (
              <option key={item} value={item}>
                {item}
              </option>
            ))}
          </select>
        </div>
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
        <div className="filter-field">
          <label htmlFor="symbol-select">Symbol</label>
          <select
            id="symbol-select"
            value={symbol}
            onChange={(e) => setSymbol(e.target.value)}
            disabled={symbols.length === 0}
          >
            {symbols.length === 0 && <option value="">Loading symbols...</option>}
            {symbols.map((item) => (
              <option key={item} value={item}>
                {item}
              </option>
            ))}
          </select>
        </div>
      </div>

      {(summaryLoading || symbolLoading || industriesLoading) && (
        <LoadingSpinner message="Loading industry data..." />
      )}
      {summaryError && <ErrorMessage message="Error loading industry summary." />}
      {symbolError && <ErrorMessage message="Error loading symbol data." />}

      {!summaryLoading && !summaryError && overallSeries.length > 0 && (
        <button
          type="button"
          className="chart-button chart-container"
          onClick={() => setActiveChart({
            title: `Industry Avg Close (${days}D)`,
            dates: overallSeries.map((row) => row.date),
            values: overallSeries.map((row) => row.avg_close),
            color: '#0f766e',
            label: 'Avg Close'
          })}
        >
          <div className="chart-meta">
            <div>
              <h3>Industry Avg Close</h3>
              <p>{days} day range</p>
            </div>
            <div className="chart-meta-pills">
              {overallBadge && (
                <span className={`change-pill ${overallBadge.positive ? 'up' : 'down'}`}>
                  {overallBadge.value}
                </span>
              )}
              {overallLast !== undefined && (
                <span className="value-pill">{formatValue(overallLast)}</span>
              )}
            </div>
          </div>
          <StockChart
            dates={overallSeries.map((row) => row.date)}
            prices={overallSeries.map((row) => row.avg_close)}
            title={`Industry Avg Close (${days}D)`}
            color="#0f766e"
            valueLabel="Avg Close"
            valueFormatter={formatValue}
          />
        </button>
      )}

      {!symbolLoading && !symbolError && symbolData?.dates?.length > 0 && (
        <button
          type="button"
          className="chart-button chart-container"
          onClick={() => setActiveChart({
            title: `${symbol} - Historic Price`,
            dates: symbolData.dates,
            values: symbolData.close,
            color: '#0ea5e9',
            label: 'Close'
          })}
        >
          <div className="chart-meta">
            <div>
              <h3>{symbol} Price</h3>
              <p>Historic close</p>
            </div>
            <div className="chart-meta-pills">
              {symbolBadge && (
                <span className={`change-pill ${symbolBadge.positive ? 'up' : 'down'}`}>
                  {symbolBadge.value}
                </span>
              )}
              {symbolLast !== undefined && (
                <span className="value-pill">{formatValue(symbolLast)}</span>
              )}
            </div>
          </div>
          <StockChart
            dates={symbolData.dates}
            prices={symbolData.close}
            title={`${symbol} - Historic Price`}
            color="#0ea5e9"
            valueLabel="Close"
            valueFormatter={formatValue}
          />
        </button>
      )}

      {activeChart && (
        <div className="chart-modal" role="dialog" aria-modal="true">
          <div className="chart-modal-content">
            <div className="chart-modal-header">
              <h3>{activeChart.title}</h3>
              <button type="button" onClick={() => setActiveChart(null)}>
                Close
              </button>
            </div>
            <StockChart
              dates={activeChart.dates}
              prices={activeChart.values}
              title={activeChart.title}
              color={activeChart.color}
              valueLabel={activeChart.label}
              valueFormatter={formatValue}
            />
          </div>
        </div>
      )}
    </div>
  );
}
