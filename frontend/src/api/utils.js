import api from './client';

/**
 * Utilities API
 * Handles system status, configuration, and metadata
 */
export const utilsApi = {
  // Health check endpoint
  getHealth: async () => {
    const response = await api.get('/api/utils/health');
    return response.data;
  },

  // Readiness probe (Kubernetes)
  getReady: async () => {
    const response = await api.get('/api/utils/ready');
    return response.data;
  },

  // Get overall system status
  getStatus: async () => {
    const response = await api.get('/api/utils/status');
    return response.data;
  },

  // Get list of available symbols
  getSymbols: async () => {
    const response = await api.get('/api/utils/symbols');
    return response.data;
  },

  // Get supported currencies
  getCurrencies: async (category = 'crypto') => {
    const response = await api.get('/api/utils/currencies', {
      params: { category },
    });
    return response.data;
  },

  // Get data categories
  getCategories: async () => {
    const response = await api.get('/api/utils/categories');
    return response.data;
  },

  // Get API version info
  getVersion: async () => {
    const response = await api.get('/api/utils/version');
    return response.data;
  },

  // Get non-sensitive configuration
  getConfig: async () => {
    const response = await api.get('/api/utils/config');
    return response.data;
  },
};

export default utilsApi;
