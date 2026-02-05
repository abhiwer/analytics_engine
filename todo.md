# Master TODO for Stock Historic Data App

## Architecture
- [ ] Design overall system architecture

## Features
- [x] Implement historic Nasdaq data ingestion module
- [x] Implement live Nasdaq data fetching module
- [x] Develop news fetching and parsing module
- [x] Build news-to-sector/industry mapping logic
- [x] Develop analytics for correlating news and financial data
- [x] Add By Category aggregation views + UI
- [x] Add By Market Cap aggregation + UI
- [x] Add By Sector aggregation + UI
- [x] Add By Industry aggregation + UI
- [x] Add precomputed aggregate tables for market cap
- [x] Add precomputed aggregate tables for sectors
- [x] Add precomputed aggregate tables for industries
- [x] Add incremental refresh endpoints for sector/industry aggregate tables

## API Endpoints
- [x] Create API endpoints for historic data
- [x] Create API endpoints for live data
- [x] Create API endpoints for By Category aggregation views
- [x] Create API endpoints for By Market Cap summaries
- [x] Create API endpoints for By Sector summaries
- [x] Create API endpoints for By Industry summaries
- [x] Create API endpoints for news analytics

## Frontend
- [x] Integrate frontend for data visualization and interaction
- [x] Add By Category page with charts + filters
- [x] Add By Market Cap page with charts + filters
- [x] Add By Sector page with charts + filters
- [x] Add By Industry page with charts + filters
- [x] Symbol 360 page
  - [x] Historic chart + live ticker
  - [x] Category/sector/industry/marketcap badges
  - [x] Compare vs category/sector/industry/marketcap avg overlays
  - [x] Peer list from same sector/industry/marketcap with relative performance
- [x] Relative performance dashboards
  - [x] Symbol vs category/sector/industry/marketcap line (percent-indexed)
  - [x] Outperformance/underperformance ranking within sector/industry
  - [x] Rolling returns (1M/3M/6M/1Y)
- [x] Heatmaps & leaderboards
  - [x] Best/worst symbols by sector/industry/marketcap for selected window
  - [x] Live change heatmap grouped by sector/industry
  - [x] Top movers in each marketcap bucket
- [x] Correlation & similarity
  - [x] Correlation matrix inside a sector/industry
  - [x] Similar symbols via correlation to a selected symbol
- [x] Anomaly & alerting views
  - [x] Symbol price deviates X% from sector/industry average
  - [x] Volume spike vs sector/industry average
  - [x] Live alert feed with context (sector/marketcap)
- [x] Macro views
  - [x] Sector/industry aggregate trend pages
  - [x] Marketcap trend vs sector trend comparison

## Testing
- [ ] Write tests for all modules and endpoints
