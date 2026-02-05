"""
Pytest configuration and shared fixtures.
"""

import os
import pytest
from unittest.mock import MagicMock


@pytest.fixture(scope="session", autouse=True)
def set_test_environment():
    """Set environment variables for testing."""
    os.environ.setdefault("DB_USER", "test")
    os.environ.setdefault("DB_PASSWORD", "test")
    os.environ.setdefault("DB_HOST", "localhost")
    os.environ.setdefault("DB_NAME", "test_db")
    os.environ.setdefault("ENVIRONMENT", "testing")
    yield


@pytest.fixture
def mock_db_session():
    """Create a mock database session."""
    session = MagicMock()
    session.commit = MagicMock()
    session.rollback = MagicMock()
    session.close = MagicMock()
    return session


@pytest.fixture
def mock_cache():
    """Create a mock cache manager."""
    cache = MagicMock()
    cache.get.return_value = None
    cache.set.return_value = True
    cache.delete.return_value = True
    cache.get_stats.return_value = {"backend": "mock", "hits": 0, "misses": 0}
    return cache


@pytest.fixture
def sample_article_data():
    """Sample news article data for testing."""
    from datetime import datetime

    return {
        "title": "Test Article Title",
        "url": "https://example.com/test-article",
        "source": "Test Source",
        "published_at": datetime(2024, 1, 15, 12, 0, 0),
        "description": "Test article description",
        "author": "Test Author",
        "image_url": "https://example.com/image.jpg",
        "symbols": ["AAPL", "MSFT"]
    }


@pytest.fixture
def sample_stock_data():
    """Sample stock data for testing."""
    return {
        "symbol": "AAPL",
        "name": "Apple Inc.",
        "price": 185.50,
        "change": 2.50,
        "change_percent": 1.37,
        "volume": 50000000,
        "market_cap": 2900000000000
    }
