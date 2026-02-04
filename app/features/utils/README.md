# Utils Feature

Utility endpoints for dates and currency lists.

## Files

| File | Description |
|------|-------------|
| `api.py` | FastAPI router with endpoints |
| `models.py` | No database models (placeholder) |
| `repository.py` | No repository (placeholder) |
| `schema.py` | Pydantic schemas |
| `services.py` | Business logic |

## Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/utils/dates` | Get date range |
| GET | `/api/utils/currencies` | Get available currencies |

## Usage

```python
from app.features.utils import UtilsService

# Get date range (last 30 days)
dates = UtilsService.get_date_range(days=30)

# Get available currencies
currencies = UtilsService.get_currencies()
```

## Response Examples

### GET /api/utils/dates?days=7
```json
{
  "date_range": [
    "2026-01-06",
    "2026-01-05",
    "2026-01-04",
    "2026-01-03",
    "2026-01-02",
    "2026-01-01",
    "2025-12-31"
  ]
}
```

### GET /api/utils/currencies
```json
{
  "currencies": [
    "BTC-GBP",
    "ETH-GBP",
    "USDT-GBP",
    ...
  ]
}
```
