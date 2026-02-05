import { useCallback, useEffect, useMemo, useState } from 'react';
import { leaderboardsApi } from '../api/leaderboards';

export function useLeaderboards(type, params = null) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const stableParams = useMemo(() => params || {}, [JSON.stringify(params || {})]);

  const fetchData = useCallback(async () => {
    try {
      setLoading(true);
      let response;

      switch (type) {
        case 'best-worst':
          if (!stableParams.group || !stableParams.value) {
            setData(null);
            setLoading(false);
            return;
          }
          response = await leaderboardsApi.getBestWorst(
            stableParams.group,
            stableParams.value,
            stableParams.window,
            stableParams.limit
          );
          break;
        case 'heatmap':
          response = await leaderboardsApi.getHeatmap(stableParams.groupBy);
          break;
        default:
          throw new Error(`Unknown type: ${type}`);
      }

      setData(response);
      setError(null);
    } catch (err) {
      setError(err.message || 'Failed to fetch leaderboard data');
    } finally {
      setLoading(false);
    }
  }, [type, stableParams]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  return { data, loading, error, refetch: fetchData };
}

export default useLeaderboards;
