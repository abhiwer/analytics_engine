"""
Service layer for Analytics/News Data.
Contains business logic for news ingestion, sentiment analysis, and trending.
"""

import logging
import hashlib
import re
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Tuple
from sqlalchemy.orm import Session

from app.features.analytics.repository import AnalyticsRepository
from app.features.analytics.news_fetcher import create_news_fetcher, AggregatedNewsFetcher
from app.features.historic.repository import HistoricRepository
from app.database.models import SymbolSectorMapping

logger = logging.getLogger(__name__)


class AnalyticsService:
    """Service for analytics and news operations."""

    def __init__(self, db: Session):
        """Initialize service with database session."""
        self.db = db
        self.repo = AnalyticsRepository(db)
        self._news_fetcher: Optional[AggregatedNewsFetcher] = None

    @property
    def news_fetcher(self) -> AggregatedNewsFetcher:
        """Lazy-load the news fetcher."""
        if self._news_fetcher is None:
            self._news_fetcher = create_news_fetcher()
        return self._news_fetcher

    def fetch_and_store_news(
        self,
        symbols: Optional[List[str]] = None,
        limit: int = 50
    ) -> Dict:
        """
        Fetch news from external sources and store in database.

        Args:
            symbols: List of symbols to fetch news for (None for general news)
            limit: Maximum number of articles to fetch

        Returns:
            Dict with fetch statistics
        """
        try:
            # Fetch news
            if symbols:
                articles = self.news_fetcher.fetch_news(symbols, limit)
            else:
                articles = self.news_fetcher.fetch_general_news(limit)

            # Process and store each article
            stored = 0
            duplicates = 0
            errors = 0

            for article in articles:
                result = self.process_article(
                    title=article.title,
                    url=article.url,
                    source=article.source,
                    published_at=article.published_at,
                    description=article.description,
                    author=article.author,
                    image_url=article.image_url
                )

                if result is None:
                    duplicates += 1
                elif result:
                    stored += 1
                else:
                    errors += 1

            # Clear fetcher cache for next batch
            self.news_fetcher.clear_cache()

            return {
                "status": "success",
                "fetched": len(articles),
                "stored": stored,
                "duplicates": duplicates,
                "errors": errors,
                "symbols": symbols
            }

        except Exception as e:
            logger.error(f"Error fetching news: {e}")
            return {
                "status": "error",
                "message": str(e),
                "symbols": symbols
            }

    def calculate_content_hash(self, title: str, description: Optional[str] = None) -> str:
        """Calculate MD5 hash of article content for deduplication."""
        content = f"{title}{description or ''}"
        return hashlib.md5(content.encode()).hexdigest()

    def extract_symbols(self, text: str) -> List[Tuple[str, float]]:
        """
        Extract stock symbols from text using regex.

        Returns:
            List of (symbol, confidence) tuples
        """
        symbols = []

        if not text:
            return symbols

        # Pattern for stock symbols: $AAPL, AAPL, BTC-USD, etc.
        pattern = r'\$?([A-Z]{1,5}(?:-[A-Z]{3})?)\b'
        matches = re.findall(pattern, text)

        # Filter out common false positives
        common_words = {'AND', 'OR', 'IN', 'IT', 'AT', 'TO', 'BY', 'FOR', 'THE', 'WITH'}

        for match in matches:
            if match not in common_words and len(match) >= 1:
                confidence = 0.9 if '$' in text or match in text.split() else 0.7
                symbols.append((match.upper(), confidence))

        # Remove duplicates, keep highest confidence
        seen = {}
        for symbol, confidence in symbols:
            if symbol not in seen or confidence > seen[symbol]:
                seen[symbol] = confidence

        return list(seen.items())

    def detect_sentiment(self, text: str) -> Dict[str, float]:
        """
        Simple sentiment analysis based on keyword matching.

        Returns:
            Dictionary with sentiment scores (positive, negative, neutral)
        """
        positive_words = {
            'surge', 'rally', 'profit', 'growth', 'gain', 'bull', 'bullish',
            'rise', 'up', 'strong', 'beat', 'exceeded', 'outperform', 'soared',
            'triumph', 'success', 'winning', 'leads', 'boost', 'peak', 'record'
        }

        negative_words = {
            'crash', 'loss', 'decline', 'drop', 'bear', 'bearish', 'fall',
            'down', 'weak', 'missed', 'underperform', 'plunge', 'slump', 'fail',
            'worst', 'trouble', 'risk', 'concern', 'warning', 'tumble', 'sink'
        }

        text_lower = text.lower()

        positive_count = sum(1 for word in positive_words if word in text_lower)
        negative_count = sum(1 for word in negative_words if word in text_lower)

        total = positive_count + negative_count

        if total == 0:
            return {'positive': 0.0, 'negative': 0.0, 'neutral': 1.0}

        return {
            'positive': positive_count / total,
            'negative': negative_count / total,
            'neutral': 0.0
        }

    def classify_category(self, title: str, description: str = "") -> str:
        """Classify article into category based on keywords."""
        text = f"{title} {description}".lower()

        categories = {
            'earnings': ['earnings', 'results', 'revenue', 'profit', 'eps', 'guidance'],
            'acquisition': ['acquisition', 'merger', 'acquired', 'merged', 'deal', 'buyout'],
            'ipo': ['ipo', 'public offering', 'goes public', 'lists'],
            'regulation': ['regulatory', 'fda', 'sec', 'antitrust', 'lawsuit', 'penalty'],
            'tech': ['technology', 'ai', 'blockchain', 'software', 'hardware', 'innovation'],
            'market': ['market', 'trading', 'dow', 'nasdaq', 's&p', 'stock market'],
            'economic': ['economy', 'inflation', 'recession', 'gdp', 'interest rate'],
            'crypto': ['bitcoin', 'ethereum', 'crypto', 'blockchain', 'digital currency']
        }

        for category, keywords in categories.items():
            if any(keyword in text for keyword in keywords):
                return category

        return 'general'

    def process_article(self,
                       title: str,
                       url: str,
                       source: str,
                       published_at: datetime,
                       description: Optional[str] = None,
                       author: Optional[str] = None,
                       image_url: Optional[str] = None) -> Optional[Dict]:
        """
        Process and enrich an article with extracted data.

        Returns:
            Processed article data or None if duplicate
        """
        try:
            # Calculate content hash for deduplication
            content_hash = self.calculate_content_hash(title, description)

            # Check for duplicate
            if self.repo.get_article_by_hash(content_hash):
                logger.info(f"Duplicate article found: {title}")
                return None

            # Check for duplicate by URL
            if self.repo.get_article_by_url(url):
                logger.info(f"Article URL already exists: {url}")
                return None

            # Create article in database
            article = self.repo.create_article(
                title=title,
                url=url,
                source=source,
                published_at=published_at,
                description=description,
                author=author,
                image_url=image_url,
                content_hash=content_hash,
                category=self.classify_category(title, description or "")
            )

            # Extract symbols
            text_for_extraction = f"{title} {description or ''}"
            symbols = self.extract_symbols(text_for_extraction)

            for symbol, confidence in symbols:
                self.repo.create_symbol_mapping(
                    article.id,
                    symbol,
                    confidence,
                    extraction_method="regex"
                )

            # Analyze sentiment
            sentiment = self.detect_sentiment(text_for_extraction)

            # Map to sectors based on extracted symbols
            sectors_mapped = self.map_article_to_sectors(article.id, [s[0] for s in symbols])

            return {
                'article_id': article.id,
                'title': title,
                'symbols': [s[0] for s in symbols],
                'sectors': sectors_mapped,
                'sentiment': sentiment,
                'category': article.category,
                'created_at': article.created_at
            }

        except Exception as e:
            logger.error(f"Error processing article: {e}")
            return None

    def map_article_to_sectors(
        self,
        article_id: int,
        symbols: List[str]
    ) -> List[Dict]:
        """
        Map an article to sectors based on its mentioned symbols.

        Args:
            article_id: The article ID
            symbols: List of symbols mentioned in the article

        Returns:
            List of sector mappings created
        """
        sectors_mapped = []
        seen_sectors = set()

        for symbol in symbols:
            # Look up the symbol's sector
            symbol_mapping = self.repo.get_symbol_sector_mapping(symbol)

            if symbol_mapping and symbol_mapping.sector_id not in seen_sectors:
                # Create news-sector mapping
                sector = self.repo.get_sector_by_id(symbol_mapping.sector_id)
                if sector:
                    self.repo.create_sector_mapping(
                        article_id=article_id,
                        sector_id=symbol_mapping.sector_id,
                        relevance_score=symbol_mapping.confidence,
                        extraction_method="symbol_lookup"
                    )
                    seen_sectors.add(symbol_mapping.sector_id)
                    sectors_mapped.append({
                        'sector_id': symbol_mapping.sector_id,
                        'sector_name': sector.name,
                        'via_symbol': symbol
                    })

        return sectors_mapped

    def get_news(self,
                symbol: Optional[str] = None,
                source: Optional[str] = None,
                category: Optional[str] = None,
                from_date: Optional[datetime] = None,
                to_date: Optional[datetime] = None,
                limit: int = 50,
                offset: int = 0) -> Dict:
        """Get news articles with optional filtering."""
        try:
            articles, total = self.repo.get_articles(
                symbol=symbol,
                source=source,
                category=category,
                from_date=from_date,
                to_date=to_date,
                limit=limit,
                offset=offset
            )

            data = [
                {
                    'id': a.id,
                    'title': a.title,
                    'description': a.description,
                    'url': a.url,
                    'source': a.source,
                    'published_at': a.published_at,
                    'category': a.category,
                    'symbols': [s.symbol for s in a.symbol_mappings]
                }
                for a in articles
            ]

            return {
                'articles': data,
                'pagination': {
                    'limit': limit,
                    'offset': offset,
                    'total': total,
                    'has_next': (offset + limit) < total
                }
            }

        except Exception as e:
            logger.error(f"Error getting news: {e}")
            return {'articles': [], 'pagination': {}}

    def get_trending_topics(self, limit: int = 10, days: int = 7) -> List[Dict]:
        """Get trending topics by news volume."""
        try:
            trending = self.repo.get_trending_symbols(limit=limit, days_back=days)

            return [
                {
                    'symbol': symbol,
                    'mention_count': count
                }
                for symbol, count in trending
            ]

        except Exception as e:
            logger.error(f"Error getting trending topics: {e}")
            return []

    def get_sentiment_for_symbol(self, symbol: str, days: int = 30) -> Dict:
        """Get sentiment analysis for a symbol."""
        try:
            articles = self.repo.get_news_by_symbol(symbol, limit=1000, days_back=days)

            if not articles:
                return {
                    'symbol': symbol,
                    'sentiment': {'positive': 0.0, 'negative': 0.0, 'neutral': 1.0},
                    'article_count': 0
                }

            # Aggregate sentiment
            total_positive = 0
            total_negative = 0
            total_neutral = 0

            for article in articles:
                text = f"{article.title} {article.description or ''}"
                sentiment = self.detect_sentiment(text)
                total_positive += sentiment['positive']
                total_negative += sentiment['negative']
                total_neutral += sentiment['neutral']

            count = len(articles)

            return {
                'symbol': symbol,
                'sentiment': {
                    'positive': total_positive / count,
                    'negative': total_negative / count,
                    'neutral': total_neutral / count
                },
                'article_count': count
            }

        except Exception as e:
            logger.error(f"Error getting sentiment: {e}")
            return {'symbol': symbol, 'error': str(e)}

    def get_stats(self) -> Dict:
        """Get analytics statistics."""
        try:
            stats = self.repo.get_stats()

            sources = self.repo.get_sources()
            categories = self.repo.get_categories()

            return {
                **stats,
                'top_sources': [{'source': s[0], 'count': s[1]} for s in sources[:10]],
                'categories': [{'category': c[0], 'count': c[1]} for c in categories]
            }

        except Exception as e:
            logger.error(f"Error getting stats: {e}")
            return {}

    # ==================== Sector/Industry News Methods ====================

    def get_news_by_sector(
        self,
        sector_id: int,
        from_date: Optional[datetime] = None,
        to_date: Optional[datetime] = None,
        limit: int = 50,
        offset: int = 0
    ) -> Dict:
        """Get news articles for a specific sector."""
        try:
            articles, total = self.repo.get_articles_by_sector(
                sector_id=sector_id,
                from_date=from_date,
                to_date=to_date,
                limit=limit,
                offset=offset
            )

            data = [
                {
                    'id': a.id,
                    'title': a.title,
                    'description': a.description,
                    'url': a.url,
                    'source': a.source,
                    'published_at': a.published_at,
                    'category': a.category,
                    'symbols': [s.symbol for s in a.symbol_mappings]
                }
                for a in articles
            ]

            return {
                'articles': data,
                'pagination': {
                    'limit': limit,
                    'offset': offset,
                    'total': total,
                    'has_next': (offset + limit) < total
                }
            }

        except Exception as e:
            logger.error(f"Error getting news by sector: {e}")
            return {'articles': [], 'pagination': {}}

    def get_news_by_industry(
        self,
        industry_id: int,
        from_date: Optional[datetime] = None,
        to_date: Optional[datetime] = None,
        limit: int = 50,
        offset: int = 0
    ) -> Dict:
        """Get news articles for a specific industry."""
        try:
            articles, total = self.repo.get_articles_by_industry(
                industry_id=industry_id,
                from_date=from_date,
                to_date=to_date,
                limit=limit,
                offset=offset
            )

            data = [
                {
                    'id': a.id,
                    'title': a.title,
                    'description': a.description,
                    'url': a.url,
                    'source': a.source,
                    'published_at': a.published_at,
                    'category': a.category,
                    'symbols': [s.symbol for s in a.symbol_mappings]
                }
                for a in articles
            ]

            return {
                'articles': data,
                'pagination': {
                    'limit': limit,
                    'offset': offset,
                    'total': total,
                    'has_next': (offset + limit) < total
                }
            }

        except Exception as e:
            logger.error(f"Error getting news by industry: {e}")
            return {'articles': [], 'pagination': {}}

    def get_sentiment_by_sector(self, sector_id: int, days: int = 30) -> Dict:
        """Get aggregated sentiment for a sector."""
        try:
            articles, total = self.repo.get_articles_by_sector(
                sector_id=sector_id,
                from_date=datetime.utcnow() - timedelta(days=days),
                limit=1000
            )

            if not articles:
                sector = self.repo.get_sector_by_id(sector_id)
                return {
                    'sector_id': sector_id,
                    'sector_name': sector.name if sector else 'Unknown',
                    'sentiment': {'positive': 0.0, 'negative': 0.0, 'neutral': 1.0},
                    'article_count': 0
                }

            # Aggregate sentiment
            total_positive = 0
            total_negative = 0
            total_neutral = 0

            for article in articles:
                text = f"{article.title} {article.description or ''}"
                sentiment = self.detect_sentiment(text)
                total_positive += sentiment['positive']
                total_negative += sentiment['negative']
                total_neutral += sentiment['neutral']

            count = len(articles)
            sector = self.repo.get_sector_by_id(sector_id)

            return {
                'sector_id': sector_id,
                'sector_name': sector.name if sector else 'Unknown',
                'sentiment': {
                    'positive': total_positive / count,
                    'negative': total_negative / count,
                    'neutral': total_neutral / count
                },
                'article_count': count
            }

        except Exception as e:
            logger.error(f"Error getting sector sentiment: {e}")
            return {'sector_id': sector_id, 'error': str(e)}

    def get_trending_by_sector(self, sector_id: int, limit: int = 10, days: int = 7) -> List[Dict]:
        """Get trending symbols within a sector by news volume."""
        try:
            trending = self.repo.get_trending_by_sector(
                sector_id=sector_id,
                limit=limit,
                days_back=days
            )

            return [
                {'symbol': symbol, 'mention_count': count}
                for symbol, count in trending
            ]

        except Exception as e:
            logger.error(f"Error getting sector trending: {e}")
            return []

    def get_news_volume_by_sector(self, days: int = 7) -> List[Dict]:
        """Get news article counts grouped by sector."""
        try:
            counts = self.repo.get_news_count_by_sector(days_back=days)

            return [
                {
                    'sector_id': sector_id,
                    'sector_name': sector_name,
                    'article_count': count
                }
                for sector_id, sector_name, count in counts
            ]

        except Exception as e:
            logger.error(f"Error getting news volume by sector: {e}")
            return []

    def get_all_sectors(self) -> List[Dict]:
        """Get all sectors with basic info."""
        try:
            sectors = self.repo.get_all_sectors()
            return [
                {
                    'id': s.id,
                    'name': s.name,
                    'description': s.description,
                    'color_code': s.color_code
                }
                for s in sectors
            ]
        except Exception as e:
            logger.error(f"Error getting sectors: {e}")
            return []

    def get_industries_by_sector(self, sector_id: int) -> List[Dict]:
        """Get all industries for a sector."""
        try:
            industries = self.repo.get_industries_by_sector(sector_id)
            return [
                {
                    'id': i.id,
                    'name': i.name,
                    'description': i.description,
                    'sector_id': i.sector_id
                }
                for i in industries
            ]
        except Exception as e:
            logger.error(f"Error getting industries: {e}")
            return []

    # ==================== News-Price Correlation Methods ====================

    @property
    def historic_repo(self) -> HistoricRepository:
        """Lazy-load the historic repository."""
        if not hasattr(self, '_historic_repo'):
            self._historic_repo = HistoricRepository(self.db)
        return self._historic_repo

    def get_price_around_date(
        self,
        symbol: str,
        target_date: datetime,
        days_before: int = 1,
        days_after: int = 3
    ) -> Dict:
        """
        Get price data around a specific date for correlation analysis.

        Returns price before the event, on the event date, and after.
        """
        try:
            start_date = target_date - timedelta(days=days_before + 5)  # Extra buffer for weekends
            end_date = target_date + timedelta(days=days_after + 5)

            prices, _ = self.historic_repo.get_prices_for_symbol(
                symbol=symbol,
                start_date=start_date,
                end_date=end_date,
                limit=100
            )

            if not prices:
                return None

            # Find price before event
            prices_before = [p for p in prices if p.date.date() < target_date.date()]
            price_before = prices_before[-1] if prices_before else None

            # Find price on event date (or closest after)
            prices_on_or_after = [p for p in prices if p.date.date() >= target_date.date()]
            price_on_event = prices_on_or_after[0] if prices_on_or_after else None

            # Find price N days after
            target_after = target_date + timedelta(days=days_after)
            prices_after = [p for p in prices if p.date.date() >= target_after.date()]
            price_after = prices_after[0] if prices_after else None

            return {
                'before': {
                    'date': price_before.date if price_before else None,
                    'close': float(price_before.close) if price_before else None
                },
                'on_event': {
                    'date': price_on_event.date if price_on_event else None,
                    'close': float(price_on_event.close) if price_on_event else None
                },
                'after': {
                    'date': price_after.date if price_after else None,
                    'close': float(price_after.close) if price_after else None
                }
            }

        except Exception as e:
            logger.error(f"Error getting price around date: {e}")
            return None

    def analyze_news_impact(
        self,
        symbol: str,
        days_back: int = 30,
        days_after_news: int = 3
    ) -> Dict:
        """
        Analyze the impact of news on price movements for a symbol.

        Correlates news sentiment with subsequent price changes.
        """
        try:
            # Get recent news for the symbol
            articles = self.repo.get_news_by_symbol(symbol, limit=100, days_back=days_back)

            if not articles:
                return {
                    'symbol': symbol,
                    'events': [],
                    'summary': {
                        'total_articles': 0,
                        'avg_impact': 0,
                        'sentiment_correlation': None
                    }
                }

            events = []
            positive_impacts = []
            negative_impacts = []

            for article in articles:
                # Get price data around the article date
                price_data = self.get_price_around_date(
                    symbol=symbol,
                    target_date=article.published_at,
                    days_before=1,
                    days_after=days_after_news
                )

                if not price_data or not price_data['before']['close'] or not price_data['after']['close']:
                    continue

                # Calculate price change
                price_before = price_data['before']['close']
                price_after = price_data['after']['close']
                price_change_pct = ((price_after - price_before) / price_before) * 100

                # Get article sentiment
                text = f"{article.title} {article.description or ''}"
                sentiment = self.detect_sentiment(text)
                sentiment_score = sentiment['positive'] - sentiment['negative']

                event = {
                    'article_id': article.id,
                    'title': article.title,
                    'published_at': article.published_at,
                    'sentiment': sentiment,
                    'sentiment_score': sentiment_score,
                    'price_before': price_before,
                    'price_after': price_after,
                    'price_change_pct': round(price_change_pct, 2),
                    'category': article.category
                }
                events.append(event)

                # Track for correlation
                if sentiment_score > 0:
                    positive_impacts.append(price_change_pct)
                elif sentiment_score < 0:
                    negative_impacts.append(price_change_pct)

            # Calculate summary statistics
            avg_positive_impact = sum(positive_impacts) / len(positive_impacts) if positive_impacts else 0
            avg_negative_impact = sum(negative_impacts) / len(negative_impacts) if negative_impacts else 0

            # Simple correlation assessment
            correlation = None
            if positive_impacts and negative_impacts:
                if avg_positive_impact > avg_negative_impact:
                    correlation = 'positive'  # Positive news correlates with positive price movement
                elif avg_positive_impact < avg_negative_impact:
                    correlation = 'inverse'  # Inverse correlation
                else:
                    correlation = 'neutral'

            return {
                'symbol': symbol,
                'events': events[:20],  # Return top 20 events
                'summary': {
                    'total_articles': len(articles),
                    'analyzed_events': len(events),
                    'avg_positive_news_impact': round(avg_positive_impact, 2),
                    'avg_negative_news_impact': round(avg_negative_impact, 2),
                    'sentiment_correlation': correlation
                }
            }

        except Exception as e:
            logger.error(f"Error analyzing news impact: {e}")
            return {'symbol': symbol, 'error': str(e)}

    def get_news_driven_movers(
        self,
        days_back: int = 7,
        min_price_change_pct: float = 3.0,
        limit: int = 20
    ) -> List[Dict]:
        """
        Find symbols with significant price moves that coincided with news.

        Returns symbols where news may have driven price movement.
        """
        try:
            # Get trending symbols (symbols with recent news)
            trending = self.repo.get_trending_symbols(limit=50, days_back=days_back)

            movers = []

            for symbol, mention_count in trending:
                # Get impact analysis
                impact = self.analyze_news_impact(symbol, days_back=days_back)

                if 'error' in impact or not impact.get('events'):
                    continue

                # Find significant moves
                for event in impact['events']:
                    if abs(event['price_change_pct']) >= min_price_change_pct:
                        movers.append({
                            'symbol': symbol,
                            'article_title': event['title'],
                            'published_at': event['published_at'],
                            'price_change_pct': event['price_change_pct'],
                            'sentiment_score': event['sentiment_score'],
                            'category': event['category'],
                            'mention_count': mention_count
                        })

            # Sort by absolute price change
            movers.sort(key=lambda x: abs(x['price_change_pct']), reverse=True)

            return movers[:limit]

        except Exception as e:
            logger.error(f"Error getting news-driven movers: {e}")
            return []

    def get_sector_news_price_correlation(
        self,
        sector_id: int,
        days_back: int = 30
    ) -> Dict:
        """
        Analyze news-price correlation for an entire sector.
        """
        try:
            # Get symbols in this sector
            symbol_mappings = self.db.query(
                SymbolSectorMapping
            ).filter(
                SymbolSectorMapping.sector_id == sector_id
            ).limit(20).all()  # Limit to avoid too many API calls

            if not symbol_mappings:
                return {'sector_id': sector_id, 'error': 'No symbols in sector'}

            sector = self.repo.get_sector_by_id(sector_id)
            symbol_correlations = []

            for mapping in symbol_mappings:
                impact = self.analyze_news_impact(mapping.symbol, days_back=days_back)

                if 'error' not in impact and impact.get('summary', {}).get('analyzed_events', 0) > 0:
                    symbol_correlations.append({
                        'symbol': mapping.symbol,
                        'analyzed_events': impact['summary']['analyzed_events'],
                        'avg_positive_impact': impact['summary']['avg_positive_news_impact'],
                        'avg_negative_impact': impact['summary']['avg_negative_news_impact'],
                        'correlation': impact['summary']['sentiment_correlation']
                    })

            # Calculate sector-wide averages
            total_positive = sum(s['avg_positive_impact'] for s in symbol_correlations)
            total_negative = sum(s['avg_negative_impact'] for s in symbol_correlations)
            count = len(symbol_correlations)

            return {
                'sector_id': sector_id,
                'sector_name': sector.name if sector else 'Unknown',
                'symbols_analyzed': count,
                'avg_positive_news_impact': round(total_positive / count, 2) if count else 0,
                'avg_negative_news_impact': round(total_negative / count, 2) if count else 0,
                'symbol_correlations': symbol_correlations
            }

        except Exception as e:
            logger.error(f"Error getting sector correlation: {e}")
            return {'sector_id': sector_id, 'error': str(e)}

