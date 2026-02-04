# Live Feature

Manages live/real-time stock and cryptocurrency data.

## Files

| File | Description |
|------|-------------|
| `api.py` | FastAPI router with endpoints |
| `models.py` | SQLAlchemy model for live data |
| `repository.py` | Database operations |
| `schema.py` | Pydantic schemas |
| `services.py` | Business logic |

## Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/live/data/{table_name}` | Get live data from database |
| GET | `/api/live/realtime/{currency}` | Get real-time data from yfinance |
| POST | `/api/live/fetch/{table_name}` | Fetch and store live price |
| POST | `/api/live/update-db` | Update all live data |

## Usage

```python
from app.features.live import LiveService

# Get live data from database
dates, close = LiveService.get_hist_data_live("BTC_GBP")

# Get real-time data directly
dates, close = LiveService.get_last_10_data("BTC-GBP")

# Fetch and store live price
LiveService.live_price("BTC_GBP", "BTC-GBP")

# Update all currencies
success = LiveService.updater()
```

## Database Schema

| Column | Type | Description |
|--------|------|-------------|
| Date | TEXT | Primary key, datetime string |
| Open | REAL | Opening price |
| High | REAL | Highest price |
| Low | REAL | Lowest price |
| Close | REAL | Closing price |
| Volume | INTEGER | Trading volume |
| Dividends | REAL | Dividend amount |
| Stock Splits | REAL | Stock split ratio |
