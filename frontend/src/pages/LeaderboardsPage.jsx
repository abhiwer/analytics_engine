import React, { useEffect, useMemo, useState } from 'react';
import { ErrorMessage, LoadingSpinner } from '../components';
import Heatmap from '../components/Heatmap';
import { useLeaderboards } from '../hooks/useLeaderboards';
import { useSector, useIndustry, useMarketcap } from '../hooks';
import './LeaderboardsPage.css';

export default function LeaderboardsPage() {
  const [groupBy, setGroupBy] = useState('sector');
  const [selectedGroup, setSelectedGroup] = useState('');
  const [window, setWindow] = useState('1D');

  // Fetch available groups
  const { data: sectors } = useSector('sectors');
  const { data: industries } = useIndustry('industries');
  const { data: marketcaps } = useMarketcap('buckets');

  // Get heatmap data
  const { data: heatmapData, loading: heatmapLoading, error: heatmapError, refetch: refetchHeatmap } = useLeaderboards('heatmap', { groupBy });

  // Get best/worst for selected group
  const bestWorstParams = useMemo(() => ({
    group: groupBy === 'marketcap' ? 'marketcap' : groupBy,
    value: selectedGroup,
    window,
    limit: 10
  }), [groupBy, selectedGroup, window]);
  const { data: bestWorstData, loading: bestWorstLoading } = useLeaderboards('best-worst', bestWorstParams);

  // Set default selected group when data loads
  useEffect(() => {
    if (!selectedGroup && heatmapData?.groups?.length > 0) {
      setSelectedGroup(heatmapData.groups[0].name);
    }
  }, [selectedGroup, heatmapData]);

  const handleGroupClick = (group) => {
    setSelectedGroup(group.name);
  };

  const windows = [
    { label: '1D', value: '1D' },
    { label: '1W', value: '1W' },
    { label: '1M', value: '1M' },
    { label: '3M', value: '3M' },
    { label: '6M', value: '6M' },
    { label: '1Y', value: '1Y' },
  ];

  const formatPercent = (value) => {
    if (value === null || value === undefined) return '—';
    const sign = value >= 0 ? '+' : '';
    return `${sign}${value.toFixed(2)}%`;
  };

  const formatPrice = (value) => {
    if (value === null || value === undefined) return '—';
    return `$${Number(value).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  };

  return (
    <div className="page page-wide leaderboards-page">
      <div className="leaderboards-header">
        <div>
          <h2>Leaderboards & Heatmap</h2>
          <p>View best/worst performers and market heatmap by sector, industry, or market cap.</p>
        </div>
        <button className="refresh-button" onClick={refetchHeatmap}>
          Refresh
        </button>
      </div>

      <div className="leaderboards-controls">
        <div className="filter-field">
          <label>Group By</label>
          <select value={groupBy} onChange={(e) => { setGroupBy(e.target.value); setSelectedGroup(''); }}>
            <option value="sector">Sector</option>
            <option value="industry">Industry</option>
          </select>
        </div>

        <div className="filter-field">
          <label>Time Window</label>
          <div className="range-tabs" role="tablist">
            {windows.map((w) => (
              <button
                key={w.value}
                type="button"
                className={window === w.value ? 'active' : ''}
                onClick={() => setWindow(w.value)}
              >
                {w.label}
              </button>
            ))}
          </div>
        </div>
      </div>

      {heatmapLoading && <LoadingSpinner message="Loading heatmap data..." />}
      {heatmapError && <ErrorMessage message={heatmapError} />}

      {!heatmapLoading && !heatmapError && heatmapData && (
        <div className="heatmap-section">
          <Heatmap
            groups={heatmapData.groups}
            onGroupClick={handleGroupClick}
            title={`Live Change by ${groupBy === 'sector' ? 'Sector' : 'Industry'}`}
          />
        </div>
      )}

      {selectedGroup && (
        <div className="leaderboards-detail">
          <h3>
            {selectedGroup} - Top Performers ({window})
          </h3>

          {bestWorstLoading && <LoadingSpinner message="Loading rankings..." />}

          {!bestWorstLoading && bestWorstData && (
            <div className="leaderboards-grid">
              <div className="leaderboard-card best">
                <h4>Best Performers</h4>
                <div className="leaderboard-table">
                  {bestWorstData.best?.map((item, idx) => (
                    <div key={item.symbol} className="leaderboard-row">
                      <span className="leaderboard-rank">{idx + 1}</span>
                      <span className="leaderboard-symbol">{item.symbol}</span>
                      <span className="leaderboard-price">{formatPrice(item.end_price)}</span>
                      <span className="leaderboard-change up">{formatPercent(item.return_pct)}</span>
                    </div>
                  ))}
                  {(!bestWorstData.best || bestWorstData.best.length === 0) && (
                    <p className="leaderboard-empty">No data available</p>
                  )}
                </div>
              </div>

              <div className="leaderboard-card worst">
                <h4>Worst Performers</h4>
                <div className="leaderboard-table">
                  {bestWorstData.worst?.map((item, idx) => (
                    <div key={item.symbol} className="leaderboard-row">
                      <span className="leaderboard-rank">{idx + 1}</span>
                      <span className="leaderboard-symbol">{item.symbol}</span>
                      <span className="leaderboard-price">{formatPrice(item.end_price)}</span>
                      <span className="leaderboard-change down">{formatPercent(item.return_pct)}</span>
                    </div>
                  ))}
                  {(!bestWorstData.worst || bestWorstData.worst.length === 0) && (
                    <p className="leaderboard-empty">No data available</p>
                  )}
                </div>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
