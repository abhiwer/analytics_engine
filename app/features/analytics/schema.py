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


# ==================== Sector/Industry Schemas ====================

class SectorInfo(BaseModel):
    """Sector information."""
    id: int
    name: str
    description: Optional[str] = None
    color_code: Optional[str] = None


class IndustryInfo(BaseModel):
    """Industry information."""
    id: int
    name: str
    description: Optional[str] = None
    sector_id: int


class SectorListResponse(BaseModel):
    """Response for sector list."""
    sectors: List[SectorInfo]
    total: int


class IndustryListResponse(BaseModel):
    """Response for industry list."""
    industries: List[IndustryInfo]
    sector_id: int
    total: int


class SectorSentimentResponse(BaseModel):
    """Sentiment analysis response for a sector."""
    sector_id: int
    sector_name: str
    sentiment: SentimentData
    article_count: int
    last_updated: datetime = Field(default_factory=datetime.utcnow)


class SectorNewsVolume(BaseModel):
    """News volume for a sector."""
    sector_id: int
    sector_name: str
    article_count: int


class SectorNewsVolumeResponse(BaseModel):
    """Response for news volume by sector."""
    sectors: List[SectorNewsVolume]
    period_days: int
    last_updated: datetime = Field(default_factory=datetime.utcnow)


# ==================== News-Price Correlation Schemas ====================

class NewsImpactEvent(BaseModel):
    """A single news event with price impact."""
    article_id: int
    title: str
    published_at: datetime
    sentiment: SentimentData
    sentiment_score: float
    price_before: float
    price_after: float
    price_change_pct: float
    category: Optional[str] = None


class NewsImpactSummary(BaseModel):
    """Summary of news impact analysis."""
    total_articles: int
    analyzed_events: int = 0
    avg_positive_news_impact: float = 0
    avg_negative_news_impact: float = 0
    sentiment_correlation: Optional[str] = None


class NewsImpactResponse(BaseModel):
    """Response for news impact analysis."""
    symbol: str
    events: List[NewsImpactEvent]
    summary: NewsImpactSummary


class NewsDrivenMover(BaseModel):
    """A symbol that moved significantly with news."""
    symbol: str
    article_title: str
    published_at: datetime
    price_change_pct: float
    sentiment_score: float
    category: Optional[str] = None
    mention_count: int


class NewsDrivenMoversResponse(BaseModel):
    """Response for news-driven movers."""
    movers: List[NewsDrivenMover]
    period_days: int
    min_price_change_pct: float
    last_updated: datetime = Field(default_factory=datetime.utcnow)


class SymbolCorrelation(BaseModel):
    """Correlation data for a single symbol."""
    symbol: str
    analyzed_events: int
    avg_positive_impact: float
    avg_negative_impact: float
    correlation: Optional[str] = None


class SectorCorrelationResponse(BaseModel):
    """Response for sector news-price correlation."""
    sector_id: int
    sector_name: str
    symbols_analyzed: int
    avg_positive_news_impact: float
    avg_negative_news_impact: float
    symbol_correlations: List[SymbolCorrelation]
    last_updated: datetime = Field(default_factory=datetime.utcnow)

