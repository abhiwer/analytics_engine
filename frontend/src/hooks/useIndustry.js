import { useCallback, useEffect, useMemo, useState } from 'react';
import { byIndustryApi } from '../api';

export function useIndustry(type, params = null) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const stableParams = useMemo(() => params || {}, [JSON.stringify(params || {})]);

  const fetchData = useCallback(async () => {
    try {
      setLoading(true);
      if ((type === 'symbols' || type === 'summary') && !stableParams.industry) {
        setData(null);
        setError(null);
        return;
      }
      let response;

      switch (type) {
        case 'industries':
          response = await byIndustryApi.getIndustries();
          response = response.industries || response;
          break;
        case 'symbols':
          response = await byIndustryApi.getSymbols(stableParams.industry);
          break;
        case 'summary':
          response = await byIndustryApi.getSummary(
            stableParams.industry,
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
      setError(err.message || 'Failed to fetch industry data');
    } finally {
      setLoading(false);
    }
  }, [type, stableParams]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  return { data, loading, error, refetch: fetchData };
}

export default useIndustry;
