import api from './client';

/**
 * Sector/Category API
 * Handles sector and industry mappings
 */
export const byCategoryApi = {
  // Initialize sectors (one-time setup)
  initializeSectors: async () => {
    const response = await api.post('/api/by-category/initialize');
    return response.data;
  },

  // Get all sectors
  getSectors: async () => {
    const response = await api.get('/api/by-category/sectors');
    return response.data;
  },

  // Get details for a specific sector
  getSectorDetails: async (sectorId) => {
    const response = await api.get(`/api/by-category/sectors/${sectorId}`);
    return response.data;
  },

  // Get sector information for a symbol
  getSymbolSector: async (symbol) => {
    const response = await api.get(`/api/by-category/symbols/${symbol}/sector`);
    return response.data;
  },

  // Map a symbol to a sector
  mapSymbolToSector: async (symbol, sectorId, industryId = null) => {
    const response = await api.post('/api/by-category/symbols/map', null, {
      params: { symbol, sector_id: sectorId, industry_id: industryId },
    });
    return response.data;
  },

  // Get all symbols in a sector
  getSectorSymbols: async (sectorId) => {
    const response = await api.get(`/api/by-category/sectors/${sectorId}/symbols`);
    return response.data;
  },

  // Get news for a sector
  getSectorNews: async (sectorId, limit = 20) => {
    const response = await api.get(`/api/by-category/sectors/${sectorId}/news`, {
      params: { limit },
    });
    return response.data;
  },

  // Search for symbols
  searchSymbols: async (query) => {
    const response = await api.get('/api/by-category/search', {
      params: { query },
    });
    return response.data;
  },

  // Get related symbols (same sector)
  getRelatedSymbols: async (symbol) => {
    const response = await api.get(`/api/by-category/symbols/${symbol}/related`);
    return response.data;
  },

  // List available aggregate views
  getAggViews: async () => {
    const response = await api.get('/api/by-category/agg3y/views');
    return response.data;
  },

  // Query aggregate view data
  getAggViewData: async (view, symbol = null, limit = 100, offset = 0) => {
    const response = await api.get('/api/by-category/agg3y/query', {
      params: { view, symbol: symbol || undefined, limit, offset },
    });
    return response.data;
  },

  // Get aggregate summary data for a view
  getAggViewSummary: async (view, days = 30) => {
    const response = await api.get('/api/by-category/agg3y/summary', {
      params: { view, days },
    });
    return response.data;
  },
};

export default byCategoryApi;
