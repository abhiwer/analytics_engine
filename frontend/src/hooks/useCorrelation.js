import { useCallback, useEffect, useMemo, useState } from 'react';
import { correlationApi } from '../api/correlation';

export function useCorrelation(type, params = null) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const stableParams = useMemo(() => params || {}, [JSON.stringify(params || {})]);

  const fetchData = useCallback(async () => {
    try {
      setLoading(true);
      let response;

      switch (type) {
        case 'matrix':
          if (!stableParams.group || !stableParams.value) {
            setData(null);
            setLoading(false);
            return;
          }
          response = await correlationApi.getMatrix(
            stableParams.group,
            stableParams.value,
            stableParams.days,
            stableParams.limit
          );
          break;
        case 'similar':
          if (!stableParams.symbol) {
            setData(null);
            setLoading(false);
            return;
          }
          response = await correlationApi.getSimilar(
            stableParams.symbol,
            stableParams.days,
            stableParams.limit
          );
          break;
        default:
          throw new Error(`Unknown type: ${type}`);
      }

      setData(response);
      setError(null);
    } catch (err) {
      // Extract error message from API response or use default
      const errorMessage = err.response?.data?.detail || err.message || 'Failed to fetch correlation data';
      setError(errorMessage);
    } finally {
      setLoading(false);
    }
  }, [type, stableParams]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  return { data, loading, error, refetch: fetchData };
}

export default useCorrelation;
