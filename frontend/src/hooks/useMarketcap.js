import { useCallback, useEffect, useMemo, useState } from 'react';
import { byMarketcapApi } from '../api';

export function useMarketcap(type, params = null) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const stableParams = useMemo(() => params || {}, [JSON.stringify(params || {})]);

  const fetchData = useCallback(async () => {
    try {
      setLoading(true);
      if ((type === 'symbols' || type === 'summary') && !stableParams.bucket) {
        setData(null);
        setError(null);
        return;
      }
      let response;

      switch (type) {
        case 'buckets':
          response = await byMarketcapApi.getBuckets();
          response = response.buckets || response;
          break;
        case 'symbols':
          response = await byMarketcapApi.getSymbols(stableParams.bucket);
          break;
        case 'summary':
          response = await byMarketcapApi.getSummary(
            stableParams.bucket,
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
      setError(err.message || 'Failed to fetch marketcap data');
    } finally {
      setLoading(false);
    }
  }, [type, stableParams]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  return { data, loading, error, refetch: fetchData };
}

export default useMarketcap;
