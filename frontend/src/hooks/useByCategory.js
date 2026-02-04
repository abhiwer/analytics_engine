import { useState, useEffect, useCallback, useMemo } from 'react';
import { byCategoryApi } from '../api';

/**
 * Hook for fetching sector/category data
 * @param {string} type - Type of query: 'sectors', 'symbols', 'news', 'related'
 * @param {string|number} id - Sector ID or symbol name
 * @param {object} params - Additional parameters
 * @returns {object} - { data, loading, error, refetch }
 */
export function useByCategory(type, id, params = null) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const stableParams = useMemo(() => params || {}, [JSON.stringify(params || {})]);

  const fetchData = useCallback(async () => {
    if (!id && type !== 'sectors' && type !== 'agg3y-views') {
      setLoading(false);
      return;
    }

    try {
      setLoading(true);
      let response;

      switch (type) {
        case 'sectors':
          response = await byCategoryApi.getSectors();
          break;
        case 'agg3y-views':
          response = await byCategoryApi.getAggViews();
          break;
        case 'agg3y':
          response = await byCategoryApi.getAggViewData(
            stableParams.view,
            stableParams.symbol,
            stableParams.limit,
            stableParams.offset
          );
          break;
        case 'agg3y-summary':
          response = await byCategoryApi.getAggViewSummary(
            stableParams.view,
            stableParams.days
          );
          break;
        case 'sector-details':
          response = await byCategoryApi.getSectorDetails(id);
          break;
        case 'symbols':
          response = await byCategoryApi.getSectorSymbols(id);
          break;
        case 'symbol-sector':
          response = await byCategoryApi.getSymbolSector(id);
          break;
        case 'news':
          response = await byCategoryApi.getSectorNews(id, stableParams.limit);
          break;
        case 'related':
          response = await byCategoryApi.getRelatedSymbols(id);
          break;
        case 'search':
          response = await byCategoryApi.searchSymbols(id);
          break;
        default:
          throw new Error(`Unknown type: ${type}`);
      }

      setData(response);
      setError(null);
    } catch (err) {
      setError(err.message || 'Failed to fetch category data');
      console.error('Error fetching category data:', err);
    } finally {
      setLoading(false);
    }
  }, [type, id, stableParams]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  return { data, loading, error, refetch: fetchData };
}

export default useByCategory;
