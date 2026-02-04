import { useState, useEffect, useCallback } from 'react';
import { liveApi } from '../api';

/**
 * Hook for fetching live price data
 * @param {string} symbol - Stock symbol
 * @param {boolean} includeHistory - Include price history
 * @param {number} refreshInterval - Auto-refresh interval in ms (0 = no refresh)
 * @returns {object} - { price, quote, loading, error, refetch }
 */
export function useLiveData(symbol, includeHistory = false, refreshInterval = 0) {
  const [data, setData] = useState({ dates: [], close: [] });
  const [price, setPrice] = useState(null);
  const [quote, setQuote] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const fetchData = useCallback(async () => {
    if (!symbol) return;

    try {
      setLoading(true);

      // Fetch current price
      const priceResponse = includeHistory
        ? await liveApi.getPriceWithHistory(symbol, 24)
        : await liveApi.getPrice(symbol, false);
      setPrice(priceResponse);

      if (includeHistory && Array.isArray(priceResponse?.history)) {
        const ordered = [...priceResponse.history].reverse();
        setData({
          dates: ordered.map((row) => row.timestamp),
          close: ordered.map((row) => row.price),
        });
      } else {
        setData({ dates: [], close: [] });
      }

      // Fetch detailed quote
      const quoteResponse = await liveApi.getQuote(symbol);
      setQuote(quoteResponse);

      setError(null);
    } catch (err) {
      setError(err.message || 'Failed to fetch live data');
      console.error('Error fetching live data:', err);
    } finally {
      setLoading(false);
    }
  }, [symbol, includeHistory]);

  // Initial fetch
  useEffect(() => {
    fetchData();
  }, [fetchData]);

  // Auto-refresh interval
  useEffect(() => {
    if (refreshInterval <= 0) return;

    const interval = setInterval(fetchData, refreshInterval);
    return () => clearInterval(interval);
  }, [fetchData, refreshInterval]);

  return { data, price, quote, loading, error, refetch: fetchData };
}

export default useLiveData;
