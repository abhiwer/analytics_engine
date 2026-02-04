import api from './client';

/**
 * Relative performance API
 */
export const relativePerformanceApi = {
  getRollingReturns: async (symbol) => {
    const response = await api.get('/api/relative-performance/rolling', {
      params: { symbol },
    });
    return response.data;
  },
  getRankings: async (group, value, days = 90, limit = 20) => {
    const response = await api.get('/api/relative-performance/rankings', {
      params: { group, value, days, limit },
    });
    return response.data;
  },
  getOutperformance: async (group, value, days = 90, limit = 20) => {
    const response = await api.get('/api/relative-performance/outperformance', {
      params: { group, value, days, limit },
    });
    return response.data;
  },
};

export default relativePerformanceApi;
