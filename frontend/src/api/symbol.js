import api from './client';

/**
 * Symbol Overview API
 */
export const symbolApi = {
  getOverview: async (symbol) => {
    const response = await api.get('/api/symbol/overview', {
      params: { symbol },
    });
    return response.data;
  },
  getPeers: async (symbol, days = 90, limit = 20) => {
    const response = await api.get('/api/symbol/peers', {
      params: { symbol, days, limit },
    });
    return response.data;
  },
};

export default symbolApi;
