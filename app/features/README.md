# Features Module

Feature-based architecture modules. Each feature is self-contained with its own:

- `api.py` - API endpoints/routes
- `models.py` - SQLAlchemy ORM models
- `repository.py` - Database access layer
- `schema.py` - Pydantic request/response schemas
- `services.py` - Business logic layer

## Features

| Feature | Description |
|---------|-------------|
| `historic/` | Historic stock data management |
| `live/` | Live/real-time stock data |
| `utils/` | Utility endpoints (dates, currencies) |

## Architecture Pattern

```
┌─────────────┐
│   api.py    │  ← HTTP endpoints
└──────┬──────┘
       │
┌──────▼──────┐
│ services.py │  ← Business logic
└──────┬──────┘
       │
┌──────▼──────┐
│repository.py│  ← Data access
└──────┬──────┘
       │
┌──────▼──────┐
│  database   │  ← SQLite
└─────────────┘
```
