import React from 'react';
import './CorrelationMatrix.css';

/**
 * CorrelationMatrix component for displaying correlation data
 */
function CorrelationMatrix({ symbols, matrix, onCellClick, title }) {
  if (!symbols || !matrix || symbols.length === 0) {
    return <div className="correlation-matrix-empty">No correlation data available</div>;
  }

  const getColorStyle = (value) => {
    if (value === null || value === undefined || isNaN(value)) {
      return { backgroundColor: '#f3f4f6', color: '#374151' };
    }

    // Green for positive, red for negative
    const intensity = Math.min(Math.abs(value), 1);

    if (value >= 0) {
      // Green gradient
      const green = Math.round(100 + intensity * 155);
      const red = Math.round(255 - intensity * 155);
      const blue = Math.round(255 - intensity * 155);
      return {
        backgroundColor: `rgb(${red}, ${green}, ${blue})`,
        color: intensity > 0.5 ? 'white' : '#111827'
      };
    } else {
      // Red gradient
      const red = Math.round(100 + intensity * 155);
      const green = Math.round(255 - intensity * 155);
      const blue = Math.round(255 - intensity * 155);
      return {
        backgroundColor: `rgb(${red}, ${green}, ${blue})`,
        color: intensity > 0.5 ? 'white' : '#111827'
      };
    }
  };

  const formatValue = (value) => {
    if (value === null || value === undefined || isNaN(value)) return '—';
    return value.toFixed(2);
  };

  return (
    <div className="correlation-matrix">
      {title && <h3 className="correlation-matrix-title">{title}</h3>}
      <div className="correlation-matrix-container">
        <div
          className="correlation-matrix-grid"
          style={{
            gridTemplateColumns: `80px repeat(${symbols.length}, 1fr)`,
            gridTemplateRows: `40px repeat(${symbols.length}, 1fr)`
          }}
        >
          {/* Empty corner */}
          <div className="correlation-cell header corner"></div>

          {/* Column headers */}
          {symbols.map((symbol) => (
            <div key={`col-${symbol}`} className="correlation-cell header col-header">
              <span className="symbol-label">{symbol}</span>
            </div>
          ))}

          {/* Rows */}
          {symbols.map((rowSymbol, rowIdx) => (
            <React.Fragment key={`row-${rowSymbol}`}>
              {/* Row header */}
              <div className="correlation-cell header row-header">
                <span className="symbol-label">{rowSymbol}</span>
              </div>

              {/* Data cells */}
              {symbols.map((colSymbol, colIdx) => {
                const value = matrix[rowIdx]?.[colIdx];
                const style = getColorStyle(value);
                const isDiagonal = rowIdx === colIdx;

                return (
                  <div
                    key={`${rowSymbol}-${colSymbol}`}
                    className={`correlation-cell data ${isDiagonal ? 'diagonal' : ''}`}
                    style={style}
                    onClick={() => !isDiagonal && onCellClick && onCellClick(rowSymbol, colSymbol, value)}
                    role={isDiagonal ? undefined : 'button'}
                    tabIndex={isDiagonal ? undefined : 0}
                    title={`${rowSymbol} vs ${colSymbol}: ${formatValue(value)}`}
                  >
                    {formatValue(value)}
                  </div>
                );
              })}
            </React.Fragment>
          ))}
        </div>
      </div>

      <div className="correlation-legend">
        <span className="legend-label">-1.0 (Negative)</span>
        <div className="legend-gradient"></div>
        <span className="legend-label">+1.0 (Positive)</span>
      </div>
    </div>
  );
}

export default CorrelationMatrix;
