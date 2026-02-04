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
      params: { limit, days_back: daysBack },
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
};

export default analyticsApi;

