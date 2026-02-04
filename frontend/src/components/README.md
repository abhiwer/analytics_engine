# Components Module

Reusable UI components.

## Components

- `StockChart` - Line chart for stock price visualization
- `CurrencySelector` - Dropdown for currency selection
- `LoadingSpinner` - Loading indicator
- `ErrorMessage` - Error display with retry option
- `Navbar` - Navigation bar

## Usage

```jsx
import { StockChart, CurrencySelector, LoadingSpinner } from '../components';

<StockChart 
  dates={['2026-01-01', '2026-01-02']} 
  prices={[100, 105]} 
  title="BTC-GBP"
/>

<CurrencySelector 
  currencies={['BTC-GBP', 'ETH-GBP']}
  selected="BTC-GBP"
  onChange={handleChange}
/>
```
