import api from './client';

/**
 * Alerts API
 * Anomaly detection and alert management
 */
export const alertsApi = {
  // Get all alerts across sectors
  getAllAlerts: async (deviationThreshold = 5.0, volumeThreshold = 2.0, limit = 50) => {
    const response = await api.get('/api/alerts/', {
      params: {
        deviation_threshold: deviationThreshold,
        volume_threshold: volumeThreshold,
        limit,
      },
    });
    return response.data;
  },

  // Get alerts for a specific symbol
  getSymbolAlerts: async (symbol) => {
    const response = await api.get(`/api/alerts/symbol/${symbol}`);
    return response.data;
  },

  // Get price deviations for a group
  getDeviations: async (group, value, thresholdPct = 5.0) => {
    const response = await api.get('/api/alerts/deviations', {
      params: { group, value, threshold_pct: thresholdPct },
    });
    return response.data;
  },

  // Get volume spikes for a group
  getVolumeSpikes: async (group, value, thresholdMultiplier = 2.0) => {
    const response = await api.get('/api/alerts/volume-spikes', {
      params: { group, value, threshold_multiplier: thresholdMultiplier },
    });
    return response.data;
  },
};

export default alertsApi;
