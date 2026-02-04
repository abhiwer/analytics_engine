import { useCallback, useEffect, useState } from 'react';
import { symbolApi } from '../api';

export function useSymbolOverview(symbol) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [peers, setPeers] = useState(null);
  const [peersError, setPeersError] = useState(null);
  const [peersLoading, setPeersLoading] = useState(false);

  const fetchData = useCallback(async () => {
    if (!symbol) return;
    try {
      setLoading(true);
      const response = await symbolApi.getOverview(symbol);
      setData(response);
      setError(null);
    } catch (err) {
      setError(err.message || 'Failed to fetch symbol overview');
    } finally {
      setLoading(false);
    }
  }, [symbol]);

  const fetchPeers = useCallback(async (days = 90, limit = 20) => {
    if (!symbol) return;
    try {
      setPeersLoading(true);
      const response = await symbolApi.getPeers(symbol, days, limit);
      setPeers(response);
      setPeersError(null);
    } catch (err) {
      setPeersError(err.message || 'Failed to fetch peer list');
    } finally {
      setPeersLoading(false);
    }
  }, [symbol]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  return {
    data,
    loading,
    error,
    peers,
    peersLoading,
    peersError,
    refetch: fetchData,
    refetchPeers: fetchPeers
  };
}

export default useSymbolOverview;
