"""
News fetching module for stock/crypto news.

Provides news fetching from multiple sources:
- Yahoo Finance (via yfinance)
- NewsAPI (if configured)
- Alpha Vantage (if configured)
"""

import logging
from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Any
from dataclasses import dataclass
import hashlib

logger = logging.getLogger(__name__)


@dataclass
class NewsArticle:
    """Standardized news article structure."""
    title: str
    url: str
    source: str
    published_at: datetime
    description: Optional[str] = None
    author: Optional[str] = None
    image_url: Optional[str] = None
    symbols: List[str] = None

    def __post_init__(self):
        if self.symbols is None:
            self.symbols = []

    def to_dict(self) -> Dict[str, Any]:
        return {
            "title": self.title,
            "url": self.url,
            "source": self.source,
            "published_at": self.published_at.isoformat() if self.published_at else None,
            "description": self.description,
            "author": self.author,
            "image_url": self.image_url,
            "symbols": self.symbols
        }


class NewsFetcher(ABC):
    """Abstract base class for news fetchers."""

    @abstractmethod
    def fetch_news(self, symbols: List[str], limit: int = 50) -> List[NewsArticle]:
        """Fetch news for given symbols."""
        pass

    @abstractmethod
    def fetch_general_news(self, limit: int = 50) -> List[NewsArticle]:
        """Fetch general market news."""
        pass

    @property
    @abstractmethod
    def source_name(self) -> str:
        """Return the name of this news source."""
        pass


class YahooFinanceNewsFetcher(NewsFetcher):
    """
    Fetch news from Yahoo Finance using yfinance library.

    This is the default news fetcher as it doesn't require API keys.
    """

    @property
    def source_name(self) -> str:
        return "yahoo_finance"

    def fetch_news(self, symbols: List[str], limit: int = 50) -> List[NewsArticle]:
        """Fetch news for specific symbols from Yahoo Finance."""
        articles = []

        try:
            import yfinance as yf

            for symbol in symbols:
                try:
                    ticker = yf.Ticker(symbol)
                    news = ticker.news

                    if not news:
                        continue

                    for item in news[:limit // len(symbols) + 1]:
                        article = self._parse_yahoo_news(item, [symbol])
                        if article:
                            articles.append(article)

                except Exception as e:
                    logger.warning(f"Error fetching news for {symbol}: {e}")
                    continue

        except ImportError:
            logger.error("yfinance not installed")
        except Exception as e:
            logger.error(f"Error in Yahoo Finance news fetch: {e}")

        return articles[:limit]

    def fetch_general_news(self, limit: int = 50) -> List[NewsArticle]:
        """Fetch general market news using major indices."""
        # Use major indices/ETFs to get general market news
        indices = ["^GSPC", "^DJI", "^IXIC", "SPY", "QQQ"]
        return self.fetch_news(indices, limit)

    def _parse_yahoo_news(self, item: Dict, symbols: List[str]) -> Optional[NewsArticle]:
        """Parse Yahoo Finance news item into NewsArticle."""
        try:
            # Yahoo news has various formats
            title = item.get("title", "")
            if not title:
                return None

            # Parse timestamp
            published_ts = item.get("providerPublishTime", 0)
            if published_ts:
                published_at = datetime.fromtimestamp(published_ts)
            else:
                published_at = datetime.utcnow()

            # Extract URL
            url = item.get("link", "")
            if not url:
                # Sometimes it's under different keys
                url = item.get("url", item.get("guid", ""))

            if not url:
                return None

            return NewsArticle(
                title=title,
                url=url,
                source=item.get("publisher", "Yahoo Finance"),
                published_at=published_at,
                description=item.get("summary", item.get("description", "")),
                author=item.get("author"),
                image_url=self._extract_thumbnail(item),
                symbols=symbols
            )

        except Exception as e:
            logger.warning(f"Error parsing Yahoo news item: {e}")
            return None

    def _extract_thumbnail(self, item: Dict) -> Optional[str]:
        """Extract thumbnail URL from Yahoo news item."""
        try:
            thumbnail = item.get("thumbnail", {})
            if isinstance(thumbnail, dict):
                resolutions = thumbnail.get("resolutions", [])
                if resolutions and len(resolutions) > 0:
                    return resolutions[0].get("url")
            return None
        except Exception:
            return None


class NewsAPIFetcher(NewsFetcher):
    """
    Fetch news from NewsAPI.org.

    Requires NEWSAPI_KEY in settings.
    Free tier: 100 requests/day, 1 month old articles max.
    """

    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://newsapi.org/v2"

    @property
    def source_name(self) -> str:
        return "newsapi"

    def fetch_news(self, symbols: List[str], limit: int = 50) -> List[NewsArticle]:
        """Fetch news for specific symbols from NewsAPI."""
        if not self.api_key:
            logger.warning("NewsAPI key not configured")
            return []

        articles = []

        try:
            import httpx

            # Build query from symbols
            query = " OR ".join(symbols)

            with httpx.Client(timeout=10.0) as client:
                response = client.get(
                    f"{self.base_url}/everything",
                    params={
                        "q": query,
                        "apiKey": self.api_key,
                        "language": "en",
                        "sortBy": "publishedAt",
                        "pageSize": min(limit, 100)
                    }
                )

                if response.status_code == 200:
                    data = response.json()
                    for item in data.get("articles", []):
                        article = self._parse_newsapi_article(item, symbols)
                        if article:
                            articles.append(article)
                else:
                    logger.warning(f"NewsAPI error: {response.status_code}")

        except Exception as e:
            logger.error(f"Error fetching from NewsAPI: {e}")

        return articles[:limit]

    def fetch_general_news(self, limit: int = 50) -> List[NewsArticle]:
        """Fetch general business/market news."""
        if not self.api_key:
            return []

        articles = []

        try:
            import httpx

            with httpx.Client(timeout=10.0) as client:
                response = client.get(
                    f"{self.base_url}/top-headlines",
                    params={
                        "apiKey": self.api_key,
                        "category": "business",
                        "language": "en",
                        "pageSize": min(limit, 100)
                    }
                )

                if response.status_code == 200:
                    data = response.json()
                    for item in data.get("articles", []):
                        article = self._parse_newsapi_article(item, [])
                        if article:
                            articles.append(article)

        except Exception as e:
            logger.error(f"Error fetching general news from NewsAPI: {e}")

        return articles[:limit]

    def _parse_newsapi_article(self, item: Dict, symbols: List[str]) -> Optional[NewsArticle]:
        """Parse NewsAPI article into NewsArticle."""
        try:
            title = item.get("title", "")
            url = item.get("url", "")

            if not title or not url:
                return None

            # Parse date
            published_str = item.get("publishedAt", "")
            try:
                published_at = datetime.fromisoformat(published_str.replace("Z", "+00:00"))
            except Exception:
                published_at = datetime.utcnow()

            source_info = item.get("source", {})
            source = source_info.get("name", "Unknown") if isinstance(source_info, dict) else "Unknown"

            return NewsArticle(
                title=title,
                url=url,
                source=source,
                published_at=published_at,
                description=item.get("description"),
                author=item.get("author"),
                image_url=item.get("urlToImage"),
                symbols=symbols
            )

        except Exception as e:
            logger.warning(f"Error parsing NewsAPI article: {e}")
            return None


class AggregatedNewsFetcher:
    """
    Aggregates news from multiple sources.

    Deduplicates articles and provides a unified interface.
    """

    def __init__(self, fetchers: Optional[List[NewsFetcher]] = None):
        self.fetchers = fetchers or []
        self._seen_urls = set()
        self._seen_hashes = set()

    def add_fetcher(self, fetcher: NewsFetcher):
        """Add a news fetcher to the aggregator."""
        self.fetchers.append(fetcher)

    def fetch_news(self, symbols: List[str], limit: int = 50) -> List[NewsArticle]:
        """Fetch news from all sources and deduplicate."""
        all_articles = []

        for fetcher in self.fetchers:
            try:
                articles = fetcher.fetch_news(symbols, limit)
                for article in articles:
                    if self._is_unique(article):
                        all_articles.append(article)
            except Exception as e:
                logger.error(f"Error in {fetcher.source_name}: {e}")

        # Sort by published date (newest first)
        all_articles.sort(key=lambda a: a.published_at or datetime.min, reverse=True)

        return all_articles[:limit]

    def fetch_general_news(self, limit: int = 50) -> List[NewsArticle]:
        """Fetch general news from all sources."""
        all_articles = []

        for fetcher in self.fetchers:
            try:
                articles = fetcher.fetch_general_news(limit)
                for article in articles:
                    if self._is_unique(article):
                        all_articles.append(article)
            except Exception as e:
                logger.error(f"Error in {fetcher.source_name}: {e}")

        all_articles.sort(key=lambda a: a.published_at or datetime.min, reverse=True)

        return all_articles[:limit]

    def _is_unique(self, article: NewsArticle) -> bool:
        """Check if article is unique (not seen before)."""
        # Check URL
        if article.url in self._seen_urls:
            return False
        self._seen_urls.add(article.url)

        # Check content hash
        content_hash = hashlib.md5(
            f"{article.title}{article.description or ''}".encode()
        ).hexdigest()

        if content_hash in self._seen_hashes:
            return False
        self._seen_hashes.add(content_hash)

        return True

    def clear_cache(self):
        """Clear the deduplication cache."""
        self._seen_urls.clear()
        self._seen_hashes.clear()


def create_news_fetcher() -> AggregatedNewsFetcher:
    """
    Factory function to create a configured news fetcher.

    Automatically configures available news sources based on settings.
    """
    from app.config import settings

    aggregator = AggregatedNewsFetcher()

    # Always add Yahoo Finance (no API key required)
    aggregator.add_fetcher(YahooFinanceNewsFetcher())

    # Add NewsAPI if configured
    newsapi_key = getattr(settings, 'NEWSAPI_KEY', None)
    if newsapi_key:
        aggregator.add_fetcher(NewsAPIFetcher(newsapi_key))
        logger.info("NewsAPI fetcher enabled")

    return aggregator
