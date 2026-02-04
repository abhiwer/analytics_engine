"""
Repository layer for By-Category/Sector Data.
Handles all database operations for sectors, industries, and symbol mappings.
"""

from typing import List, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import and_, desc
from app.database.models import (
    Sector,
    Industry,
    SymbolSectorMapping,
    NewsArticle,
    NewsSectorMapping
)


class ByCategoryRepository:
    """Repository for sector and category operations."""

    def __init__(self, db: Session):
        """Initialize with database session."""
        self.db = db

    # ==================== SECTOR OPERATIONS ====================

    def create_sector(self, name: str, description: str = None, color_code: str = None) -> Sector:
        """Create a new sector."""
        sector = Sector(
            name=name,
            description=description,
            color_code=color_code
        )
        self.db.add(sector)
        self.db.commit()
        self.db.refresh(sector)
        return sector

    def get_sector_by_id(self, sector_id: int) -> Optional[Sector]:
        """Get sector by ID."""
        return self.db.query(Sector).filter(Sector.id == sector_id).first()

    def get_sector_by_name(self, name: str) -> Optional[Sector]:
        """Get sector by name."""
        return self.db.query(Sector).filter(Sector.name == name).first()

    def get_all_sectors(self) -> List[Sector]:
        """Get all sectors."""
        return self.db.query(Sector).all()

    def update_sector(self, sector_id: int, **kwargs) -> Optional[Sector]:
        """Update sector properties."""
        sector = self.get_sector_by_id(sector_id)
        if sector:
            for key, value in kwargs.items():
                if hasattr(sector, key):
                    setattr(sector, key, value)
            self.db.commit()
            self.db.refresh(sector)
        return sector

    def delete_sector(self, sector_id: int) -> bool:
        """Delete a sector."""
        sector = self.get_sector_by_id(sector_id)
        if sector:
            self.db.delete(sector)
            self.db.commit()
            return True
        return False

    # ==================== INDUSTRY OPERATIONS ====================

    def create_industry(self, sector_id: int, name: str, description: str = None) -> Industry:
        """Create a new industry."""
        industry = Industry(
            sector_id=sector_id,
            name=name,
            description=description
        )
        self.db.add(industry)
        self.db.commit()
        self.db.refresh(industry)
        return industry

    def get_industry_by_id(self, industry_id: int) -> Optional[Industry]:
        """Get industry by ID."""
        return self.db.query(Industry).filter(Industry.id == industry_id).first()

    def get_industry_by_name(self, sector_id: int, name: str) -> Optional[Industry]:
        """Get industry by name within a sector."""
        return self.db.query(Industry).filter(
            Industry.sector_id == sector_id,
            Industry.name == name
        ).first()

    def get_industries_for_sector(self, sector_id: int) -> List[Industry]:
        """Get all industries in a sector."""
        return self.db.query(Industry).filter(Industry.sector_id == sector_id).all()

    def delete_industry(self, industry_id: int) -> bool:
        """Delete an industry."""
        industry = self.get_industry_by_id(industry_id)
        if industry:
            self.db.delete(industry)
            self.db.commit()
            return True
        return False

    # ==================== SYMBOL-SECTOR MAPPING ====================

    def map_symbol_to_sector(self,
                            symbol: str,
                            sector_id: int,
                            industry_id: Optional[int] = None,
                            source: str = "manual",
                            confidence: float = 1.0) -> SymbolSectorMapping:
        """Map a symbol to a sector/industry."""
        # Check if mapping already exists
        existing = self.db.query(SymbolSectorMapping).filter(
            and_(
                SymbolSectorMapping.symbol == symbol,
                SymbolSectorMapping.sector_id == sector_id
            )
        ).first()

        if existing:
            # Update existing mapping
            existing.industry_id = industry_id
            existing.source = source
            existing.confidence = confidence
            self.db.commit()
            self.db.refresh(existing)
            return existing

        # Create new mapping
        mapping = SymbolSectorMapping(
            symbol=symbol,
            sector_id=sector_id,
            industry_id=industry_id,
            source=source,
            confidence=confidence
        )
        self.db.add(mapping)
        self.db.commit()
        self.db.refresh(mapping)
        return mapping

    def get_sector_for_symbol(self, symbol: str) -> Optional[Sector]:
        """Get the sector for a symbol."""
        mapping = self.db.query(SymbolSectorMapping).filter(
            SymbolSectorMapping.symbol == symbol
        ).first()

        if mapping:
            return self.get_sector_by_id(mapping.sector_id)
        return None

    def get_industry_for_symbol(self, symbol: str) -> Optional[Industry]:
        """Get the industry for a symbol."""
        mapping = self.db.query(SymbolSectorMapping).filter(
            SymbolSectorMapping.symbol == symbol
        ).first()

        if mapping and mapping.industry_id:
            return self.get_industry_by_id(mapping.industry_id)
        return None

    def get_symbols_in_sector(self, sector_id: int) -> List[str]:
        """Get all symbols in a sector."""
        results = self.db.query(SymbolSectorMapping.symbol).filter(
            SymbolSectorMapping.sector_id == sector_id
        ).distinct().all()
        return [r[0] for r in results]

    def remove_symbol_sector_mapping(self, symbol: str, sector_id: int) -> bool:
        """Remove a symbol-sector mapping."""
        mapping = self.db.query(SymbolSectorMapping).filter(
            and_(
                SymbolSectorMapping.symbol == symbol,
                SymbolSectorMapping.sector_id == sector_id
            )
        ).first()

        if mapping:
            self.db.delete(mapping)
            self.db.commit()
            return True
        return False

    # ==================== STATISTICS ====================

    def get_sector_stats(self, sector_id: int) -> dict:
        """Get statistics for a sector."""
        # Count symbols
        symbol_count = self.db.query(SymbolSectorMapping.symbol).filter(
            SymbolSectorMapping.sector_id == sector_id
        ).distinct().count()

        # Count industries
        industry_count = self.db.query(Industry).filter(
            Industry.sector_id == sector_id
        ).count()

        # Count news articles mapped to this sector
        news_count = self.db.query(NewsSectorMapping).filter(
            NewsSectorMapping.sector_id == sector_id
        ).count()

        return {
            'symbol_count': symbol_count,
            'industry_count': industry_count,
            'news_count': news_count
        }

    # ==================== NEWS OPERATIONS ====================

    def get_news_for_sector(self, sector_id: int, limit: int = 20) -> List[NewsArticle]:
        """Get latest news articles for a sector."""
        articles = self.db.query(NewsArticle).join(
            NewsSectorMapping,
            NewsArticle.id == NewsSectorMapping.article_id
        ).filter(
            NewsSectorMapping.sector_id == sector_id
        ).order_by(
            desc(NewsArticle.published_at)
        ).limit(limit).all()

        return articles

    # ==================== SEARCH ====================

    def search_symbols(self, query: str, limit: int = 20) -> List[Tuple[str, str]]:
        """Search for symbols and their sectors."""
        # Search for symbols matching the query
        results = self.db.query(
            SymbolSectorMapping.symbol,
            Sector.name
        ).join(
            Sector,
            SymbolSectorMapping.sector_id == Sector.id
        ).filter(
            SymbolSectorMapping.symbol.ilike(f"%{query}%") |
            Sector.name.ilike(f"%{query}%")
        ).limit(limit).all()

        return results

    # ==================== BULK OPERATIONS ====================

    def bulk_map_symbols_to_sector(self,
                                  symbols: List[str],
                                  sector_id: int,
                                  industry_id: Optional[int] = None,
                                  source: str = "bulk_import",
                                  confidence: float = 0.8) -> int:
        """Bulk map multiple symbols to a sector."""
        count = 0
        for symbol in symbols:
            try:
                self.map_symbol_to_sector(
                    symbol=symbol,
                    sector_id=sector_id,
                    industry_id=industry_id,
                    source=source,
                    confidence=confidence
                )
                count += 1
            except Exception:
                # Skip symbols that fail
                continue

        return count
