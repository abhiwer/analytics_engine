# Stock Historic Data

This project fetches, stores, and visualizes historic and live stock data using Yahoo Finance. The backend is FastAPI with PostgreSQL, and the frontend is a Vite + React app.

## UI Routes

- `/` Historic data
- `/live` Live prices
- `/realtime` Realtime view
- `/by-category` Aggregated category charts (nasdaq_*_agg3y views)
- `/by-marketcap` Aggregated market cap charts
- `/by-sector` Aggregated sector charts
- `/by-industry` Aggregated industry charts
- `/admin` Admin tools

## API Highlights

- Historic: `GET /api/historic/data?symbol=...`
- Live: `GET /api/live/price/{symbol}`, `GET /api/live/quote/{symbol}`
- By Category: `GET /api/by-category/agg3y/views`, `GET /api/by-category/agg3y/summary`
- By Market Cap: `GET /api/by-marketcap/buckets`, `GET /api/by-marketcap/summary`
- By Sector: `GET /api/by-sector/sectors`, `GET /api/by-sector/summary`
- By Industry: `GET /api/by-industry/industries`, `GET /api/by-industry/summary`

## Aggregate Tables (Precomputed)

These scripts build precomputed aggregate tables for faster summary charts:

- Market cap: `python scripts/build_marketcap_agg_tables.py`
- Sector: `python scripts/build_sector_agg_tables.py`
- Industry: `python scripts/build_industry_agg_tables.py`

## Notes

- The UI reads from the FastAPI backend on `http://localhost:5000`.
- Historic symbol tables are stored as `hist_<symbol>` (e.g., `hist_aapl`).
