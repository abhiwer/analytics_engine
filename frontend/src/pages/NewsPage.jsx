import React, { useState, useEffect, useCallback } from 'react';
import { LoadingSpinner, ErrorMessage } from '../components';
import { analyticsApi } from '../api';
import './NewsPage.css';

export default function NewsPage() {
  const [activeTab, setActiveTab] = useState('overview');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  // Overview data
  const [stats, setStats] = useState(null);
  const [trending, setTrending] = useState([]);
  const [newsVolume, setNewsVolume] = useState([]);
  const [movers, setMovers] = useState([]);

  // News list data
  const [news, setNews] = useState([]);
  const [newsPagination, setNewsPagination] = useState(null);

  // Filters
  const [selectedSector, setSelectedSector] = useState('');
  const [selectedCategory, setSelectedCategory] = useState('');
  const [sectors, setSectors] = useState([]);
  const [categories, setCategories] = useState([]);
  const [periodDays, setPeriodDays] = useState(7);

  // Correlation data
  const [correlationSymbol, setCorrelationSymbol] = useState('');
  const [correlationData, setCorrelationData] = useState(null);
  const [correlationLoading, setCorrelationLoading] = useState(false);

  // Load initial data
  useEffect(() => {
    const loadInitialData = async () => {
      try {
        setLoading(true);
        const [statsRes, trendingRes, volumeRes, moversRes, sectorsRes, categoriesRes] = await Promise.all([
          analyticsApi.getStats(),
          analyticsApi.getTrending(10, periodDays),
          analyticsApi.getNewsVolumeBySector(periodDays),
          analyticsApi.getNewsDrivenMovers(periodDays, 3.0, 10),
          analyticsApi.getSectors(),
          analyticsApi.getCategories(),
        ]);

        setStats(statsRes);
        setTrending(trendingRes.topics || []);
        setNewsVolume(volumeRes.sectors || []);
        setMovers(moversRes.movers || []);
        setSectors(sectorsRes.sectors || []);
        setCategories(categoriesRes.categories || []);
        setError(null);
      } catch (err) {
        setError(err.message || 'Failed to load news data');
      } finally {
        setLoading(false);
      }
    };

    loadInitialData();
  }, [periodDays]);

  // Load news list
  const loadNews = useCallback(async (offset = 0) => {
    try {
      setLoading(true);
      const params = { limit: 20, offset };
      if (selectedCategory) params.category = selectedCategory;

      let result;
      if (selectedSector) {
        const sectorObj = sectors.find(s => s.name === selectedSector);
        if (sectorObj) {
          result = await analyticsApi.getNewsBySector(sectorObj.id, params);
        } else {
          result = await analyticsApi.getNews(params);
        }
      } else {
        result = await analyticsApi.getNews(params);
      }

      setNews(result.articles || []);
      setNewsPagination(result.pagination || null);
      setError(null);
    } catch (err) {
      setError(err.message || 'Failed to load news');
    } finally {
      setLoading(false);
    }
  }, [selectedSector, selectedCategory, sectors]);

  useEffect(() => {
    if (activeTab === 'news') {
      loadNews();
    }
  }, [activeTab, loadNews]);

  // Load correlation data
  const loadCorrelation = async () => {
    if (!correlationSymbol) return;
    try {
      setCorrelationLoading(true);
      const result = await analyticsApi.getNewsImpact(correlationSymbol, 30, 3);
      setCorrelationData(result);
    } catch (err) {
      setError(err.message || 'Failed to load correlation data');
    } finally {
      setCorrelationLoading(false);
    }
  };

  const formatDate = (dateStr) => {
    if (!dateStr) return '—';
    const date = new Date(dateStr);
    return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
  };

  const formatPriceChange = (change) => {
    if (change === null || change === undefined) return '—';
    const formatted = change.toFixed(2);
    return change >= 0 ? `+${formatted}%` : `${formatted}%`;
  };

  const getSentimentLabel = (score) => {
    if (score > 0.3) return { label: 'Bullish', class: 'bullish' };
    if (score < -0.3) return { label: 'Bearish', class: 'bearish' };
    return { label: 'Neutral', class: 'neutral' };
  };

  const ranges = [
    { label: '7D', value: 7 },
    { label: '14D', value: 14 },
    { label: '30D', value: 30 },
  ];

  if (loading && !stats) {
    return <LoadingSpinner message="Loading news analytics..." />;
  }

  return (
    <div className="page page-wide news-page">
      <div className="page-header">
        <h1>News Analytics</h1>
        <div className="tab-navigation">
          <button
            className={activeTab === 'overview' ? 'active' : ''}
            onClick={() => setActiveTab('overview')}
          >
            Overview
          </button>
          <button
            className={activeTab === 'news' ? 'active' : ''}
            onClick={() => setActiveTab('news')}
          >
            News Feed
          </button>
          <button
            className={activeTab === 'correlation' ? 'active' : ''}
            onClick={() => setActiveTab('correlation')}
          >
            Price Correlation
          </button>
        </div>
      </div>

      {error && <ErrorMessage message={error} />}

      {/* Overview Tab */}
      {activeTab === 'overview' && (
        <div className="overview-tab">
          {/* Stats Cards */}
          {stats && (
            <div className="stats-grid">
              <div className="stat-card">
                <h4>Total Articles</h4>
                <span className="stat-value">{stats.total_articles?.toLocaleString() || 0}</span>
              </div>
              <div className="stat-card">
                <h4>News Sources</h4>
                <span className="stat-value">{stats.total_sources || 0}</span>
              </div>
              <div className="stat-card">
                <h4>Symbols Tracked</h4>
                <span className="stat-value">{stats.total_symbols || 0}</span>
              </div>
            </div>
          )}

          {/* Period Selector */}
          <div className="period-selector">
            <label>Analysis Period:</label>
            <div className="range-tabs">
              {ranges.map((range) => (
                <button
                  key={range.value}
                  className={periodDays === range.value ? 'active' : ''}
                  onClick={() => setPeriodDays(range.value)}
                >
                  {range.label}
                </button>
              ))}
            </div>
          </div>

          {/* Trending Symbols */}
          <div className="section">
            <h3>Trending Symbols</h3>
            <div className="trending-list">
              {trending.length === 0 ? (
                <p className="empty-message">No trending data available</p>
              ) : (
                trending.map((item, index) => (
                  <div key={item.symbol} className="trending-item">
                    <span className="rank">#{index + 1}</span>
                    <span className="symbol">{item.symbol}</span>
                    <span className="mentions">{item.mention_count} mentions</span>
                  </div>
                ))
              )}
            </div>
          </div>

          {/* News Volume by Sector */}
          <div className="section">
            <h3>News Volume by Sector</h3>
            <div className="volume-bars">
              {newsVolume.length === 0 ? (
                <p className="empty-message">No sector data available</p>
              ) : (
                newsVolume.map((sector) => {
                  const maxCount = Math.max(...newsVolume.map(s => s.article_count));
                  const width = maxCount > 0 ? (sector.article_count / maxCount) * 100 : 0;
                  return (
                    <div key={sector.sector_id} className="volume-bar-row">
                      <span className="sector-name">{sector.sector_name}</span>
                      <div className="bar-container">
                        <div className="bar" style={{ width: `${width}%` }} />
                        <span className="count">{sector.article_count}</span>
                      </div>
                    </div>
                  );
                })
              )}
            </div>
          </div>

          {/* News-Driven Movers */}
          <div className="section">
            <h3>News-Driven Movers</h3>
            <div className="movers-table">
              {movers.length === 0 ? (
                <p className="empty-message">No significant news-driven moves detected</p>
              ) : (
                <table>
                  <thead>
                    <tr>
                      <th>Symbol</th>
                      <th>Price Change</th>
                      <th>Sentiment</th>
                      <th>News</th>
                      <th>Date</th>
                    </tr>
                  </thead>
                  <tbody>
                    {movers.map((mover, index) => {
                      const sentiment = getSentimentLabel(mover.sentiment_score);
                      return (
                        <tr key={index}>
                          <td className="symbol-cell">{mover.symbol}</td>
                          <td className={mover.price_change_pct >= 0 ? 'positive' : 'negative'}>
                            {formatPriceChange(mover.price_change_pct)}
                          </td>
                          <td>
                            <span className={`sentiment-badge ${sentiment.class}`}>
                              {sentiment.label}
                            </span>
                          </td>
                          <td className="news-title">{mover.article_title}</td>
                          <td>{formatDate(mover.published_at)}</td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              )}
            </div>
          </div>
        </div>
      )}

      {/* News Feed Tab */}
      {activeTab === 'news' && (
        <div className="news-tab">
          {/* Filters */}
          <div className="filters">
            <div className="filter-field">
              <label>Sector</label>
              <select
                value={selectedSector}
                onChange={(e) => setSelectedSector(e.target.value)}
              >
                <option value="">All Sectors</option>
                {sectors.map((sector) => (
                  <option key={sector.id} value={sector.name}>
                    {sector.name}
                  </option>
                ))}
              </select>
            </div>
            <div className="filter-field">
              <label>Category</label>
              <select
                value={selectedCategory}
                onChange={(e) => setSelectedCategory(e.target.value)}
              >
                <option value="">All Categories</option>
                {categories.map((cat) => (
                  <option key={cat.category} value={cat.category}>
                    {cat.category} ({cat.article_count})
                  </option>
                ))}
              </select>
            </div>
            <button className="filter-button" onClick={() => loadNews()}>
              Apply Filters
            </button>
          </div>

          {/* News List */}
          <div className="news-list">
            {loading ? (
              <LoadingSpinner message="Loading news..." />
            ) : news.length === 0 ? (
              <p className="empty-message">No news articles found</p>
            ) : (
              news.map((article) => (
                <div key={article.id} className="news-card">
                  <div className="news-header">
                    <h4>
                      <a href={article.url} target="_blank" rel="noopener noreferrer">
                        {article.title}
                      </a>
                    </h4>
                    {article.category && (
                      <span className="category-badge">{article.category}</span>
                    )}
                  </div>
                  <p className="description">{article.description}</p>
                  <div className="news-meta">
                    <span className="source">{article.source}</span>
                    <span className="date">{formatDate(article.published_at)}</span>
                    {article.symbols?.length > 0 && (
                      <span className="symbols">
                        {article.symbols.slice(0, 5).join(', ')}
                        {article.symbols.length > 5 && ` +${article.symbols.length - 5}`}
                      </span>
                    )}
                  </div>
                </div>
              ))
            )}
          </div>

          {/* Pagination */}
          {newsPagination && newsPagination.total > 20 && (
            <div className="pagination">
              <button
                disabled={newsPagination.offset === 0}
                onClick={() => loadNews(newsPagination.offset - 20)}
              >
                Previous
              </button>
              <span>
                Page {Math.floor(newsPagination.offset / 20) + 1} of{' '}
                {Math.ceil(newsPagination.total / 20)}
              </span>
              <button
                disabled={!newsPagination.has_next}
                onClick={() => loadNews(newsPagination.offset + 20)}
              >
                Next
              </button>
            </div>
          )}
        </div>
      )}

      {/* Correlation Tab */}
      {activeTab === 'correlation' && (
        <div className="correlation-tab">
          <div className="correlation-search">
            <label>Analyze Symbol:</label>
            <input
              type="text"
              value={correlationSymbol}
              onChange={(e) => setCorrelationSymbol(e.target.value.toUpperCase())}
              placeholder="Enter symbol (e.g., AAPL)"
            />
            <button onClick={loadCorrelation} disabled={!correlationSymbol || correlationLoading}>
              {correlationLoading ? 'Analyzing...' : 'Analyze'}
            </button>
          </div>

          {correlationData && (
            <div className="correlation-results">
              <div className="correlation-summary">
                <h3>News Impact Summary for {correlationData.symbol}</h3>
                <div className="summary-stats">
                  <div className="stat">
                    <label>Total Articles</label>
                    <span>{correlationData.summary?.total_articles || 0}</span>
                  </div>
                  <div className="stat">
                    <label>Analyzed Events</label>
                    <span>{correlationData.summary?.analyzed_events || 0}</span>
                  </div>
                  <div className="stat">
                    <label>Avg Positive News Impact</label>
                    <span className="positive">
                      {formatPriceChange(correlationData.summary?.avg_positive_news_impact)}
                    </span>
                  </div>
                  <div className="stat">
                    <label>Avg Negative News Impact</label>
                    <span className="negative">
                      {formatPriceChange(correlationData.summary?.avg_negative_news_impact)}
                    </span>
                  </div>
                  <div className="stat">
                    <label>Sentiment Correlation</label>
                    <span className="correlation-type">
                      {correlationData.summary?.sentiment_correlation || 'Insufficient data'}
                    </span>
                  </div>
                </div>
              </div>

              {/* Events Table */}
              {correlationData.events?.length > 0 && (
                <div className="events-section">
                  <h4>Recent News Events</h4>
                  <table className="events-table">
                    <thead>
                      <tr>
                        <th>Date</th>
                        <th>News</th>
                        <th>Sentiment</th>
                        <th>Price Before</th>
                        <th>Price After</th>
                        <th>Change</th>
                      </tr>
                    </thead>
                    <tbody>
                      {correlationData.events.map((event) => {
                        const sentiment = getSentimentLabel(event.sentiment_score);
                        return (
                          <tr key={event.article_id}>
                            <td>{formatDate(event.published_at)}</td>
                            <td className="event-title">{event.title}</td>
                            <td>
                              <span className={`sentiment-badge ${sentiment.class}`}>
                                {sentiment.label}
                              </span>
                            </td>
                            <td>${event.price_before?.toFixed(2)}</td>
                            <td>${event.price_after?.toFixed(2)}</td>
                            <td className={event.price_change_pct >= 0 ? 'positive' : 'negative'}>
                              {formatPriceChange(event.price_change_pct)}
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
