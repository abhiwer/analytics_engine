import React, { useEffect, useMemo, useState } from 'react'
import useByCategory from '../hooks/useByCategory'
import { LoadingSpinner, ErrorMessage, StockChart } from '../components'
import ByCategoryTable from '../components/ByCategoryTable'
import './ByCategoryPage.css'

export default function ByCategoryPage() {
  const [category, setCategory] = useState('')
  const [symbol, setSymbol] = useState('')
  const [days, setDays] = useState(30)
  const [activeChart, setActiveChart] = useState(null)
  const maxDays = 3650
  const { data: viewsData, loading: viewsLoading } = useByCategory('agg3y-views')
  const viewList = Array.isArray(viewsData?.views) ? viewsData.views : []
  const defaultView = viewList[0]?.name || ''
  const activeView = category || defaultView

  const queryParams = useMemo(() => ({
    view: activeView,
    symbol: symbol || null,
    limit: 100,
    offset: 0
  }), [activeView, symbol])

  const { data, loading, error } = useByCategory('agg3y', activeView, queryParams)
  const results = Array.isArray(data?.data) ? data.data : []
  const summaryParams = useMemo(() => ({
    view: activeView,
    days: Math.min(days, maxDays)
  }), [activeView, days, maxDays])
  const { data: summaryData, loading: summaryLoading } = useByCategory('agg3y-summary', activeView, summaryParams)
  const overallSeries = Array.isArray(summaryData?.overall) ? summaryData.overall : []
  const subcategorySeries = summaryData?.by_subcategory || {}
  const overallMap = useMemo(() => {
    const map = new Map()
    for (const row of overallSeries) {
      map.set(row.date, row.avg_close)
    }
    return map
  }, [overallSeries])

  useEffect(() => {
    if (!category && defaultView) {
      setCategory(defaultView)
    }
  }, [category, defaultView])

  useEffect(() => {
    if (days > maxDays) {
      setDays(maxDays)
    }
  }, [days, maxDays])

  const ranges = [
    { label: '30D', value: 30 },
    { label: '3M', value: 90 },
    { label: '6M', value: 180 },
    { label: '1Y', value: 365 },
    { label: '2Y', value: 730 },
    { label: '5Y', value: 1825 },
    { label: '10Y', value: 3650 },
  ]

  const formatValue = (value) => {
    if (value === null || value === undefined) return '—'
    return Number(value).toLocaleString(undefined, { maximumFractionDigits: 2 })
  }

  const getChangeBadge = (series) => {
    if (!series || series.length < 2) return null
    const first = series[0]?.avg_close
    const last = series[series.length - 1]?.avg_close
    if (!first || !last) return null
    const change = ((last - first) / first) * 100
    return {
      value: `${change >= 0 ? '+' : ''}${change.toFixed(2)}%`,
      positive: change >= 0
    }
  }

  const overallBadge = getChangeBadge(overallSeries)
  const overallLast = overallSeries[overallSeries.length - 1]?.avg_close

  return (
    <div className="page page-wide bycategory-page">
      <div className="filters">
        <div className="filter-field">
          <label htmlFor="category-input">Category</label>
          <select
            id="category-input"
            value={activeView}
            onChange={(e) => setCategory(e.target.value)}
            disabled={viewsLoading || viewList.length === 0}
          >
            {viewList.length === 0 && <option value="">Loading categories...</option>}
            {viewList.map((view) => (
              <option key={view.name} value={view.name}>
                {view.label}
              </option>
            ))}
          </select>
        </div>
        <div className="filter-field">
          <label htmlFor="range-select">Range</label>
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
          <label htmlFor="symbol-input">Symbol</label>
          <input
            id="symbol-input"
            value={symbol}
            onChange={(e) => setSymbol(e.target.value)}
            placeholder="AAPL"
          />
        </div>
      </div>

      {(loading || viewsLoading || summaryLoading) && <LoadingSpinner message="Loading category data..." />}
      {error && <ErrorMessage message="Error loading category data." />}
      {!loading && !error && (
        <>
          {overallSeries.length > 0 && (
            <div className="chart-container">
              <div className="chart-meta">
                <div className="chart-meta-left">
                  {overallBadge && (
                    <span className={`change-pill ${overallBadge.positive ? 'up' : 'down'}`}>
                      {overallBadge.value}
                    </span>
                  )}
                </div>
                <div className="chart-meta-right">
                  <span className="value-pill">{formatValue(overallLast)}</span>
                </div>
              </div>
                <StockChart
                  dates={overallSeries.map((row) => row.date)}
                  prices={overallSeries.map((row) => row.avg_close)}
                  title={`Average Close (${ranges.find((range) => range.value === days)?.label || `${days}D`})`}
                  color="#0f766e"
                  valueLabel="Avg Close"
                  valueFormatter={formatValue}
                />
            </div>
          )}

          {Object.keys(subcategorySeries).length > 0 && (
            <div className="subcategory-grid">
              {Object.entries(subcategorySeries).map(([name, series], index) => {
                const dates = series.map((row) => row.date)
                const prices = series.map((row) => row.avg_close)
                const comparePrices = dates.map((date) => overallMap.get(date) ?? null)
                const badge = getChangeBadge(series)
                const lastValue = series[series.length - 1]?.avg_close
                const chartPayload = {
                  name,
                  dates,
                  prices,
                  comparePrices,
                  color: index % 2 === 0 ? '#f97316' : '#0ea5e9'
                }
                return (
                  <button
                    type="button"
                    className="chart-container chart-button"
                    key={name}
                    onClick={() => setActiveChart(chartPayload)}
                  >
                    <div className="chart-meta">
                      <div className="chart-meta-left">
                        {badge && (
                          <span className={`change-pill ${badge.positive ? 'up' : 'down'}`}>
                            {badge.value}
                          </span>
                        )}
                      </div>
                      <div className="chart-meta-right">
                        <span className="value-pill">{formatValue(lastValue)}</span>
                      </div>
                    </div>
                    <StockChart
                      dates={dates}
                      prices={prices}
                      comparePrices={comparePrices}
                      compareLabel="Category Avg"
                      title={`Subcategory: ${name}`}
                      color={chartPayload.color}
                      valueLabel="Avg Close"
                      valueFormatter={formatValue}
                    />
                  </button>
                )
              })}
            </div>
          )}

          <ByCategoryTable data={results} />
        </>
      )}

      {activeChart && (
        <div className="chart-modal" onClick={() => setActiveChart(null)}>
          <div className="chart-modal-content" onClick={(event) => event.stopPropagation()}>
            <div className="chart-modal-header">
              <h3>Subcategory: {activeChart.name}</h3>
              <button type="button" onClick={() => setActiveChart(null)}>
                Close
              </button>
            </div>
            <StockChart
              dates={activeChart.dates}
              prices={activeChart.prices}
              comparePrices={activeChart.comparePrices}
              compareLabel="Category Avg"
              title="Average Close"
              color={activeChart.color}
              height={520}
              valueLabel="Avg Close"
              valueFormatter={formatValue}
            />
          </div>
        </div>
      )}
    </div>
  )
}
