"""
FastAPI routes for Analytics endpoints.
News, sentiment, trending, etc.
"""

import logging
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.features.analytics.services import AnalyticsService
from app.features.analytics.schema import (
    NewsListResponse,
    NewsArticleResponse,
    SentimentResponse,
    TrendingResponse,
    AnalyticsStats,
    PaginationMeta,
    SectorSentimentResponse,
    SectorNewsVolumeResponse,
    SectorListResponse,
    IndustryListResponse,
    NewsImpactResponse,
    NewsDrivenMoversResponse,
    SectorCorrelationResponse
)

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/analytics",
    tags=["Analytics"],
    responses={404: {"description": "Not found"}}
)


@router.get("/news", response_model=NewsListResponse)
async def get_news(
    symbol: Optional[str] = Query(None),
    source: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    from_date: Optional[datetime] = Query(None),
    to_date: Optional[datetime] = Query(None),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db)
):
    """
    Get news articles with optional filtering.

    Args:
        symbol: Filter by symbol mentioned in article
        source: Filter by news source
        category: Filter by article category (earnings, acquisition, ipo, regulation, etc.)
        from_date: Filter articles from this date
        to_date: Filter articles until this date
        limit: Number of articles (default 50, max 500)
        offset: Pagination offset

    Returns:
        List of news articles with pagination
    """
    try:
        service = AnalyticsService(db)
        result = service.get_news(
            symbol=symbol,
            source=source,
            category=category,
            from_date=from_date,
            to_date=to_date,
            limit=limit,
            offset=offset
        )

        return NewsListResponse(
            articles=[NewsArticleResponse(**a) for a in result['articles']],
            pagination=PaginationMeta(**result['pagination'])
        )

    except Exception as e:
        logger.error(f"Error getting news: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/news/{symbol}", response_model=NewsListResponse)
async def get_news_by_symbol(
    symbol: str,
    days_back: int = Query(30, ge=1, le=365),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """
    Get news articles for a specific symbol.

    Args:
        symbol: Stock/crypto symbol
        days_back: Number of days to look back (default 30)
        limit: Number of articles to return

    Returns:
        News articles for symbol
    """
    try:
        service = AnalyticsService(db)
        result = service.get_news(
            symbol=symbol,
            limit=limit,
            offset=0
        )

        return NewsListResponse(
            articles=[NewsArticleResponse(**a) for a in result['articles']],
            pagination=PaginationMeta(**result['pagination'])
        )

    except Exception as e:
        logger.error(f"Error getting news for symbol: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sentiment/{symbol}", response_model=SentimentResponse)
async def get_sentiment(
    symbol: str,
    days_back: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db)
):
    """
    Get sentiment analysis for a symbol.

    Args:
        symbol: Stock/crypto symbol
        days_back: Number of days to analyze

    Returns:
        Sentiment scores and trends
    """
    try:
        service = AnalyticsService(db)
        result = service.get_sentiment_for_symbol(symbol, days=days_back)

        if 'error' in result:
            raise HTTPException(status_code=404, detail=result['error'])

        return SentimentResponse(**result)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting sentiment: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/trending", response_model=TrendingResponse)
async def get_trending(
    period_days: int = Query(7, ge=1, le=90),
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """
    Get trending symbols and topics.

    Args:
        period_days: Time period to analyze (days)
        limit: Number of trending items to return

    Returns:
        Trending symbols by news mention count
    """
    try:
        service = AnalyticsService(db)
        topics = service.get_trending_topics(limit=limit, days=period_days)

        return TrendingResponse(
            topics=topics,
            period_days=period_days,
            total_topics=len(topics)
        )

    except Exception as e:
        logger.error(f"Error getting trending: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sources")
async def get_sources(db: Session = Depends(get_db)):
    """
    Get all news sources with article counts.

    Returns:
        List of sources and their article counts
    """
    try:
        service = AnalyticsService(db)
        sources = service.repo.get_sources()

        return {
            "sources": [
                {"source": s[0], "article_count": s[1]}
                for s in sources
            ],
            "total": len(sources)
        }

    except Exception as e:
        logger.error(f"Error getting sources: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/categories")
async def get_categories(db: Session = Depends(get_db)):
    """
    Get all news categories with article counts.

    Returns:
        List of categories and their article counts
    """
    try:
        service = AnalyticsService(db)
        categories = service.repo.get_categories()

        return {
            "categories": [
                {"category": c[0], "article_count": c[1]}
                for c in categories
            ],
            "total": len(categories)
        }

    except Exception as e:
        logger.error(f"Error getting categories: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/stats", response_model=AnalyticsStats)
async def get_stats(db: Session = Depends(get_db)):
    """
    Get analytics statistics.

    Returns:
        Overall analytics statistics
    """
    try:
        service = AnalyticsService(db)
        stats = service.get_stats()

        return AnalyticsStats(**stats)

    except Exception as e:
        logger.error(f"Error getting stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/articles/ingest")
async def ingest_article(
    title: str,
    url: str,
    source: str,
    published_at: datetime,
    description: Optional[str] = None,
    author: Optional[str] = None,
    image_url: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    Ingest a new article (for testing/manual ingestion).

    Args:
        title: Article title
        url: Article URL
        source: News source
        published_at: Publication datetime
        description: Article description
        author: Article author
        image_url: Image URL

    Returns:
        Processed article data
    """
    try:
        service = AnalyticsService(db)
        result = service.process_article(
            title=title,
            url=url,
            source=source,
            published_at=published_at,
            description=description,
            author=author,
            image_url=image_url
        )

        if not result:
            raise HTTPException(
                status_code=409,
                detail="Article is a duplicate or invalid"
            )

        return {"status": "success", "article": result}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error ingesting article: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/fetch")
async def fetch_news(
    symbols: Optional[str] = Query(None, description="Comma-separated symbols to fetch news for"),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """
    Fetch news from external sources and store in database.

    Args:
        symbols: Optional comma-separated list of symbols (e.g., "AAPL,MSFT,GOOGL")
        limit: Maximum number of articles to fetch (default: 50, max: 100)

    Returns:
        Fetch statistics including stored/duplicate counts
    """
    try:
        service = AnalyticsService(db)

        # Parse symbols if provided
        symbol_list = None
        if symbols:
            symbol_list = [s.strip().upper() for s in symbols.split(",") if s.strip()]

        result = service.fetch_and_store_news(symbols=symbol_list, limit=limit)

        if result.get("status") == "error":
            raise HTTPException(status_code=502, detail=result.get("message", "Fetch failed"))

        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching news: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/fetch/preview")
async def preview_news(
    symbols: Optional[str] = Query(None, description="Comma-separated symbols"),
    limit: int = Query(10, ge=1, le=50)
):
    """
    Preview news from external sources without storing.

    Useful for testing news fetcher configuration.

    Args:
        symbols: Optional comma-separated list of symbols
        limit: Maximum articles to preview

    Returns:
        List of fetched articles (not stored)
    """
    try:
        from app.features.analytics.news_fetcher import create_news_fetcher

        fetcher = create_news_fetcher()

        if symbols:
            symbol_list = [s.strip().upper() for s in symbols.split(",") if s.strip()]
            articles = fetcher.fetch_news(symbol_list, limit)
        else:
            articles = fetcher.fetch_general_news(limit)

        return {
            "articles": [a.to_dict() for a in articles],
            "total": len(articles),
            "symbols": symbols
        }

    except Exception as e:
        logger.error(f"Error previewing news: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== Sector/Industry News Endpoints ====================

@router.get("/sectors", response_model=SectorListResponse)
async def get_sectors(db: Session = Depends(get_db)):
    """
    Get all available sectors.

    Returns:
        List of sectors with basic info
    """
    try:
        service = AnalyticsService(db)
        sectors = service.get_all_sectors()

        return SectorListResponse(
            sectors=sectors,
            total=len(sectors)
        )

    except Exception as e:
        logger.error(f"Error getting sectors: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sectors/{sector_id}/industries", response_model=IndustryListResponse)
async def get_industries_by_sector(
    sector_id: int,
    db: Session = Depends(get_db)
):
    """
    Get all industries within a sector.

    Args:
        sector_id: The sector ID

    Returns:
        List of industries in the sector
    """
    try:
        service = AnalyticsService(db)
        industries = service.get_industries_by_sector(sector_id)

        return IndustryListResponse(
            industries=industries,
            sector_id=sector_id,
            total=len(industries)
        )

    except Exception as e:
        logger.error(f"Error getting industries: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sectors/{sector_id}/news", response_model=NewsListResponse)
async def get_news_by_sector(
    sector_id: int,
    from_date: Optional[datetime] = Query(None),
    to_date: Optional[datetime] = Query(None),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db)
):
    """
    Get news articles for a specific sector.

    Args:
        sector_id: The sector ID to filter by
        from_date: Filter articles from this date
        to_date: Filter articles until this date
        limit: Number of articles (default 50, max 500)
        offset: Pagination offset

    Returns:
        List of news articles with pagination
    """
    try:
        service = AnalyticsService(db)
        result = service.get_news_by_sector(
            sector_id=sector_id,
            from_date=from_date,
            to_date=to_date,
            limit=limit,
            offset=offset
        )

        return NewsListResponse(
            articles=[NewsArticleResponse(**a) for a in result['articles']],
            pagination=PaginationMeta(**result['pagination'])
        )

    except Exception as e:
        logger.error(f"Error getting sector news: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/industries/{industry_id}/news", response_model=NewsListResponse)
async def get_news_by_industry(
    industry_id: int,
    from_date: Optional[datetime] = Query(None),
    to_date: Optional[datetime] = Query(None),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db)
):
    """
    Get news articles for a specific industry.

    Args:
        industry_id: The industry ID to filter by
        from_date: Filter articles from this date
        to_date: Filter articles until this date
        limit: Number of articles (default 50, max 500)
        offset: Pagination offset

    Returns:
        List of news articles with pagination
    """
    try:
        service = AnalyticsService(db)
        result = service.get_news_by_industry(
            industry_id=industry_id,
            from_date=from_date,
            to_date=to_date,
            limit=limit,
            offset=offset
        )

        return NewsListResponse(
            articles=[NewsArticleResponse(**a) for a in result['articles']],
            pagination=PaginationMeta(**result['pagination'])
        )

    except Exception as e:
        logger.error(f"Error getting industry news: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sectors/{sector_id}/sentiment", response_model=SectorSentimentResponse)
async def get_sector_sentiment(
    sector_id: int,
    days_back: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db)
):
    """
    Get aggregated sentiment for a sector.

    Args:
        sector_id: The sector ID
        days_back: Number of days to analyze (default 30)

    Returns:
        Aggregated sentiment scores for the sector
    """
    try:
        service = AnalyticsService(db)
        result = service.get_sentiment_by_sector(sector_id, days=days_back)

        if 'error' in result:
            raise HTTPException(status_code=404, detail=result['error'])

        return SectorSentimentResponse(**result)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting sector sentiment: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sectors/{sector_id}/trending", response_model=TrendingResponse)
async def get_sector_trending(
    sector_id: int,
    period_days: int = Query(7, ge=1, le=90),
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """
    Get trending symbols within a sector by news volume.

    Args:
        sector_id: The sector ID
        period_days: Time period to analyze (days)
        limit: Number of trending items to return

    Returns:
        Trending symbols in the sector by news mention count
    """
    try:
        service = AnalyticsService(db)
        topics = service.get_trending_by_sector(
            sector_id=sector_id,
            limit=limit,
            days=period_days
        )

        return TrendingResponse(
            topics=topics,
            period_days=period_days,
            total_topics=len(topics)
        )

    except Exception as e:
        logger.error(f"Error getting sector trending: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sectors/news-volume", response_model=SectorNewsVolumeResponse)
async def get_news_volume_by_sector(
    period_days: int = Query(7, ge=1, le=90),
    db: Session = Depends(get_db)
):
    """
    Get news article counts grouped by sector.

    Args:
        period_days: Time period to analyze (days)

    Returns:
        News volume for each sector
    """
    try:
        service = AnalyticsService(db)
        volumes = service.get_news_volume_by_sector(days=period_days)

        return SectorNewsVolumeResponse(
            sectors=volumes,
            period_days=period_days
        )

    except Exception as e:
        logger.error(f"Error getting news volume: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== News-Price Correlation Endpoints ====================

@router.get("/correlation/{symbol}", response_model=NewsImpactResponse)
async def get_news_impact(
    symbol: str,
    days_back: int = Query(30, ge=1, le=365),
    days_after_news: int = Query(3, ge=1, le=14),
    db: Session = Depends(get_db)
):
    """
    Analyze the impact of news on price movements for a symbol.

    Correlates news sentiment with subsequent price changes.

    Args:
        symbol: Stock/crypto symbol
        days_back: Number of days to look back for news (default 30)
        days_after_news: Days after news to measure price impact (default 3)

    Returns:
        List of news events with their price impact
    """
    try:
        service = AnalyticsService(db)
        result = service.analyze_news_impact(
            symbol=symbol.upper(),
            days_back=days_back,
            days_after_news=days_after_news
        )

        if 'error' in result:
            raise HTTPException(status_code=404, detail=result['error'])

        return NewsImpactResponse(**result)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error analyzing news impact: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/correlation/movers/news-driven", response_model=NewsDrivenMoversResponse)
async def get_news_driven_movers(
    days_back: int = Query(7, ge=1, le=30),
    min_price_change_pct: float = Query(3.0, ge=1.0, le=50.0),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """
    Find symbols with significant price moves that coincided with news.

    Returns symbols where news may have driven price movement.

    Args:
        days_back: Number of days to look back (default 7)
        min_price_change_pct: Minimum absolute price change % to include (default 3.0)
        limit: Maximum results to return (default 20)

    Returns:
        List of news-driven movers with price and sentiment data
    """
    try:
        service = AnalyticsService(db)
        movers = service.get_news_driven_movers(
            days_back=days_back,
            min_price_change_pct=min_price_change_pct,
            limit=limit
        )

        return NewsDrivenMoversResponse(
            movers=movers,
            period_days=days_back,
            min_price_change_pct=min_price_change_pct
        )

    except Exception as e:
        logger.error(f"Error getting news-driven movers: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/correlation/sectors/{sector_id}", response_model=SectorCorrelationResponse)
async def get_sector_correlation(
    sector_id: int,
    days_back: int = Query(30, ge=1, le=90),
    db: Session = Depends(get_db)
):
    """
    Analyze news-price correlation for an entire sector.

    Aggregates correlation data across all symbols in the sector.

    Args:
        sector_id: The sector ID
        days_back: Number of days to analyze (default 30)

    Returns:
        Sector-wide correlation analysis with per-symbol breakdown
    """
    try:
        service = AnalyticsService(db)
        result = service.get_sector_news_price_correlation(
            sector_id=sector_id,
            days_back=days_back
        )

        if 'error' in result:
            raise HTTPException(status_code=404, detail=result['error'])

        return SectorCorrelationResponse(**result)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting sector correlation: {e}")
        raise HTTPException(status_code=500, detail=str(e))

