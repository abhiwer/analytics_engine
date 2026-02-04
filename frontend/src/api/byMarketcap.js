import api from './client';

/**
 * Marketcap API
 * Handles market cap buckets and summaries
 */
export const byMarketcapApi = {
  // Get buckets
  getBuckets: async () => {
    const response = await api.get('/api/by-marketcap/buckets');
    return response.data;
  },

  // Get symbols for a bucket
  getSymbols: async (bucket) => {
    const response = await api.get('/api/by-marketcap/symbols', {
      params: { bucket },
    });
    return response.data;
  },

  // Get summary chart data
  getSummary: async (bucket, days = 30, maxSymbols = 200) => {
    const response = await api.get('/api/by-marketcap/summary', {
      params: { bucket, days, max_symbols: maxSymbols },
    });
    return response.data;
  },
};

export default byMarketcapApi;
