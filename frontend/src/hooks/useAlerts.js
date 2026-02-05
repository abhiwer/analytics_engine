import { useCallback, useEffect, useMemo, useState } from 'react';
import { alertsApi } from '../api/alerts';

export function useAlerts(type, params = null) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const stableParams = useMemo(() => params || {}, [JSON.stringify(params || {})]);

  const fetchData = useCallback(async () => {
    try {
      setLoading(true);
      let response;

      switch (type) {
        case 'all':
          response = await alertsApi.getAllAlerts(
            stableParams.deviationThreshold,
            stableParams.volumeThreshold,
            stableParams.limit
          );
          break;
        case 'symbol':
          if (!stableParams.symbol) {
            setData(null);
            setLoading(false);
            return;
          }
          response = await alertsApi.getSymbolAlerts(stableParams.symbol);
          break;
        case 'deviations':
          if (!stableParams.group || !stableParams.value) {
            setData(null);
            setLoading(false);
            return;
          }
          response = await alertsApi.getDeviations(
            stableParams.group,
            stableParams.value,
            stableParams.thresholdPct
          );
          break;
        case 'volume-spikes':
          if (!stableParams.group || !stableParams.value) {
            setData(null);
            setLoading(false);
            return;
          }
          response = await alertsApi.getVolumeSpikes(
            stableParams.group,
            stableParams.value,
            stableParams.thresholdMultiplier
          );
          break;
        default:
          throw new Error(`Unknown alert type: ${type}`);
      }

      setData(response);
      setError(null);
    } catch (err) {
      const errorMessage = err.response?.data?.detail || err.message || 'Failed to fetch alerts';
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

export default useAlerts;
