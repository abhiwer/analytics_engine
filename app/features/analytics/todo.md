# TODO: News Fetching and Parsing

## Phase 1: Core News Ingestion
- [ ] Select and document news API/source for financial news
- [ ] Implement basic news fetching logic (API client, scheduler)
- [ ] Parse and store news articles with essential metadata (timestamp, source, title, url)
- [ ] Store news in database (basic schema)
- [ ] Expose minimal endpoint for listing latest news
- [ ] Write unit tests for ingestion and endpoint

## Phase 2: News Relevance & Mapping
- [ ] Enhance parsing to extract tickers, sectors, and industries from news
- [ ] Implement deduplication and relevance filtering
- [ ] Map news to relevant sectors/industries/tickers
- [ ] Store news with relationships to symbols/sectors in database
- [ ] Expose endpoints for querying news by symbol, sector, or keyword
- [ ] Write integration tests for mapping and endpoints

## Phase 3: Analytics & Documentation
- [ ] Implement analytics for news trends by sector/industry
- [ ] Add endpoints for analytics queries (e.g., trending topics, news volume)
- [ ] Document API usage and data model
- [ ] Add advanced tests for analytics logic
