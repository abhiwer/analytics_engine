
import api from './client';

/**
 * Live Data API
 * Handles real-time price data
 */
export const liveApi = {
  // Get current price for a symbol
  getPrice: async (symbol, includeHistory = false) => {
    const response = await api.get(`/api/live/price/${symbol}`, {
      params: { include_history: includeHistory },
    });
    return response.data;
  },

  // Get detailed quote for a symbol
  getQuote: async (symbol, fields = null) => {
    const response = await api.get(`/api/live/quote/${symbol}`, {
      params: fields ? { fields: fields.join(',') } : {},
    });
    return response.data;
  },

  // Get multiple symbols at once (batch query)
  getBatch: async (symbols) => {
    const response = await api.get('/api/live/batch', {
      params: { symbols: symbols.join(',') },
    });
    return response.data;
  },

  // Get price with recent history
  getPriceWithHistory: async (symbol, hoursBack = 24) => {
    const response = await api.get(`/api/live/price-with-history/${symbol}`, {
      params: { hours_back: hoursBack },
    });
    return response.data;
  },

  // Get system status and data freshness
  getStatus: async () => {
    const response = await api.get('/api/live/status');
    return response.data;
  },

  // Manually trigger price update
  updatePrice: async (symbol) => {
    const response = await api.post(`/api/live/update/${symbol}`);
    return response.data;
  },

  // Trigger live data refresh for a symbol
  updateDb: async (symbol = 'AAPL') => {
    return liveApi.updatePrice(symbol);
  },

  // Get WebSocket connection stats
  getWebSocketStats: async () => {
    const response = await api.get('/api/live/ws/stats');
    return response.data;
  },

  // Manually trigger WebSocket broadcast for a symbol
  triggerBroadcast: async (symbol) => {
    const response = await api.post(`/api/live/ws/broadcast/${symbol}`);
    return response.data;
  },
};

export default liveApi;
