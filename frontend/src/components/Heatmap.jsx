import React from 'react';
import './Heatmap.css';

/**
 * Heatmap component for displaying grouped performance data
 */
function Heatmap({ groups, onGroupClick, onSymbolClick, title }) {
  if (!groups || groups.length === 0) {
    return <div className="heatmap-empty">No heatmap data available</div>;
  }

  const getColorClass = (changePct) => {
    if (changePct === null || changePct === undefined) return 'neutral';
    if (changePct >= 3) return 'strong-up';
    if (changePct >= 1) return 'up';
    if (changePct >= 0) return 'slight-up';
    if (changePct >= -1) return 'slight-down';
    if (changePct >= -3) return 'down';
    return 'strong-down';
  };

  const formatPercent = (value) => {
    if (value === null || value === undefined) return '—';
    const sign = value >= 0 ? '+' : '';
    return `${sign}${value.toFixed(2)}%`;
  };

  return (
    <div className="heatmap">
      {title && <h3 className="heatmap-title">{title}</h3>}
      <div className="heatmap-grid">
        {groups.map((group) => (
          <div
            key={group.name}
            className={`heatmap-cell ${getColorClass(group.avg_change_pct)}`}
            onClick={() => onGroupClick && onGroupClick(group)}
            role="button"
            tabIndex={0}
          >
            <div className="heatmap-cell-name">{group.name}</div>
            <div className="heatmap-cell-value">{formatPercent(group.avg_change_pct)}</div>
            <div className="heatmap-cell-meta">
              {group.symbol_count} symbols
              <span className="heatmap-cell-ratio">
                ({group.positive_count}/{group.negative_count})
              </span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

export default Heatmap;
