# Frontend API Integration Guide

## Overview
The frontend is now fully integrated with all 41 backend API endpoints. This guide explains how to use the API clients and hooks in your React components.

## API Structure

### API Clients (`src/api/`)
Each API module provides direct access to backend endpoints:

- **historic.js** - Historic price data
- **live.js** - Real-time price data
- **analytics.js** - News, sentiment, trending
- **byCategory.js** - Sectors, industries, symbol mapping
- **utils.js** - System status, configuration, metadata

### Custom Hooks (`src/hooks/`)
React hooks that manage data fetching, loading, and error states:

- **useHistoricData()** - Fetch historic data with auto-refresh
- **useLiveData()** - Fetch live prices with optional auto-refresh
- **useByCategory()** - Fetch sector/industry data
- **useAnalytics()** - Fetch news and analytics
- **useUtils()** - Fetch system configuration

## Usage Examples

### 1. Historic Data

```javascript
import { useHistoricData } from '../hooks';

function HistoricChart({ symbol }) {
  const { data, loading, error, refetch } = useHistoricData(symbol, {
    startDate: '2024-01-01',
    endDate: '2024-12-31',
    limit: 100
  });

  if (loading) return <div>Loading...</div>;
  if (error) return <div>Error: {error}</div>;

  return (
    <div>
      <h2>{symbol} Historic Data</h2>
      {/* Render data */}
      <button onClick={refetch}>Refresh</button>
    </div>
  );
}
```

### 2. Live Prices

```javascript
import { useLiveData } from '../hooks';

function PriceTicker({ symbol }) {
  // Auto-refresh every 5 seconds
  const { price, quote, loading, error } = useLiveData(symbol, true, 5000);

  if (loading) return <div>Loading...</div>;
  if (error) return <div>Error: {error}</div>;

  return (
    <div>
      <h3>{price?.symbol}</h3>
      <p>Price: ${price?.price}</p>
      <p>Change: {price?.change_percent}%</p>
      {quote && <p>Volume: {quote?.volume}</p>}
    </div>
  );
}
```

### 3. Direct API Usage

```javascript
import { apiService } from '../api';

async function fetchNewsForStock() {
  try {
    const news = await apiService.analytics.getNewsForSymbol('AAPL', 30, 10);
    console.log(news);
  } catch (error) {
    console.error('Error fetching news:', error);
  }
}
```

### 4. Sector/Category Data

```javascript
import { useByCategory } from '../hooks';

function SectorAnalysis({ sectorId }) {
  // Get all symbols in a sector
  const { data: symbols, loading } = useByCategory('symbols', sectorId);

  // Get sector news
  const { data: news } = useByCategory('news', sectorId, { limit: 10 });

  // Get related symbols
  const { data: related } = useByCategory('related', 'AAPL');

  return (
    <div>
      {/* Render sector data */}
    </div>
  );
}
```

### 5. System Status

```javascript
import { useUtils } from '../hooks';

function StatusBar() {
  const { data: status } = useUtils('status');
  const { data: version } = useUtils('version');

  return (
    <div>
      <p>API: {version?.name} {version?.version}</p>
      <p>Status: {status?.operational ? 'Operational' : 'Down'}</p>
    </div>
  );
}
```

## API Endpoints Reference

### Historic Data (6 endpoints)
- `GET /api/historic/data` - Query with filters
- `POST /api/historic/fetch` - Fetch from Yahoo Finance
- `GET /api/historic/symbols` - List symbols
- `GET /api/historic/date-range/{symbol}` - Date range
- `GET /api/historic/stats/{symbol}` - Symbol stats
- `GET /api/historic/stats` - Overall stats

### Live Data (6 endpoints)
- `GET /api/live/price/{symbol}` - Current price
- `GET /api/live/quote/{symbol}` - Detailed quote
- `GET /api/live/batch` - Multiple symbols
- `GET /api/live/price-with-history/{symbol}` - Price + history
- `GET /api/live/status` - System status
- `POST /api/live/update/{symbol}` - Manual update

### Analytics (8 endpoints)
- `GET /api/analytics/news` - Query news
- `GET /api/analytics/news/{symbol}` - Symbol news
- `GET /api/analytics/sentiment/{symbol}` - Sentiment
- `GET /api/analytics/trending` - Trending topics
- `GET /api/analytics/sources` - News sources
- `GET /api/analytics/categories` - Categories
- `GET /api/analytics/stats` - Analytics stats
- `POST /api/analytics/articles/ingest` - Manual ingestion

### Sector/Category (9 endpoints)
- `POST /api/by-category/initialize` - Initialize sectors
- `GET /api/by-category/sectors` - List sectors
- `GET /api/by-category/sectors/{id}` - Sector details
- `GET /api/by-category/symbols/{symbol}/sector` - Symbol's sector
- `POST /api/by-category/symbols/map` - Map symbol to sector
- `GET /api/by-category/sectors/{id}/symbols` - Sector symbols
- `GET /api/by-category/sectors/{id}/news` - Sector news
- `GET /api/by-category/search` - Search symbols
- `GET /api/by-category/symbols/{symbol}/related` - Related symbols

### Utils (8 endpoints)
- `GET /api/utils/health` - Health check
- `GET /api/utils/ready` - Readiness
- `GET /api/utils/status` - System status
- `GET /api/utils/symbols` - Available symbols
- `GET /api/utils/currencies` - Supported currencies
- `GET /api/utils/categories` - Data categories
- `GET /api/utils/version` - API version
- `GET /api/utils/config` - Configuration

## Environment Configuration

Create a `.env` file in the frontend directory:

```bash
# API Configuration
VITE_API_URL=http://localhost:5000

# Optional: Feature flags
VITE_ENABLE_ANALYTICS=true
VITE_AUTO_REFRESH_INTERVAL=5000
VITE_CACHE_TIMEOUT=300000
```

## Error Handling

All hooks provide error handling:

```javascript
const { data, loading, error } = useHistoricData('AAPL');

if (error) {
  return <ErrorMessage message={error} />;
}
```

## Manual API Calls

For custom scenarios, use the API service directly:

```javascript
import { apiService } from '../api';

try {
  // Historic data
  const historic = await apiService.historic.getData({ symbol: 'AAPL' });
  
  // Live data
  const price = await apiService.live.getPrice('MSFT');
  
  // Analytics
  const sentiment = await apiService.analytics.getSentiment('GOOGL');
  
  // Categories
  const sectors = await apiService.category.getSectors();
  
  // Utils
  const status = await apiService.utils.getStatus();
} catch (error) {
  console.error('API Error:', error);
}
```

## Performance Tips

1. **Use hooks instead of direct calls** - Hooks manage caching and prevent unnecessary re-renders
2. **Set appropriate refresh intervals** - Don't set too low to avoid API throttling
3. **Use parameters for filtering** - Fetch only needed data
4. **Implement pagination** - For large datasets
5. **Cache when possible** - Store non-real-time data locally

## Development

To start the frontend development server:

```bash
cd frontend
npm install
npm run dev
```

API documentation is available at: `http://localhost:5000/docs`

## Testing the Integration

Use the Swagger UI to test endpoints:
1. Start backend: `uvicorn app.main:app --port 5000`
2. Start frontend: `npm run dev`
3. Visit: `http://localhost:5000/docs`

Try each endpoint to ensure proper integration with your frontend components.

