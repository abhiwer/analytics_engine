import { useState, useEffect, useCallback } from 'react';
import { utilsApi } from '../api';

export function useCurrencies(category = 'us') {
  const [currencies, setCurrencies] = useState([]);
  const [categories, setCategories] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const fetchCurrencies = useCallback(async (cat = category) => {
    try {
      setLoading(true);
      const data = await utilsApi.getCurrencies(cat);
      setCurrencies(data.currencies);
      setError(null);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [category]);

  const fetchCategories = useCallback(async () => {
    try {
      const data = await utilsApi.getCategories();
      setCategories(data.categories);
    } catch (err) {
      console.error('Failed to fetch categories:', err);
    }
  }, []);

  useEffect(() => {
    fetchCurrencies();
  }, [fetchCurrencies]);

  useEffect(() => {
    fetchCategories();
  }, [fetchCategories]);

  return { 
    currencies, 
    categories,
    loading, 
    error, 
    refetch: fetchCurrencies,
    refetchCategories: fetchCategories 
  };
}

export default useCurrencies;
