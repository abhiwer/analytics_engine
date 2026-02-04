# Analytics Feature

This feature provides stock performance analysis and ranking.

## Endpoints

| Endpoint | Description |
|----------|-------------|
| `GET /api/analytics/top-performers` | Get top performing stocks by % change |
| `GET /api/analytics/performance` | Analyze performance for specific symbols |

## Query Parameters

- `period`: `daily`, `hourly`, `5min` (default: `daily`)
- `category`: Symbol category (default: `crypto`)
- `limit`: Number of results (default: 10)

## Response

```json
{
  "period": "daily",
  "data": [
    {
      "ticker": "BTC-GBP",
      "previous_price": 50000.00,
      "current_price": 52000.00,
      "percent_change": 4.0
    }
  ]
}
```
