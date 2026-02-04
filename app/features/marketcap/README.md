# By Market Cap

Provides aggregated market cap summaries and symbol lists based on
`app/data/symbols/nasdaq/marketcap/*.txt`.

## API

- `GET /api/by-marketcap/buckets`
- `GET /api/by-marketcap/symbols?bucket=...`
- `GET /api/by-marketcap/summary?bucket=...&days=...&max_symbols=...`

## Precomputed Aggregates

Build and refresh precomputed tables for faster queries:

```
python scripts/build_marketcap_agg_tables.py
```

Tables are created as `marketcap_<bucket>_agg`.
