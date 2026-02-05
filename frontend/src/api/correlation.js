import api from './client';

/**
 * Correlation API
 * Correlation matrix and similar symbols
 */
export const correlationApi = {
  getMatrix: async (group, value, days = 90, limit = 20) => {
    const response = await api.get('/api/correlation/matrix', {
      params: { group, value, days, limit },
    });
    return response.data;
  },

  getSimilar: async (symbol, days = 90, limit = 10) => {
    const response = await api.get('/api/correlation/similar', {
      params: { symbol, days, limit },
    });
    return response.data;
  },
};

export default correlationApi;
