"""
FastAPI routes for Analytics endpoints.
News, sentiment, trending, etc.
"""

import logging
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.connection import engine
from app.features.analytics.services import AnalyticsService
from app.features.analytics.schema import (
    NewsListResponse,
    NewsArticleResponse,
    SentimentResponse,
    TrendingResponse,
    AnalyticsStats,
    PaginationMeta
)

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/analytics",
    tags=["Analytics"],
    responses={404: {"description": "Not found"}}
)


def get_db():
    """Get database session dependency."""
    from sqlalchemy.orm import sessionmaker
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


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

