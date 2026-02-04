# by_category feature

This feature exposes a generic aggregation API that queries a-level views (e.g. `nasdaq_telecommunications_agg3y`) created from a1-level tables.

Endpoints

- `GET /api/agg/{category}` — Query the a-level view for `category`. Query parameters:
  - `symbol` — filter by ticker symbol
  - `subcategory` — filter by a1 subcategory
  - `date_from`, `date_to` — filter by date range (YYYY-MM-DD)
  - `limit`, `offset` — pagination

How it works

- The API dynamically reflects the view `nasdaq_{category}_agg3y` using SQLAlchemy and runs a SELECT with provided filters.
- Views are created by `scripts/build_a_agg_views.py` and aggregate per-subcategory tables named `nasdaq_{main}_{sub}_agg3y`.

Developer notes

- Ensure the database and views are available before calling the endpoint.
- The endpoint returns HTTP 404 if the requested view does not exist.
