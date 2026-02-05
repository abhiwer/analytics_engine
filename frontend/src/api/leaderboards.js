import api from './client';

/**
 * Leaderboards API
 * Best/worst performers and heatmap data
 */
export const leaderboardsApi = {
  getBestWorst: async (group, value, window = '1D', limit = 10) => {
    const response = await api.get('/api/relative-performance/best-worst', {
      params: { group, value, window, limit },
    });
    return response.data;
  },

  getHeatmap: async (groupBy = 'sector') => {
    const response = await api.get('/api/live/heatmap', {
      params: { group_by: groupBy },
    });
    return response.data;
  },
};

export default leaderboardsApi;
