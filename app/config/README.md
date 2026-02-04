# Configuration Module

Application settings and configuration management.

## Files

- `settings.py` - Pydantic BaseSettings configuration

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `APP_NAME` | Stock Historic Data API | Application name |
| `APP_VERSION` | 1.0.0 | Application version |
| `DEBUG` | True | Debug mode |
| `HOST` | 0.0.0.0 | Server host |
| `PORT` | 5000 | Server port |
| `CORS_ORIGINS` | ["*"] | Allowed CORS origins |
| `HISTORIC_DB_PATH` | historic_database.db | Historic database path |
| `LIVE_DB_PATH` | live_database.db | Live database path |
| `CURRENCY_LIST_PATH` | currency_list/us.csv | Currency list file |
| `MAX_WORKERS` | 10 | Thread pool workers |

## Usage

```python
from app.config import settings

print(settings.APP_NAME)
print(settings.PORT)
```
