import { useState, useEffect, useCallback } from 'react';
import { utilsApi } from '../api';

/**
 * Hook for fetching utility/system data
 * @param {string} type - Type of query: 'health', 'status', 'symbols', 'currencies', 'categories', 'version', 'config'
 * @returns {object} - { data, loading, error, refetch }
 */
export function useUtils(type) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const fetchData = useCallback(async () => {
    try {
      setLoading(true);
      let response;

      switch (type) {
        case 'health':
          response = await utilsApi.getHealth();
          break;
        case 'ready':
          response = await utilsApi.getReady();
          break;
        case 'status':
          response = await utilsApi.getStatus();
          break;
        case 'symbols':
          response = await utilsApi.getSymbols();
          break;
        case 'currencies':
          response = await utilsApi.getCurrencies();
          break;
        case 'categories':
          response = await utilsApi.getCategories();
          break;
        case 'version':
          response = await utilsApi.getVersion();
          break;
        case 'config':
          response = await utilsApi.getConfig();
          break;
        default:
          throw new Error(`Unknown utils type: ${type}`);
      }

      setData(response);
      setError(null);
    } catch (err) {
      setError(err.message || `Failed to fetch ${type} data`);
      console.error(`Error fetching ${type}:`, err);
    } finally {
      setLoading(false);
    }
  }, [type]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  return { data, loading, error, refetch: fetchData };
}

export default useUtils;

