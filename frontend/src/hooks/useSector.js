import { useCallback, useEffect, useMemo, useState } from 'react';
import { bySectorApi } from '../api';

export function useSector(type, params = null) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const stableParams = useMemo(() => params || {}, [JSON.stringify(params || {})]);

  const fetchData = useCallback(async () => {
    try {
      setLoading(true);
      if ((type === 'symbols' || type === 'summary') && !stableParams.sector) {
        setData(null);
        setError(null);
        return;
      }
      let response;

      switch (type) {
        case 'sectors':
          response = await bySectorApi.getSectors();
          response = response.sectors || response;
          break;
        case 'symbols':
          response = await bySectorApi.getSymbols(stableParams.sector);
          break;
        case 'summary':
          response = await bySectorApi.getSummary(
            stableParams.sector,
            stableParams.days,
            stableParams.maxSymbols
          );
          break;
        default:
          throw new Error(`Unknown type: ${type}`);
      }

      setData(response);
      setError(null);
    } catch (err) {
      setError(err.message || 'Failed to fetch sector data');
    } finally {
      setLoading(false);
    }
  }, [type, stableParams]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  return { data, loading, error, refetch: fetchData };
}

export default useSector;
