import api from './client';

/**
 * Sector API
 * Handles sector buckets and summaries
 */
export const bySectorApi = {
  getSectors: async () => {
    const response = await api.get('/api/by-sector/sectors');
    return response.data;
  },

  getSymbols: async (sector) => {
    const response = await api.get('/api/by-sector/symbols', {
      params: { sector },
    });
    return response.data;
  },

  getSummary: async (sector, days = 30, maxSymbols = 200) => {
    const response = await api.get('/api/by-sector/summary', {
      params: { sector, days, max_symbols: maxSymbols },
    });
    return response.data;
  },
};

export default bySectorApi;
