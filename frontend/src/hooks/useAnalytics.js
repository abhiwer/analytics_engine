import { useState, useEffect, useCallback } from 'react';
import { analyticsApi } from '../api';

/**
 * Hook for fetching analytics/news data
 * @param {string} type - Type of query: 'news', 'sentiment', 'trending', 'sources', 'categories'
 * @param {string} symbol - Stock symbol (for symbol-specific queries)
 * @param {object} params - Additional parameters
 * @returns {object} - { data, loading, error, refetch }
 */
export function useAnalytics(type, symbol = null, params = {}) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const fetchData = useCallback(async () => {
    try {
      setLoading(true);
      let response;

      switch (type) {
        case 'news':
          response = symbol
            ? await analyticsApi.getNewsForSymbol(symbol, params.daysBack, params.limit)
            : await analyticsApi.getNews(params);
          break;
        case 'sentiment':
          response = await analyticsApi.getSentiment(symbol, params.daysBack);
          break;
        case 'trending':
          response = await analyticsApi.getTrending(params.limit, params.daysBack);
          break;
        case 'sources':
          response = await analyticsApi.getSources();
          break;
        case 'categories':
          response = await analyticsApi.getCategories();
          break;
        case 'stats':
          response = await analyticsApi.getStats();
          break;
        default:
          throw new Error(`Unknown analytics type: ${type}`);
      }

      setData(response);
      setError(null);
    } catch (err) {
      setError(err.message || 'Failed to fetch analytics data');
      console.error('Error fetching analytics data:', err);
    } finally {
      setLoading(false);
    }
  }, [type, symbol, params]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  return { data, loading, error, refetch: fetchData };
}

export default useAnalytics;

