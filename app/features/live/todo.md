# TODO: Live Nasdaq Data Fetching

## Phase 1: Core Live Data
- [ ] Define and document data schema for live data
- [ ] Implement real-time data fetching via YFinanceClient
- [ ] Parse and validate live data
- [ ] Store/update live data in SQLite
- [ ] Write unit tests for live data ingestion

## Phase 2: Real-Time Delivery & Quality
- [ ] Expose live data via FastAPI endpoints
- [ ] Implement WebSocket or polling for frontend updates
- [ ] Handle data latency, errors, and reconnections
- [ ] Add caching for live data
- [ ] Write integration tests for endpoints and delivery

## Phase 3: Documentation & Monitoring
- [ ] Document API usage and data model
- [ ] Add monitoring/logging for live data pipeline
