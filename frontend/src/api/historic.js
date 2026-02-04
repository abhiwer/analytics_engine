import api from './client';

/**
 * Historic Data API
 * Handles all historic price data queries
 */
export const historicApi = {
  // Get historic data with filters
  getData: async (params = {}) => {
    const response = await api.get('/api/historic/data', { params });
    return response.data;
  },

  // Fetch fresh data from Yahoo Finance
  fetchData: async (symbol, period = 'max') => {
    const response = await api.post('/api/historic/fetch', null, {
      params: { symbol, period },
    });
    return response.data;
  },

  // Get all available symbols
  getSymbols: async () => {
    const response = await api.get('/api/historic/symbols');
    return response.data;
  },

  // Get date range for a symbol
  getDateRange: async (symbol) => {
    const response = await api.get(`/api/historic/date-range/${symbol}`);
    return response.data;
  },

  // Get statistics for a specific symbol
  getSymbolStats: async (symbol) => {
    const response = await api.get(`/api/historic/stats/${symbol}`);
    return response.data;
  },

  // Get overall database statistics
  getStats: async () => {
    const response = await api.get('/api/historic/stats');
    return response.data;
  },

  // Trigger historic data refresh for a symbol
  updateDb: async (symbol = 'AAPL', period = 'max') => {
    return historicApi.fetchData(symbol, period);
  },

  // Check last update for a symbol
  checkUpdate: async (symbol = 'AAPL') => {
    const response = await api.get(`/api/historic/stats/${symbol}`);
    return {
      last_update: response.data.last_updated || response.data.last_update || null,
    };
  },
};

export default historicApi;
