"""
Pydantic schemas for Analytics/News API.
"""

from datetime import datetime
from typing import List, Optional, Dict
from pydantic import BaseModel, Field


class NewsArticleResponse(BaseModel):
    """Response for a news article."""
    id: int
    title: str
    description: Optional[str] = None
    url: str
    source: str
    published_at: datetime
    category: Optional[str] = None
    author: Optional[str] = None
    symbols: List[str] = []


class NewsQueryRequest(BaseModel):
    """Request for news query."""
    symbol: Optional[str] = None
    source: Optional[str] = None
    category: Optional[str] = None
    from_date: Optional[datetime] = None
    to_date: Optional[datetime] = None
    limit: int = Field(50, ge=1, le=500)
    offset: int = Field(0, ge=0)


class SentimentData(BaseModel):
    """Sentiment scores."""
    positive: float
    negative: float
    neutral: float


class SentimentResponse(BaseModel):
    """Sentiment analysis response."""
    symbol: str
    sentiment: SentimentData
    article_count: int
    last_updated: datetime = Field(default_factory=datetime.utcnow)


class TrendingTopic(BaseModel):
    """Trending topic."""
    symbol: str
    mention_count: int


class TrendingResponse(BaseModel):
    """Trending topics response."""
    topics: List[TrendingTopic]
    period_days: int
    total_topics: int
    last_updated: datetime = Field(default_factory=datetime.utcnow)


class SourceInfo(BaseModel):
    """News source information."""
    source: str
    article_count: int


class CategoryInfo(BaseModel):
    """News category information."""
    category: str
    article_count: int


class AnalyticsStats(BaseModel):
    """Analytics statistics."""
    total_articles: int
    total_sources: int
    total_symbols: int
    top_sources: List[SourceInfo] = []
    categories: List[CategoryInfo] = []
    last_update: datetime


class PaginationMeta(BaseModel):
    """Pagination metadata."""
    limit: int
    offset: int
    total: int
    has_next: bool


class NewsListResponse(BaseModel):
    """Response for news list."""
    articles: List[NewsArticleResponse]
    pagination: PaginationMeta

