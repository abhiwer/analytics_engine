# Copilot Instructions for Stock Historic Data

## Project Overview
- **Purpose:** Fetch, store, and serve historic and live stock/crypto data using Yahoo Finance, with data stored in SQLite and exposed via a FastAPI (and optionally Flask) API.
- **Major Components:**
  - `app/`: FastAPI backend, organized by feature modules (historic, live, utils)
  - `yfinance_api/`: Standalone wrapper for Yahoo Finance API
  - `frontend/`: Vite/React frontend (see `frontend/README.md` for details)
  - `scripts/`: Data loading and maintenance scripts
  - `data/`: Static symbol lists (see `app/data/README.md`)

## Architecture & Patterns
- **Feature-based backend:** Each feature (e.g., `historic`, `live`) is self-contained with `api.py`, `models.py`, `repository.py`, `schema.py`, `services.py`.
- **Data flow:**
  - API endpoints (in `api.py`) → business logic (`services.py`) → DB access (`repository.py`) → SQLite (via `app/database/connection.py`)
- **YFinance integration:** Use `yfinance_api/YFinanceClient` for all Yahoo Finance data access. Do not call yfinance directly from features.
- **Static data:** Symbol lists are loaded from `app/data/symbols/` and exposed via `/api/utils/currencies`.

## Developer Workflows
- **Run API:**
  - `uvicorn app.main:app --host 0.0.0.0 --port 5000 --reload`
- **Run Flask (legacy):**
  - `flask run` (see `README.md` for details)
- **API docs:**
  - Swagger: `http://localhost:5000/docs`
  - ReDoc: `http://localhost:5000/redoc`
- **Testing:**
  - Place tests in `tests/`. Use `pytest` for test discovery.
- **Database:**
  - Use context managers from `app.database` for DB access. Prefer SQLAlchemy engines for bulk operations.

## Project Conventions
- **Endpoints:** Always add new endpoints in the appropriate feature's `api.py` and document in the feature's README.
- **Models/Schemas:** Use Pydantic for request/response validation, SQLAlchemy for DB models.
- **Error handling:** Use custom exceptions from `yfinance_api/exceptions.py` and propagate meaningful errors to API responses.
- **Caching:** Use `yfinance_api/cache.py` if caching is needed for external data.
- **Type hints:** All new code should use type annotations.

## Integration Points
- **Yahoo Finance:** All data access via `yfinance_api`.
- **Frontend:** Consumes API endpoints from FastAPI backend.
- **Static data:** Symbol/category lists in `app/data/symbols/`.

## Examples
- To add a new historic data endpoint:
  1. Add route in `app/features/historic/api.py`
  2. Implement logic in `services.py` and DB ops in `repository.py`
  3. Update `README.md` in the feature folder

- To fetch live price in code:
  ```python
  from yfinance_api import YFinanceClient
  client = YFinanceClient()
  price = client.get_live_price("AAPL")
  ```

---
For more details, see the relevant `README.md` files in each module.
