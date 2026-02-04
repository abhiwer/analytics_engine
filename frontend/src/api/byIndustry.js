import api from './client';

/**
 * Industry API
 * Handles industry buckets and summaries
 */
export const byIndustryApi = {
  getIndustries: async () => {
    const response = await api.get('/api/by-industry/industries');
    return response.data;
  },

  getSymbols: async (industry) => {
    const response = await api.get('/api/by-industry/symbols', {
      params: { industry },
    });
    return response.data;
  },

  getSummary: async (industry, days = 30, maxSymbols = 200) => {
    const response = await api.get('/api/by-industry/summary', {
      params: { industry, days, max_symbols: maxSymbols },
    });
    return response.data;
  },
};

export default byIndustryApi;
