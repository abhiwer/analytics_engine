import { useCallback, useEffect, useMemo, useState } from 'react';
import { relativePerformanceApi } from '../api';

export function useRelativePerformance(type, params = null) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const stableParams = useMemo(() => params || {}, [JSON.stringify(params || {})]);

  const fetchData = useCallback(async () => {
    try {
      setLoading(true);
      let response;

      switch (type) {
        case 'rolling':
          response = await relativePerformanceApi.getRollingReturns(stableParams.symbol);
          break;
        case 'rankings':
          response = await relativePerformanceApi.getRankings(
            stableParams.group,
            stableParams.value,
            stableParams.days,
            stableParams.limit
          );
          break;
        case 'outperformance':
          response = await relativePerformanceApi.getOutperformance(
            stableParams.group,
            stableParams.value,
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
      setError(err.message || 'Failed to fetch relative performance data');
    } finally {
      setLoading(false);
    }
  }, [type, stableParams]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  return { data, loading, error, refetch: fetchData };
}

export default useRelativePerformance;
