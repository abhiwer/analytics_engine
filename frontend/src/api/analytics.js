import api from './client';

/**
 * Analytics API
 * Handles news, sentiment analysis, and trending data
 */
export const analyticsApi = {
  // Get news articles with filtering
  getNews: async (params = {}) => {
    const response = await api.get('/api/analytics/news', { params });
    return response.data;
  },

  // Get news for a specific symbol
  getNewsForSymbol: async (symbol, daysBack = 30, limit = 20) => {
    const response = await api.get(`/api/analytics/news/${symbol}`, {
      params: { days_back: daysBack, limit },
    });
    return response.data;
  },

  // Get sentiment analysis for a symbol
  getSentiment: async (symbol, daysBack = 30) => {
    const response = await api.get(`/api/analytics/sentiment/${symbol}`, {
      params: { days_back: daysBack },
    });
    return response.data;
  },

  // Get trending symbols/topics
  getTrending: async (limit = 10, daysBack = 7) => {
    const response = await api.get('/api/analytics/trending', {
      params: { limit, period_days: daysBack },
    });
    return response.data;
  },

  // Get all available news sources
  getSources: async () => {
    const response = await api.get('/api/analytics/sources');
    return response.data;
  },

  // Get article categories
  getCategories: async () => {
    const response = await api.get('/api/analytics/categories');
    return response.data;
  },

  // Get analytics statistics
  getStats: async () => {
    const response = await api.get('/api/analytics/stats');
    return response.data;
  },

  // Manually ingest an article
  ingestArticle: async (articleData) => {
    const response = await api.post('/api/analytics/articles/ingest', articleData);
    return response.data;
  },

  // ==================== Sector/Industry News ====================

  // Get all sectors
  getSectors: async () => {
    const response = await api.get('/api/analytics/sectors');
    return response.data;
  },

  // Get industries for a sector
  getIndustries: async (sectorId) => {
    const response = await api.get(`/api/analytics/sectors/${sectorId}/industries`);
    return response.data;
  },

  // Get news by sector
  getNewsBySector: async (sectorId, params = {}) => {
    const response = await api.get(`/api/analytics/sectors/${sectorId}/news`, { params });
    return response.data;
  },

  // Get news by industry
  getNewsByIndustry: async (industryId, params = {}) => {
    const response = await api.get(`/api/analytics/industries/${industryId}/news`, { params });
    return response.data;
  },

  // Get sector sentiment
  getSectorSentiment: async (sectorId, daysBack = 30) => {
    const response = await api.get(`/api/analytics/sectors/${sectorId}/sentiment`, {
      params: { days_back: daysBack },
    });
    return response.data;
  },

  // Get trending in sector
  getSectorTrending: async (sectorId, limit = 10, periodDays = 7) => {
    const response = await api.get(`/api/analytics/sectors/${sectorId}/trending`, {
      params: { limit, period_days: periodDays },
    });
    return response.data;
  },

  // Get news volume by sector
  getNewsVolumeBySector: async (periodDays = 7) => {
    const response = await api.get('/api/analytics/sectors/news-volume', {
      params: { period_days: periodDays },
    });
    return response.data;
  },

  // ==================== News-Price Correlation ====================

  // Analyze news impact on a symbol
  getNewsImpact: async (symbol, daysBack = 30, daysAfterNews = 3) => {
    const response = await api.get(`/api/analytics/correlation/${symbol}`, {
      params: { days_back: daysBack, days_after_news: daysAfterNews },
    });
    return response.data;
  },

  // Get news-driven movers
  getNewsDrivenMovers: async (daysBack = 7, minPriceChangePct = 3.0, limit = 20) => {
    const response = await api.get('/api/analytics/correlation/movers/news-driven', {
      params: { days_back: daysBack, min_price_change_pct: minPriceChangePct, limit },
    });
    return response.data;
  },

  // Get sector correlation
  getSectorCorrelation: async (sectorId, daysBack = 30) => {
    const response = await api.get(`/api/analytics/correlation/sectors/${sectorId}`, {
      params: { days_back: daysBack },
    });
    return response.data;
  },

  // Fetch news from external sources
  fetchNews: async (symbols = null, limit = 50) => {
    const params = { limit };
    if (symbols) params.symbols = symbols;
    const response = await api.post('/api/analytics/fetch', null, { params });
    return response.data;
  },

  // Preview news without storing
  previewNews: async (symbols = null, limit = 10) => {
    const params = { limit };
    if (symbols) params.symbols = symbols;
    const response = await api.get('/api/analytics/fetch/preview', { params });
    return response.data;
  },
};

export default analyticsApi;

