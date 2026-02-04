# Stock Historic Data API

A FastAPI-based REST API for stock and cryptocurrency historic and live data.

## Project Structure

```
app/
├── main.py                 # FastAPI application entry point
├── config/                 # Configuration settings
│   └── settings.py        # Pydantic BaseSettings
├── core/                   # Core utilities (middleware, exceptions)
├── database/              # Database connections and utilities
│   ├── connection.py      # DB connections and engines
│   └── utils.py           # DB utility functions
└── features/              # Feature-based modules
    ├── historic/          # Historic data feature
    ├── live/              # Live data feature
    └── utils/             # Utility endpoints
```

## Running the Application

```bash
cd /path/to/project
uvicorn app.main:app --host 0.0.0.0 --port 5000 --reload
```

## API Documentation

- Swagger UI: http://localhost:5000/docs
- ReDoc: http://localhost:5000/redoc

## API Endpoints

### Historic
- `GET /api/historic/data/{table_name}` - Get historic data
- `GET /api/historic/check-update` - Check last update
- `POST /api/historic/update-db` - Update historic database

### Live
- `GET /api/live/data/{table_name}` - Get live data from DB
- `GET /api/live/realtime/{currency}` - Get real-time data
- `POST /api/live/fetch/{table_name}` - Fetch live price
- `POST /api/live/update-db` - Update live database

### Utils
- `GET /api/utils/dates` - Get date range
- `GET /api/utils/currencies` - Get available currencies
