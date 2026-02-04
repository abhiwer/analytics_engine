import { useState, useEffect, useCallback, useMemo } from 'react';
import { historicApi } from '../api';

/**
 * Hook for fetching historic data
 * @param {string} symbol - Stock symbol to fetch
 * @param {object} params - Additional parameters (startDate, endDate, limit, offset)
 * @returns {object} - { data, loading, error, refetch }
 */
export function useHistoricData(symbol, params = null) {
  const [data, setData] = useState({ dates: [], close: [] });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const stableParams = useMemo(() => params || {}, [JSON.stringify(params || {})]);

  const fetchData = useCallback(async () => {
    if (!symbol) return;
    
    try {
      setLoading(true);
      const { full, limit: limitOverride, ...queryParams } = stableParams;
      const limit = limitOverride || 1000;
      let rows = [];
      if (full) {
        let offset = 0;
        let hasNext = true;
        while (hasNext) {
          const response = await historicApi.getData({
            symbol,
            limit,
            offset,
            ...queryParams,
          });
          const payload = response || {};
          const pageRows = Array.isArray(payload?.data)
            ? payload.data
            : Array.isArray(payload)
              ? payload
              : [];
          rows = rows.concat(pageRows);
          const pagination = payload?.pagination || {};
          hasNext = Boolean(pagination.has_next);
          offset += limit;
          if (pageRows.length < limit) {
            hasNext = false;
          }
        }
      } else {
        const response = await historicApi.getData({ symbol, ...queryParams });
        const payload = response || {};
        rows = Array.isArray(payload?.data)
          ? payload.data
          : Array.isArray(payload)
            ? payload
            : [];
      }
      const ordered = [...rows].reverse();
      setData({
        dates: ordered.map((row) => row.date),
        close: ordered.map((row) => row.close),
      });
      setError(null);
    } catch (err) {
      setError(err.message || 'Failed to fetch historic data');
      console.error('Error fetching historic data:', err);
    } finally {
      setLoading(false);
    }
  }, [symbol, stableParams]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  return { data, loading, error, refetch: fetchData };
}

export default useHistoricData;
