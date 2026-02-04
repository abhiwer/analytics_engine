# By Industry

Provides aggregated industry summaries and symbol lists based on
`app/data/symbols/nasdaq/industry/*.txt`.

## API

- `GET /api/by-industry/industries`
- `GET /api/by-industry/symbols?industry=...`
- `GET /api/by-industry/summary?industry=...&days=...&max_symbols=...`

## Precomputed Aggregates

Build and refresh precomputed tables for faster queries:

```
python scripts/build_industry_agg_tables.py
```

Tables are created as `industry_<name>_agg`.
