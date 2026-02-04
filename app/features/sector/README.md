# By Sector

Provides aggregated sector summaries and symbol lists based on
`app/data/symbols/nasdaq/sector/*.txt`.

## API

- `GET /api/by-sector/sectors`
- `GET /api/by-sector/symbols?sector=...`
- `GET /api/by-sector/summary?sector=...&days=...&max_symbols=...`

## Precomputed Aggregates

Build and refresh precomputed tables for faster queries:

```
python scripts/build_sector_agg_tables.py
```

Tables are created as `sector_<name>_agg`.
