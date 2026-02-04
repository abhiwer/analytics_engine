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

logger = logging.getLogger(__name__)


class AnalyticsService:
    """Service for analytics and news operations."""

    def __init__(self, db: Session):
        """Initialize service with database session."""
        self.db = db
        self.repo = AnalyticsRepository(db)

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

            return {
                'article_id': article.id,
                'title': title,
                'symbols': [s[0] for s in symbols],
                'sentiment': sentiment,
                'category': article.category,
                'created_at': article.created_at
            }

        except Exception as e:
            logger.error(f"Error processing article: {e}")
            return None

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

