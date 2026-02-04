# Historic Feature

Manages historic stock and cryptocurrency data.

## Files

| File | Description |
|------|-------------|
| `api.py` | FastAPI router with endpoints |
| `models.py` | SQLAlchemy model for historic data |
| `repository.py` | Database operations |
| `schema.py` | Pydantic schemas |
| `services.py` | Business logic |

## Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/historic/data/{table_name}` | Get historic data for a currency |
| GET | `/api/historic/check-update` | Check last update date |
| POST | `/api/historic/update-db` | Update all historic data |

## Usage

```python
from app.features.historic import HistoricService

# Get historic data
dates, close = HistoricService.get_hist_data("BTC_GBP")

# Check last update
last_update = HistoricService.get_last_update("BTC_GBP")

# Update database
result = HistoricService.update_all_historic_db()
```

## Database Schema

| Column | Type | Description |
|--------|------|-------------|
| Date | TEXT | Primary key, date string |
| Open | REAL | Opening price |
| High | REAL | Highest price |
| Low | REAL | Lowest price |
| Close | REAL | Closing price |
| Adj Close | REAL | Adjusted closing price |
| Volume | INTEGER | Trading volume |
