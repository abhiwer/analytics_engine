"""
Repository layer for Analytics/News Data.
Handles all database operations for news articles and sentiment data.
"""

from datetime import datetime, timedelta
from typing import List, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import and_, desc, func

from app.database.models import (
    NewsArticle, NewsSymbolMapping, NewsSectorMapping, NewsUpdate,
    SymbolSectorMapping, Sector, Industry
)


class AnalyticsRepository:
    """Repository for news and analytics data operations."""

    def __init__(self, db: Session):
        """Initialize with database session."""
        self.db = db

    def create_article(self,
                      title: str,
                      url: str,
                      source: str,
                      published_at: datetime,
                      description: Optional[str] = None,
                      author: Optional[str] = None,
                      image_url: Optional[str] = None,
                      content_hash: Optional[str] = None,
                      category: Optional[str] = None) -> NewsArticle:
        """Create a new news article."""
        article = NewsArticle(
            title=title,
            url=url,
            source=source,
            published_at=published_at,
            fetched_at=datetime.utcnow(),
            description=description,
            author=author,
            image_url=image_url,
            content_hash=content_hash,
            category=category
        )
        self.db.add(article)
        self.db.commit()
        self.db.refresh(article)
        return article

    def get_article_by_url(self, url: str) -> Optional[NewsArticle]:
        """Get article by URL."""
        return self.db.query(NewsArticle).filter(
            NewsArticle.url == url
        ).first()

    def get_article_by_hash(self, content_hash: str) -> Optional[NewsArticle]:
        """Get article by content hash (for deduplication)."""
        return self.db.query(NewsArticle).filter(
            NewsArticle.content_hash == content_hash
        ).first()

    def get_articles(self,
                    symbol: Optional[str] = None,
                    source: Optional[str] = None,
                    category: Optional[str] = None,
                    from_date: Optional[datetime] = None,
                    to_date: Optional[datetime] = None,
                    limit: int = 50,
                    offset: int = 0) -> Tuple[List[NewsArticle], int]:
        """Get articles with optional filtering."""
        query = self.db.query(NewsArticle)

        if symbol:
            # Join with symbol mappings
            query = query.join(NewsSymbolMapping).filter(
                NewsSymbolMapping.symbol == symbol
            )

        if source:
            query = query.filter(NewsArticle.source == source)

        if category:
            query = query.filter(NewsArticle.category == category)

        if from_date:
            query = query.filter(NewsArticle.published_at >= from_date)

        if to_date:
            query = query.filter(NewsArticle.published_at <= to_date)

        total = query.count()

        articles = query.order_by(
            desc(NewsArticle.published_at)
        ).limit(limit).offset(offset).all()

        return articles, total

    def get_latest_articles(self, limit: int = 20) -> List[NewsArticle]:
        """Get latest news articles."""
        return self.db.query(NewsArticle).order_by(
            desc(NewsArticle.published_at)
        ).limit(limit).all()

    def create_symbol_mapping(self,
                             article_id: int,
                             symbol: str,
                             relevance_score: float,
                             extraction_method: str = "keyword") -> NewsSymbolMapping:
        """Create symbol-news mapping."""
        mapping = NewsSymbolMapping(
            article_id=article_id,
            symbol=symbol,
            relevance_score=relevance_score,
            extraction_method=extraction_method
        )
        self.db.add(mapping)
        self.db.commit()
        self.db.refresh(mapping)
        return mapping

    def get_news_by_symbol(self,
                          symbol: str,
                          limit: int = 20,
                          days_back: int = 30) -> List[NewsArticle]:
        """Get news articles for a symbol from last N days."""
        time_threshold = datetime.utcnow() - timedelta(days=days_back)

        articles = self.db.query(NewsArticle).join(
            NewsSymbolMapping
        ).filter(
            and_(
                NewsSymbolMapping.symbol == symbol,
                NewsArticle.published_at >= time_threshold
            )
        ).order_by(desc(NewsArticle.published_at)).limit(limit).all()

        return articles

    def get_trending_symbols(self, limit: int = 10, days_back: int = 7) -> List[Tuple[str, int]]:
        """Get trending symbols by news mention count."""
        time_threshold = datetime.utcnow() - timedelta(days=days_back)

        results = self.db.query(
            NewsSymbolMapping.symbol,
            func.count(NewsSymbolMapping.id).label('count')
        ).join(NewsArticle).filter(
            NewsArticle.published_at >= time_threshold
        ).group_by(
            NewsSymbolMapping.symbol
        ).order_by(
            desc('count')
        ).limit(limit).all()

        return results

    def log_update(self,
                  provider: str,
                  fetched: int,
                  new: int,
                  updated: int = 0,
                  duplicates: int = 0,
                  errors: Optional[str] = None,
                  duration: Optional[float] = None) -> NewsUpdate:
        """Log a news update operation."""
        update = NewsUpdate(
            provider=provider,
            articles_fetched=fetched,
            articles_new=new,
            articles_updated=updated,
            articles_duplicates=duplicates,
            errors=errors,
            duration_seconds=duration,
            timestamp=datetime.utcnow()
        )
        self.db.add(update)
        self.db.commit()
        self.db.refresh(update)
        return update

    def get_update_history(self, provider: str, limit: int = 20) -> List[NewsUpdate]:
        """Get update history for a provider."""
        return self.db.query(NewsUpdate).filter(
            NewsUpdate.provider == provider
        ).order_by(desc(NewsUpdate.timestamp)).limit(limit).all()

    def get_sources(self) -> List[Tuple[str, int]]:
        """Get all sources with article counts."""
        results = self.db.query(
            NewsArticle.source,
            func.count(NewsArticle.id).label('count')
        ).group_by(
            NewsArticle.source
        ).order_by(
            desc('count')
        ).all()

        return results

    def get_categories(self) -> List[Tuple[str, int]]:
        """Get all categories with article counts."""
        results = self.db.query(
            NewsArticle.category,
            func.count(NewsArticle.id).label('count')
        ).filter(
            NewsArticle.category.isnot(None)
        ).group_by(
            NewsArticle.category
        ).order_by(
            desc('count')
        ).all()

        return results

    def get_stats(self) -> dict:
        """Get overall news statistics."""
        total_articles = self.db.query(func.count(NewsArticle.id)).scalar() or 0
        total_sources = self.db.query(func.count(func.distinct(NewsArticle.source))).scalar() or 0
        total_symbols = self.db.query(func.count(func.distinct(NewsSymbolMapping.symbol))).scalar() or 0

        return {
            'total_articles': total_articles,
            'total_sources': total_sources,
            'total_symbols': total_symbols,
            'last_update': datetime.utcnow()
        }

    # ==================== Sector/Industry Mapping Methods ====================

    def get_symbol_sector_mapping(self, symbol: str) -> Optional[SymbolSectorMapping]:
        """Get sector/industry mapping for a symbol."""
        return self.db.query(SymbolSectorMapping).filter(
            SymbolSectorMapping.symbol == symbol
        ).first()

    def get_sector_by_id(self, sector_id: int) -> Optional[Sector]:
        """Get sector by ID."""
        return self.db.query(Sector).filter(Sector.id == sector_id).first()

    def get_sector_by_name(self, name: str) -> Optional[Sector]:
        """Get sector by name."""
        return self.db.query(Sector).filter(Sector.name == name).first()

    def get_industry_by_id(self, industry_id: int) -> Optional[Industry]:
        """Get industry by ID."""
        return self.db.query(Industry).filter(Industry.id == industry_id).first()

    def create_sector_mapping(
        self,
        article_id: int,
        sector_id: int,
        relevance_score: float,
        extraction_method: str = "symbol_lookup"
    ) -> Optional[NewsSectorMapping]:
        """Create news-sector mapping."""
        # Check if mapping already exists
        existing = self.db.query(NewsSectorMapping).filter(
            and_(
                NewsSectorMapping.article_id == article_id,
                NewsSectorMapping.sector_id == sector_id
            )
        ).first()

        if existing:
            return existing

        mapping = NewsSectorMapping(
            article_id=article_id,
            sector_id=sector_id,
            relevance_score=relevance_score,
            extraction_method=extraction_method
        )
        self.db.add(mapping)
        self.db.commit()
        self.db.refresh(mapping)
        return mapping

    def get_articles_by_sector(
        self,
        sector_id: int,
        from_date: Optional[datetime] = None,
        to_date: Optional[datetime] = None,
        limit: int = 50,
        offset: int = 0
    ) -> Tuple[List[NewsArticle], int]:
        """Get news articles for a specific sector."""
        query = self.db.query(NewsArticle).join(
            NewsSectorMapping
        ).filter(
            NewsSectorMapping.sector_id == sector_id
        )

        if from_date:
            query = query.filter(NewsArticle.published_at >= from_date)

        if to_date:
            query = query.filter(NewsArticle.published_at <= to_date)

        total = query.count()

        articles = query.order_by(
            desc(NewsArticle.published_at)
        ).limit(limit).offset(offset).all()

        return articles, total

    def get_articles_by_industry(
        self,
        industry_id: int,
        from_date: Optional[datetime] = None,
        to_date: Optional[datetime] = None,
        limit: int = 50,
        offset: int = 0
    ) -> Tuple[List[NewsArticle], int]:
        """Get news articles for a specific industry (via symbol mappings)."""
        # Get symbols in this industry
        symbol_mappings = self.db.query(SymbolSectorMapping).filter(
            SymbolSectorMapping.industry_id == industry_id
        ).all()

        symbols = [m.symbol for m in symbol_mappings]

        if not symbols:
            return [], 0

        query = self.db.query(NewsArticle).join(
            NewsSymbolMapping
        ).filter(
            NewsSymbolMapping.symbol.in_(symbols)
        )

        if from_date:
            query = query.filter(NewsArticle.published_at >= from_date)

        if to_date:
            query = query.filter(NewsArticle.published_at <= to_date)

        # Deduplicate articles
        query = query.distinct()

        total = query.count()

        articles = query.order_by(
            desc(NewsArticle.published_at)
        ).limit(limit).offset(offset).all()

        return articles, total

    def get_trending_by_sector(
        self,
        sector_id: int,
        limit: int = 10,
        days_back: int = 7
    ) -> List[Tuple[str, int]]:
        """Get trending symbols within a sector by news mention count."""
        time_threshold = datetime.utcnow() - timedelta(days=days_back)

        # Get symbols in this sector
        symbol_mappings = self.db.query(SymbolSectorMapping).filter(
            SymbolSectorMapping.sector_id == sector_id
        ).all()

        symbols = [m.symbol for m in symbol_mappings]

        if not symbols:
            return []

        results = self.db.query(
            NewsSymbolMapping.symbol,
            func.count(NewsSymbolMapping.id).label('count')
        ).join(NewsArticle).filter(
            and_(
                NewsSymbolMapping.symbol.in_(symbols),
                NewsArticle.published_at >= time_threshold
            )
        ).group_by(
            NewsSymbolMapping.symbol
        ).order_by(
            desc('count')
        ).limit(limit).all()

        return results

    def get_news_count_by_sector(
        self,
        days_back: int = 7
    ) -> List[Tuple[int, str, int]]:
        """Get news article counts grouped by sector."""
        time_threshold = datetime.utcnow() - timedelta(days=days_back)

        results = self.db.query(
            Sector.id,
            Sector.name,
            func.count(NewsSectorMapping.id).label('count')
        ).join(
            NewsSectorMapping, Sector.id == NewsSectorMapping.sector_id
        ).join(
            NewsArticle, NewsSectorMapping.article_id == NewsArticle.id
        ).filter(
            NewsArticle.published_at >= time_threshold
        ).group_by(
            Sector.id, Sector.name
        ).order_by(
            desc('count')
        ).all()

        return results

    def get_all_sectors(self) -> List[Sector]:
        """Get all sectors."""
        return self.db.query(Sector).all()

    def get_industries_by_sector(self, sector_id: int) -> List[Industry]:
        """Get all industries for a sector."""
        return self.db.query(Industry).filter(
            Industry.sector_id == sector_id
        ).all()

