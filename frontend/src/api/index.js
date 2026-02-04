// Central API export file
export { default as api } from './client';
export { historicApi } from './historic';
export { liveApi } from './live';
export { analyticsApi } from './analytics';
export { byCategoryApi } from './byCategory';
export { byMarketcapApi } from './byMarketcap';
export { bySectorApi } from './bySector';
export { byIndustryApi } from './byIndustry';
export { symbolApi } from './symbol';
export { relativePerformanceApi } from './relativePerformance';
export { utilsApi } from './utils';

// Import and re-export for convenience
import historicApi from './historic';
import liveApi from './live';
import analyticsApi from './analytics';
import byCategoryApi from './byCategory';
import byMarketcapApi from './byMarketcap';
import bySectorApi from './bySector';
import byIndustryApi from './byIndustry';
import symbolApi from './symbol';
import relativePerformanceApi from './relativePerformance';
import utilsApi from './utils';

/**
 * Main API Service Object
 * Aggregates all API endpoints for easy access
 */
export const apiService = {
  historic: historicApi,
  live: liveApi,
  analytics: analyticsApi,
  category: byCategoryApi,
  marketcap: byMarketcapApi,
  sector: bySectorApi,
  industry: byIndustryApi,
  symbol: symbolApi,
  relativePerformance: relativePerformanceApi,
  utils: utilsApi,
};

export default apiService;
