"""
Tests for app.features.analytics.news_fetcher module.
"""

import pytest
from datetime import datetime
from unittest.mock import MagicMock, patch

from app.features.analytics.news_fetcher import (
    NewsArticle,
    YahooFinanceNewsFetcher,
    NewsAPIFetcher,
    AggregatedNewsFetcher,
    create_news_fetcher,
)


class TestNewsArticle:
    """Tests for NewsArticle dataclass."""

    def test_basic_creation(self):
        article = NewsArticle(
            title="Test Article",
            url="https://example.com/article",
            source="Test Source",
            published_at=datetime(2024, 1, 15, 12, 0, 0)
        )

        assert article.title == "Test Article"
        assert article.url == "https://example.com/article"
        assert article.source == "Test Source"
        assert article.symbols == []

    def test_full_creation(self):
        article = NewsArticle(
            title="AAPL Earnings Report",
            url="https://example.com/aapl",
            source="Financial Times",
            published_at=datetime(2024, 1, 15),
            description="Apple reports quarterly earnings",
            author="John Doe",
            image_url="https://example.com/image.jpg",
            symbols=["AAPL"]
        )

        assert article.description == "Apple reports quarterly earnings"
        assert article.author == "John Doe"
        assert article.image_url == "https://example.com/image.jpg"
        assert article.symbols == ["AAPL"]

    def test_to_dict(self):
        article = NewsArticle(
            title="Test",
            url="https://example.com",
            source="Test Source",
            published_at=datetime(2024, 1, 15, 12, 0, 0),
            symbols=["AAPL", "MSFT"]
        )

        result = article.to_dict()

        assert result["title"] == "Test"
        assert result["url"] == "https://example.com"
        assert result["source"] == "Test Source"
        assert "2024-01-15" in result["published_at"]
        assert result["symbols"] == ["AAPL", "MSFT"]

    def test_to_dict_with_none_published_at(self):
        article = NewsArticle(
            title="Test",
            url="https://example.com",
            source="Test",
            published_at=None
        )

        result = article.to_dict()
        assert result["published_at"] is None


class TestYahooFinanceNewsFetcher:
    """Tests for YahooFinanceNewsFetcher class."""

    @pytest.fixture
    def fetcher(self):
        return YahooFinanceNewsFetcher()

    def test_source_name(self, fetcher):
        assert fetcher.source_name == "yahoo_finance"

    def test_fetch_news_success(self, fetcher):
        mock_news = [
            {
                "title": "Apple News",
                "link": "https://finance.yahoo.com/news/1",
                "providerPublishTime": 1705320000,
                "publisher": "Yahoo Finance",
                "summary": "Apple news summary"
            }
        ]

        with patch("yfinance.Ticker") as mock_ticker:
            mock_instance = MagicMock()
            mock_instance.news = mock_news
            mock_ticker.return_value = mock_instance

            articles = fetcher.fetch_news(["AAPL"], limit=10)

            assert len(articles) >= 1
            assert articles[0].title == "Apple News"

    def test_fetch_news_empty_result(self, fetcher):
        with patch("yfinance.Ticker") as mock_ticker:
            mock_instance = MagicMock()
            mock_instance.news = []
            mock_ticker.return_value = mock_instance

            articles = fetcher.fetch_news(["AAPL"], limit=10)

            assert articles == []

    def test_fetch_news_handles_exception(self, fetcher):
        with patch("yfinance.Ticker") as mock_ticker:
            mock_ticker.side_effect = Exception("API Error")

            articles = fetcher.fetch_news(["AAPL"], limit=10)

            assert articles == []

    def test_fetch_news_handles_import_error(self, fetcher):
        with patch.dict("sys.modules", {"yfinance": None}):
            with patch("builtins.__import__", side_effect=ImportError):
                articles = fetcher.fetch_news(["AAPL"], limit=10)
                # Should handle gracefully

    def test_fetch_general_news(self, fetcher):
        with patch.object(fetcher, "fetch_news") as mock_fetch:
            mock_fetch.return_value = []

            fetcher.fetch_general_news(limit=50)

            # Should call fetch_news with indices
            mock_fetch.assert_called_once()
            symbols = mock_fetch.call_args[0][0]
            assert "^GSPC" in symbols or "SPY" in symbols

    def test_parse_yahoo_news_valid(self, fetcher):
        item = {
            "title": "Test Article",
            "link": "https://example.com",
            "providerPublishTime": 1705320000,
            "publisher": "Yahoo Finance",
            "summary": "Article summary"
        }

        result = fetcher._parse_yahoo_news(item, ["AAPL"])

        assert result is not None
        assert result.title == "Test Article"
        assert result.url == "https://example.com"
        assert "AAPL" in result.symbols

    def test_parse_yahoo_news_no_title(self, fetcher):
        item = {"link": "https://example.com"}

        result = fetcher._parse_yahoo_news(item, ["AAPL"])

        assert result is None

    def test_parse_yahoo_news_no_url(self, fetcher):
        item = {"title": "Test"}

        result = fetcher._parse_yahoo_news(item, ["AAPL"])

        assert result is None

    def test_extract_thumbnail(self, fetcher):
        item = {
            "thumbnail": {
                "resolutions": [
                    {"url": "https://example.com/small.jpg"},
                    {"url": "https://example.com/large.jpg"}
                ]
            }
        }

        result = fetcher._extract_thumbnail(item)

        assert result == "https://example.com/small.jpg"

    def test_extract_thumbnail_no_thumbnail(self, fetcher):
        item = {}

        result = fetcher._extract_thumbnail(item)

        assert result is None


class TestNewsAPIFetcher:
    """Tests for NewsAPIFetcher class."""

    @pytest.fixture
    def fetcher(self):
        return NewsAPIFetcher(api_key="test_api_key")

    def test_source_name(self, fetcher):
        assert fetcher.source_name == "newsapi"

    def test_fetch_news_no_api_key(self):
        fetcher = NewsAPIFetcher(api_key=None)
        articles = fetcher.fetch_news(["AAPL"], limit=10)
        assert articles == []

    def test_fetch_news_success(self, fetcher):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "articles": [
                {
                    "title": "Test Article",
                    "url": "https://example.com",
                    "publishedAt": "2024-01-15T12:00:00Z",
                    "source": {"name": "Test Source"},
                    "description": "Test description"
                }
            ]
        }

        with patch("httpx.Client") as mock_client:
            mock_client.return_value.__enter__.return_value.get.return_value = mock_response

            articles = fetcher.fetch_news(["AAPL"], limit=10)

            assert len(articles) == 1
            assert articles[0].title == "Test Article"

    def test_fetch_news_api_error(self, fetcher):
        mock_response = MagicMock()
        mock_response.status_code = 401

        with patch("httpx.Client") as mock_client:
            mock_client.return_value.__enter__.return_value.get.return_value = mock_response

            articles = fetcher.fetch_news(["AAPL"], limit=10)

            assert articles == []

    def test_fetch_general_news_no_api_key(self):
        fetcher = NewsAPIFetcher(api_key=None)
        articles = fetcher.fetch_general_news(limit=10)
        assert articles == []

    def test_parse_newsapi_article_valid(self, fetcher):
        item = {
            "title": "Test Article",
            "url": "https://example.com",
            "publishedAt": "2024-01-15T12:00:00Z",
            "source": {"name": "Test Source"},
            "description": "Description",
            "author": "John Doe",
            "urlToImage": "https://example.com/image.jpg"
        }

        result = fetcher._parse_newsapi_article(item, ["AAPL"])

        assert result is not None
        assert result.title == "Test Article"
        assert result.source == "Test Source"
        assert result.author == "John Doe"

    def test_parse_newsapi_article_no_title(self, fetcher):
        item = {"url": "https://example.com"}

        result = fetcher._parse_newsapi_article(item, [])

        assert result is None


class TestAggregatedNewsFetcher:
    """Tests for AggregatedNewsFetcher class."""

    @pytest.fixture
    def aggregator(self):
        return AggregatedNewsFetcher()

    def test_add_fetcher(self, aggregator):
        mock_fetcher = MagicMock()
        mock_fetcher.source_name = "test"

        aggregator.add_fetcher(mock_fetcher)

        assert len(aggregator.fetchers) == 1

    def test_fetch_news_aggregates_sources(self, aggregator):
        fetcher1 = MagicMock()
        fetcher1.source_name = "source1"
        fetcher1.fetch_news.return_value = [
            NewsArticle(
                title="Article 1",
                url="https://example.com/1",
                source="Source 1",
                published_at=datetime(2024, 1, 15)
            )
        ]

        fetcher2 = MagicMock()
        fetcher2.source_name = "source2"
        fetcher2.fetch_news.return_value = [
            NewsArticle(
                title="Article 2",
                url="https://example.com/2",
                source="Source 2",
                published_at=datetime(2024, 1, 14)
            )
        ]

        aggregator.add_fetcher(fetcher1)
        aggregator.add_fetcher(fetcher2)

        articles = aggregator.fetch_news(["AAPL"], limit=10)

        assert len(articles) == 2

    def test_fetch_news_deduplicates_by_url(self, aggregator):
        fetcher1 = MagicMock()
        fetcher1.source_name = "source1"
        fetcher1.fetch_news.return_value = [
            NewsArticle(
                title="Same Article",
                url="https://example.com/same",
                source="Source 1",
                published_at=datetime(2024, 1, 15)
            )
        ]

        fetcher2 = MagicMock()
        fetcher2.source_name = "source2"
        fetcher2.fetch_news.return_value = [
            NewsArticle(
                title="Same Article",
                url="https://example.com/same",  # Same URL
                source="Source 2",
                published_at=datetime(2024, 1, 15)
            )
        ]

        aggregator.add_fetcher(fetcher1)
        aggregator.add_fetcher(fetcher2)

        articles = aggregator.fetch_news(["AAPL"], limit=10)

        assert len(articles) == 1

    def test_fetch_news_deduplicates_by_content(self, aggregator):
        fetcher1 = MagicMock()
        fetcher1.source_name = "source1"
        fetcher1.fetch_news.return_value = [
            NewsArticle(
                title="Same Title",
                url="https://example.com/1",
                source="Source 1",
                published_at=datetime(2024, 1, 15),
                description="Same description"
            )
        ]

        fetcher2 = MagicMock()
        fetcher2.source_name = "source2"
        fetcher2.fetch_news.return_value = [
            NewsArticle(
                title="Same Title",
                url="https://example.com/2",  # Different URL
                source="Source 2",
                published_at=datetime(2024, 1, 15),
                description="Same description"  # But same content
            )
        ]

        aggregator.add_fetcher(fetcher1)
        aggregator.add_fetcher(fetcher2)

        articles = aggregator.fetch_news(["AAPL"], limit=10)

        # Should dedupe based on content hash
        assert len(articles) == 1

    def test_fetch_news_sorts_by_date(self, aggregator):
        fetcher = MagicMock()
        fetcher.source_name = "test"
        fetcher.fetch_news.return_value = [
            NewsArticle(
                title="Old Article",
                url="https://example.com/old",
                source="Test",
                published_at=datetime(2024, 1, 10)
            ),
            NewsArticle(
                title="New Article",
                url="https://example.com/new",
                source="Test",
                published_at=datetime(2024, 1, 15)
            )
        ]

        aggregator.add_fetcher(fetcher)

        articles = aggregator.fetch_news(["AAPL"], limit=10)

        assert articles[0].title == "New Article"
        assert articles[1].title == "Old Article"

    def test_fetch_news_respects_limit(self, aggregator):
        fetcher = MagicMock()
        fetcher.source_name = "test"
        fetcher.fetch_news.return_value = [
            NewsArticle(
                title=f"Article {i}",
                url=f"https://example.com/{i}",
                source="Test",
                published_at=datetime(2024, 1, i + 1)
            )
            for i in range(10)
        ]

        aggregator.add_fetcher(fetcher)

        articles = aggregator.fetch_news(["AAPL"], limit=5)

        assert len(articles) == 5

    def test_fetch_news_handles_fetcher_exception(self, aggregator):
        fetcher1 = MagicMock()
        fetcher1.source_name = "failing"
        fetcher1.fetch_news.side_effect = Exception("Fetch failed")

        fetcher2 = MagicMock()
        fetcher2.source_name = "working"
        fetcher2.fetch_news.return_value = [
            NewsArticle(
                title="Working Article",
                url="https://example.com/1",
                source="Test",
                published_at=datetime(2024, 1, 15)
            )
        ]

        aggregator.add_fetcher(fetcher1)
        aggregator.add_fetcher(fetcher2)

        articles = aggregator.fetch_news(["AAPL"], limit=10)

        # Should still get articles from the working fetcher
        assert len(articles) == 1

    def test_clear_cache(self, aggregator):
        aggregator._seen_urls.add("https://example.com")
        aggregator._seen_hashes.add("abc123")

        aggregator.clear_cache()

        assert len(aggregator._seen_urls) == 0
        assert len(aggregator._seen_hashes) == 0

    def test_fetch_general_news(self, aggregator):
        fetcher = MagicMock()
        fetcher.source_name = "test"
        fetcher.fetch_general_news.return_value = [
            NewsArticle(
                title="General News",
                url="https://example.com/1",
                source="Test",
                published_at=datetime(2024, 1, 15)
            )
        ]

        aggregator.add_fetcher(fetcher)

        articles = aggregator.fetch_general_news(limit=10)

        assert len(articles) == 1


class TestCreateNewsFetcher:
    """Tests for create_news_fetcher factory function."""

    def test_creates_aggregator(self):
        with patch("app.config.settings") as mock_settings:
            mock_settings.NEWSAPI_KEY = None

            fetcher = create_news_fetcher()

            assert isinstance(fetcher, AggregatedNewsFetcher)
            assert len(fetcher.fetchers) >= 1  # At least Yahoo Finance

    def test_includes_yahoo_finance(self):
        with patch("app.config.settings") as mock_settings:
            mock_settings.NEWSAPI_KEY = None

            fetcher = create_news_fetcher()

            source_names = [f.source_name for f in fetcher.fetchers]
            assert "yahoo_finance" in source_names

    def test_includes_newsapi_when_configured(self):
        with patch("app.config.settings") as mock_settings:
            mock_settings.NEWSAPI_KEY = "test_key"

            fetcher = create_news_fetcher()

            source_names = [f.source_name for f in fetcher.fetchers]
            assert "newsapi" in source_names
