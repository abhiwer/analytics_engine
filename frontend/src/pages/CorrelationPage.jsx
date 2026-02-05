import React, { useEffect, useMemo, useState } from 'react';
import { ErrorMessage, LoadingSpinner } from '../components';
import CorrelationMatrix from '../components/CorrelationMatrix';
import { useCorrelation } from '../hooks/useCorrelation';
import { useSector, useIndustry } from '../hooks';
import './CorrelationPage.css';

export default function CorrelationPage() {
  const [groupBy, setGroupBy] = useState('sector');
  const [selectedGroup, setSelectedGroup] = useState('');
  const [days, setDays] = useState(90);
  const [symbolInput, setSymbolInput] = useState('');
  const [searchSymbol, setSearchSymbol] = useState('');
  const [viewMode, setViewMode] = useState('matrix'); // 'matrix' or 'similar'

  // Fetch available groups
  const { data: sectors, loading: sectorsLoading } = useSector('sectors');
  const { data: industries, loading: industriesLoading } = useIndustry('industries');

  // Set default selected group
  useEffect(() => {
    if (!selectedGroup && sectors && sectors.length > 0) {
      setSelectedGroup(sectors[0]);
    }
  }, [selectedGroup, sectors]);

  // Fetch correlation matrix
  const matrixParams = useMemo(() => ({
    group: groupBy,
    value: selectedGroup,
    days,
    limit: 15
  }), [groupBy, selectedGroup, days]);
  const { data: matrixData, loading: matrixLoading, error: matrixError } = useCorrelation('matrix', matrixParams);

  // Fetch similar symbols
  const similarParams = useMemo(() => ({
    symbol: searchSymbol,
    days,
    limit: 15
  }), [searchSymbol, days]);
  const { data: similarData, loading: similarLoading, error: similarError } = useCorrelation('similar', similarParams);

  const handleSymbolSearch = (e) => {
    e.preventDefault();
    const symbol = symbolInput.trim().toUpperCase();
    if (symbol) {
      setSearchSymbol(symbol);
      setViewMode('similar');
    }
  };

  const handleCellClick = (symbol1, symbol2, correlation) => {
    console.log(`Correlation between ${symbol1} and ${symbol2}: ${correlation}`);
  };

  const availableGroups = groupBy === 'sector' ? sectors : industries;
  const groupsLoading = groupBy === 'sector' ? sectorsLoading : industriesLoading;

  const ranges = [
    { label: '30D', value: 30 },
    { label: '90D', value: 90 },
    { label: '180D', value: 180 },
    { label: '1Y', value: 365 },
  ];

  const formatCorrelation = (value) => {
    if (value === null || value === undefined) return '—';
    const sign = value >= 0 ? '+' : '';
    return `${sign}${value.toFixed(3)}`;
  };

  return (
    <div className="page page-wide correlation-page">
      <div className="correlation-header">
        <div>
          <h2>Correlation Analysis</h2>
          <p>Analyze price correlations between symbols within sectors or industries.</p>
        </div>
      </div>

      <div className="correlation-tabs">
        <button
          className={viewMode === 'matrix' ? 'active' : ''}
          onClick={() => setViewMode('matrix')}
        >
          Correlation Matrix
        </button>
        <button
          className={viewMode === 'similar' ? 'active' : ''}
          onClick={() => setViewMode('similar')}
        >
          Find Similar Symbols
        </button>
      </div>

      {viewMode === 'matrix' && (
        <>
          <div className="correlation-controls">
            <div className="filter-field">
              <label>Group By</label>
              <select
                value={groupBy}
                onChange={(e) => {
                  setGroupBy(e.target.value);
                  setSelectedGroup('');
                }}
              >
                <option value="sector">Sector</option>
                <option value="industry">Industry</option>
              </select>
            </div>

            <div className="filter-field">
              <label>{groupBy === 'sector' ? 'Sector' : 'Industry'}</label>
              <select
                value={selectedGroup}
                onChange={(e) => setSelectedGroup(e.target.value)}
                disabled={groupsLoading}
              >
                {groupsLoading && <option>Loading...</option>}
                {availableGroups?.map((group) => (
                  <option key={group} value={group}>{group}</option>
                ))}
              </select>
            </div>

            <div className="filter-field">
              <label>Period</label>
              <div className="range-tabs" role="tablist">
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

          {matrixLoading && <LoadingSpinner message="Calculating correlations..." />}
          {matrixError && <ErrorMessage message={matrixError} />}

          {!matrixLoading && !matrixError && matrixData && (
            <div className="matrix-section">
              <div className="matrix-info">
                <span>Symbols: {matrixData.symbols?.length || 0}</span>
                <span>Data Points: {matrixData.data_points || 0}</span>
              </div>
              <CorrelationMatrix
                symbols={matrixData.symbols}
                matrix={matrixData.matrix}
                onCellClick={handleCellClick}
                title={`${selectedGroup} Correlation Matrix`}
              />
            </div>
          )}
        </>
      )}

      {viewMode === 'similar' && (
        <>
          <div className="correlation-controls">
            <form className="symbol-search-form" onSubmit={handleSymbolSearch}>
              <div className="filter-field">
                <label>Symbol</label>
                <div className="search-input-group">
                  <input
                    type="text"
                    value={symbolInput}
                    onChange={(e) => setSymbolInput(e.target.value)}
                    placeholder="Enter symbol (e.g. AAPL)"
                  />
                  <button type="submit">Search</button>
                </div>
              </div>
            </form>

            <div className="filter-field">
              <label>Period</label>
              <div className="range-tabs" role="tablist">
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

          {similarLoading && <LoadingSpinner message="Finding similar symbols..." />}
          {similarError && <ErrorMessage message={similarError} />}

          {!similarLoading && !similarError && similarData && (
            <div className="similar-section">
              <div className="similar-header">
                <h3>Symbols Similar to {similarData.symbol}</h3>
                <span className="similar-meta">
                  Sector: {similarData.sector || 'N/A'} | Industry: {similarData.industry || 'N/A'}
                </span>
              </div>

              <div className="similar-list">
                {similarData.similar?.map((item, idx) => (
                  <div key={item.symbol} className="similar-item">
                    <span className="similar-rank">{idx + 1}</span>
                    <span className="similar-symbol">{item.symbol}</span>
                    <span className={`similar-correlation ${item.correlation >= 0 ? 'positive' : 'negative'}`}>
                      {formatCorrelation(item.correlation)}
                    </span>
                    <span className="similar-points">{item.data_points} pts</span>
                  </div>
                ))}
                {(!similarData.similar || similarData.similar.length === 0) && (
                  <p className="similar-empty">No similar symbols found</p>
                )}
              </div>
            </div>
          )}

          {!searchSymbol && !similarLoading && (
            <div className="similar-placeholder">
              <p>Enter a symbol above to find correlated stocks</p>
            </div>
          )}
        </>
      )}
    </div>
  );
}
