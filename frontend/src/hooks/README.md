# Hooks Module

Custom React hooks for data fetching and state management.

## Hooks

- `useCurrencies` - Fetch available currencies list
- `useHistoricData` - Fetch historic stock data
- `useLiveData` - Fetch live/realtime stock data

## Usage

```javascript
import { useCurrencies, useHistoricData, useLiveData } from '../hooks';

// Get currencies
const { currencies, loading } = useCurrencies();

// Get historic data
const { data, loading, error } = useHistoricData('BTC_GBP');

// Get live data
const { data, loading } = useLiveData('BTC-GBP', true);
```
