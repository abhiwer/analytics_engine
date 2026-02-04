"""
SQLAlchemy models for Stock Historic Data application.
Defines all database tables for historic data, live prices, news, and sectors.
"""

from datetime import datetime
from sqlalchemy import (
    Column, String, Float, Integer, DateTime,
    Boolean, Text, ForeignKey, UniqueConstraint,
    Index, Numeric
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship

Base = declarative_base()


class HistoricPrice(Base):
    """Historic OHLCV data for stocks and cryptocurrencies."""
    __tablename__ = "historic_prices"

    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String(20), nullable=False, index=True)
    date = Column(DateTime, nullable=False, index=True)
    open = Column(Numeric(15, 2), nullable=False)
    high = Column(Numeric(15, 2), nullable=False)
    low = Column(Numeric(15, 2), nullable=False)
    close = Column(Numeric(15, 2), nullable=False)
    volume = Column(Integer, nullable=True)
    adj_close = Column(Numeric(15, 2), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Indexes for common queries
    __table_args__ = (
        UniqueConstraint('symbol', 'date', name='uq_symbol_date'),
        Index('idx_symbol_date', 'symbol', 'date'),
        Index('idx_symbol', 'symbol'),
    )


class HistoricMetadata(Base):
    """Metadata about historic data updates."""
    __tablename__ = "historic_metadata"

    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String(20), unique=True, nullable=False, index=True)
    last_updated = Column(DateTime, default=datetime.utcnow)
    data_points_count = Column(Integer, default=0)
    first_date = Column(DateTime, nullable=True)
    last_date = Column(DateTime, nullable=True)
    source = Column(String(50), default="yahoo_finance")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class LivePrice(Base):
    """Real-time price data for stocks and cryptocurrencies."""
    __tablename__ = "live_prices"

    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String(20), unique=True, nullable=False, index=True)
    price = Column(Numeric(15, 2), nullable=False)
    bid = Column(Numeric(15, 2), nullable=True)
    ask = Column(Numeric(15, 2), nullable=True)
    volume = Column(Integer, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    change = Column(Numeric(15, 2), nullable=True)
    change_percent = Column(Numeric(10, 4), nullable=True)
    market_cap = Column(Numeric(20, 2), nullable=True)
    pe_ratio = Column(Numeric(10, 2), nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class LiveSnapshot(Base):
    """Historical snapshots of live price data for trend analysis."""
    __tablename__ = "live_snapshots"

    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String(20), nullable=False, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    price = Column(Numeric(15, 2), nullable=False)
    open = Column(Numeric(15, 2), nullable=True)
    high = Column(Numeric(15, 2), nullable=True)
    low = Column(Numeric(15, 2), nullable=True)
    volume = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        Index('idx_symbol_timestamp', 'symbol', 'timestamp'),
    )


class LiveError(Base):
    """Log of errors in live data fetching."""
    __tablename__ = "live_errors"

    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String(20), nullable=False, index=True)
    error_type = Column(String(50), nullable=False)
    error_message = Column(Text, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class NewsArticle(Base):
    """News articles related to stocks and cryptocurrencies."""
    __tablename__ = "news_articles"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(500), nullable=False)
    description = Column(Text, nullable=True)
    url = Column(String(500), unique=True, nullable=False)
    source = Column(String(100), nullable=False, index=True)
    published_at = Column(DateTime, nullable=False, index=True)
    fetched_at = Column(DateTime, default=datetime.utcnow)
    author = Column(String(200), nullable=True)
    image_url = Column(String(500), nullable=True)
    content_hash = Column(String(64), unique=True, nullable=False, index=True)
    category = Column(String(50), nullable=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    symbol_mappings = relationship("NewsSymbolMapping", back_populates="article", cascade="all, delete-orphan")
    sector_mappings = relationship("NewsSectorMapping", back_populates="article", cascade="all, delete-orphan")

    __table_args__ = (
        Index('idx_source_date', 'source', 'published_at'),
    )


class NewsSymbolMapping(Base):
    """Mapping between news articles and stock symbols."""
    __tablename__ = "news_symbol_mappings"

    id = Column(Integer, primary_key=True, index=True)
    article_id = Column(Integer, ForeignKey('news_articles.id'), nullable=False, index=True)
    symbol = Column(String(20), nullable=False, index=True)
    relevance_score = Column(Numeric(3, 2), nullable=False)  # 0.0 to 1.0
    extraction_method = Column(String(50), nullable=False)  # regex, nlp, etc.
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    article = relationship("NewsArticle", back_populates="symbol_mappings")

    __table_args__ = (
        UniqueConstraint('article_id', 'symbol', name='uq_article_symbol'),
        Index('idx_news_symbol_mapping_symbol', 'symbol'),
    )


class Sector(Base):
    """Stock market sectors."""
    __tablename__ = "sectors"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False)
    description = Column(Text, nullable=True)
    color_code = Column(String(7), nullable=True)  # Hex color code
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    industries = relationship("Industry", back_populates="sector", cascade="all, delete-orphan")
    symbol_mappings = relationship("SymbolSectorMapping", back_populates="sector", cascade="all, delete-orphan")
    news_mappings = relationship("NewsSectorMapping", back_populates="sector", cascade="all, delete-orphan")


class Industry(Base):
    """Stock market industries within sectors."""
    __tablename__ = "industries"

    id = Column(Integer, primary_key=True, index=True)
    sector_id = Column(Integer, ForeignKey('sectors.id'), nullable=False, index=True)
    name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    sector = relationship("Sector", back_populates="industries")
    symbol_mappings = relationship("SymbolSectorMapping", back_populates="industry", cascade="all, delete-orphan")

    __table_args__ = (
        UniqueConstraint('sector_id', 'name', name='uq_sector_industry'),
    )


class SymbolSectorMapping(Base):
    """Mapping between symbols and their sectors/industries."""
    __tablename__ = "symbol_sector_mappings"

    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String(20), nullable=False, index=True)
    sector_id = Column(Integer, ForeignKey('sectors.id'), nullable=False, index=True)
    industry_id = Column(Integer, ForeignKey('industries.id'), nullable=True, index=True)
    source = Column(String(50), nullable=False)  # yahoo_finance, manual, etc.
    confidence = Column(Numeric(3, 2), nullable=False)  # 0.0 to 1.0
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    sector = relationship("Sector", back_populates="symbol_mappings")
    industry = relationship("Industry", back_populates="symbol_mappings")

    __table_args__ = (
        UniqueConstraint('symbol', 'sector_id', name='uq_symbol_sector'),
        Index('idx_symbol_sector_mapping', 'symbol'),
    )


class NewsSectorMapping(Base):
    """Mapping between news articles and sectors/industries."""
    __tablename__ = "news_sector_mappings"

    id = Column(Integer, primary_key=True, index=True)
    article_id = Column(Integer, ForeignKey('news_articles.id'), nullable=False, index=True)
    sector_id = Column(Integer, ForeignKey('sectors.id'), nullable=False, index=True)
    relevance_score = Column(Numeric(3, 2), nullable=False)  # 0.0 to 1.0
    extraction_method = Column(String(50), nullable=False)  # keyword, nlp, etc.
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    article = relationship("NewsArticle", back_populates="sector_mappings")
    sector = relationship("Sector", back_populates="news_mappings")

    __table_args__ = (
        UniqueConstraint('article_id', 'sector_id', name='uq_article_sector'),
        Index('idx_sector', 'sector_id'),
    )


class NewsUpdate(Base):
    """Track news update operations."""
    __tablename__ = "news_updates"

    id = Column(Integer, primary_key=True, index=True)
    provider = Column(String(50), nullable=False)
    articles_fetched = Column(Integer, default=0)
    articles_new = Column(Integer, default=0)
    articles_updated = Column(Integer, default=0)
    articles_duplicates = Column(Integer, default=0)
    errors = Column(Text, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    duration_seconds = Column(Float, nullable=True)

