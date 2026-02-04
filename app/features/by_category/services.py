"""
Service layer for By-Category/Sector Data.
Contains business logic for sector management and categorization.
"""

import logging
from typing import List, Optional, Dict
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.features.by_category.repository import ByCategoryRepository

logger = logging.getLogger(__name__)


class ByCategoryService:
    """Service for sector and category operations."""

    def __init__(self, db: Session):
        """Initialize service with database session."""
        self.db = db
        self.repo = ByCategoryRepository(db)

    def initialize_sectors(self) -> Dict:
        """Initialize standard sectors in database."""
        sectors_data = [
            {
                "name": "Technology",
                "description": "Software, hardware, IT services, semiconductors",
                "color_code": "#007bff"
            },
            {
                "name": "Healthcare",
                "description": "Pharmaceuticals, medical devices, biotech",
                "color_code": "#28a745"
            },
            {
                "name": "Financials",
                "description": "Banks, insurance, investment firms",
                "color_code": "#ffc107"
            },
            {
                "name": "Industrials",
                "description": "Manufacturing, aerospace, construction",
                "color_code": "#17a2b8"
            },
            {
                "name": "Consumer Discretionary",
                "description": "Retail, automobiles, leisure",
                "color_code": "#fd7e14"
            },
            {
                "name": "Consumer Staples",
                "description": "Food, beverages, household products",
                "color_code": "#6f42c1"
            },
            {
                "name": "Energy",
                "description": "Oil, gas, renewable energy",
                "color_code": "#dc3545"
            },
            {
                "name": "Utilities",
                "description": "Electricity, water, gas distribution",
                "color_code": "#6c757d"
            },
            {
                "name": "Real Estate",
                "description": "REITs, property companies",
                "color_code": "#20c997"
            },
            {
                "name": "Materials",
                "description": "Chemicals, metals, mining",
                "color_code": "#e83e8c"
            },
            {
                "name": "Communication Services",
                "description": "Telecom, media, entertainment",
                "color_code": "#0dcaf0"
            }
        ]

        created = 0
        for sector_data in sectors_data:
            existing = self.repo.get_sector_by_name(sector_data['name'])
            if not existing:
                self.repo.create_sector(**sector_data)
                created += 1

        logger.info(f"Initialized {created} new sectors")
        return {"created": created, "total": len(sectors_data)}

    def get_all_sectors(self) -> List[Dict]:
        """Get all sectors with industry counts."""
        sectors = self.repo.get_all_sectors()

        return [
            {
                'id': s.id,
                'name': s.name,
                'description': s.description,
                'color_code': s.color_code,
                'count': len(s.industries)
            }
            for s in sectors
        ]

    def get_sector_details(self, sector_id: int) -> Optional[Dict]:
        """Get detailed information about a sector."""
        try:
            sector = self.repo.get_sector_by_id(sector_id)

            if not sector:
                return None

            stats = self.repo.get_sector_stats(sector_id)

            return {
                'id': sector.id,
                'name': sector.name,
                'description': sector.description,
                'color_code': sector.color_code,
                'industries': [
                    {'id': ind.id, 'name': ind.name}
                    for ind in sector.industries
                ],
                'symbols_count': stats['symbol_count'],
                'industries_count': stats['industry_count'],
                'news_count': stats['news_count']
            }

        except Exception as e:
            logger.error(f"Error getting sector details: {e}")
            return None

    def get_symbols_in_sector(self, sector_id: int) -> List[str]:
        """Get all symbols in a sector."""
        try:
            return self.repo.get_symbols_in_sector(sector_id)
        except Exception as e:
            logger.error(f"Error getting symbols: {e}")
            return []

    def get_symbol_sector(self, symbol: str) -> Optional[Dict]:
        """Get sector information for a symbol."""
        try:
            sector = self.repo.get_sector_for_symbol(symbol)
            industry = self.repo.get_industry_for_symbol(symbol)

            if not sector:
                return None

            return {
                'symbol': symbol,
                'sector': {
                    'id': sector.id,
                    'name': sector.name,
                    'color_code': sector.color_code
                },
                'industry': {
                    'id': industry.id,
                    'name': industry.name
                } if industry else None
            }

        except Exception as e:
            logger.error(f"Error getting symbol sector: {e}")
            return None

    def map_symbol_to_sector(self,
                            symbol: str,
                            sector_id: int,
                            industry_id: Optional[int] = None) -> Dict:
        """Map a symbol to a sector/industry."""
        try:
            self.repo.map_symbol_to_sector(
                symbol=symbol,
                sector_id=sector_id,
                industry_id=industry_id,
                source="manual",
                confidence=1.0
            )

            return {
                'status': 'success',
                'symbol': symbol,
                'sector_id': sector_id,
                'industry_id': industry_id
            }

        except Exception as e:
            logger.error(f"Error mapping symbol: {e}")
            return {'status': 'error', 'error': str(e)}

    def get_sector_news(self, sector_id: int, limit: int = 20) -> List[Dict]:
        """Get latest news for a sector."""
        try:
            articles = self.repo.get_news_for_sector(sector_id, limit=limit)

            return [
                {
                    'id': a.id,
                    'title': a.title,
                    'description': a.description,
                    'source': a.source,
                    'published_at': a.published_at,
                    'url': a.url
                }
                for a in articles
            ]

        except Exception as e:
            logger.error(f"Error getting sector news: {e}")
            return []

    def search_symbols(self, query: str) -> List[Dict]:
        """Search for symbols and their sectors."""
        try:
            results = self.repo.search_symbols(query, limit=20)

            return [
                {
                    'symbol': r[0],
                    'sector': r[1]
                }
                for r in results
            ]

        except Exception as e:
            logger.error(f"Error searching symbols: {e}")
            return []

    def get_related_symbols(self, symbol: str) -> List[str]:
        """Get symbols in the same sector."""
        try:
            sector = self.repo.get_sector_for_symbol(symbol)

            if not sector:
                return []

            related = self.repo.get_symbols_in_sector(sector.id)
            # Remove the query symbol from results
            return [s for s in related if s != symbol][:10]

        except Exception as e:
            logger.error(f"Error getting related symbols: {e}")
            return []

    def import_symbols_metadata(self) -> Dict:
        """
        Import symbol-to-sector mappings from symbols_metadata.

        Returns:
            Summary of imported mappings.
        """
        created_sectors = 0
        created_industries = 0
        mapped_symbols = 0
        skipped = 0

        try:
            rows = self.db.execute(text("""
                SELECT symbol, sector, industry
                FROM symbols_metadata
                WHERE sector IS NOT NULL
            """)).fetchall()

            for symbol, sector_name, industry_name in rows:
                if not symbol or not sector_name:
                    skipped += 1
                    continue

                sector = self.repo.get_sector_by_name(sector_name)
                if not sector:
                    sector = self.repo.create_sector(name=sector_name)
                    created_sectors += 1

                industry_id = None
                if industry_name:
                    industry = self.repo.get_industry_by_name(sector.id, industry_name)
                    if not industry:
                        industry = self.repo.create_industry(sector_id=sector.id, name=industry_name)
                        created_industries += 1
                    industry_id = industry.id

                self.repo.map_symbol_to_sector(
                    symbol=symbol,
                    sector_id=sector.id,
                    industry_id=industry_id,
                    source="symbols_metadata",
                    confidence=0.9
                )
                mapped_symbols += 1

            return {
                "status": "success",
                "mapped_symbols": mapped_symbols,
                "created_sectors": created_sectors,
                "created_industries": created_industries,
                "skipped": skipped,
                "total_rows": len(rows)
            }

        except Exception as e:
            logger.error(f"Error importing symbols metadata: {e}")
            return {
                "status": "error",
                "message": str(e),
                "mapped_symbols": mapped_symbols,
                "created_sectors": created_sectors,
                "created_industries": created_industries,
                "skipped": skipped
            }

    def get_agg_views(self) -> List[Dict]:
        """List available nasdaq_*_agg3y views."""
        rows = self.db.execute(text("""
            SELECT table_name
            FROM information_schema.views
            WHERE table_schema = 'public'
              AND table_name LIKE 'nasdaq_%_agg3y'
            ORDER BY table_name
        """)).fetchall()
        results = []
        for (name,) in rows:
            label = name.removeprefix("nasdaq_").removesuffix("_agg3y")
            results.append({
                "name": name,
                "label": label.replace('_', ' ')
            })
        return results

    def query_agg_view(
        self,
        view_name: str,
        symbol: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> Dict:
        """Query a whitelisted nasdaq_*_agg3y view."""
        views = {v["name"] for v in self.get_agg_views()}
        if view_name not in views:
            return {"status": "error", "message": "View not found"}

        base_sql = f"""
            SELECT symbol, date, open, high, low, close, volume, subcategory
            FROM {view_name}
        """
        where_sql = ""
        params: Dict[str, object] = {"limit": limit, "offset": offset}
        if symbol:
            where_sql = " WHERE symbol = :symbol"
            params["symbol"] = symbol

        rows = self.db.execute(text(
            base_sql + where_sql + " ORDER BY date DESC LIMIT :limit OFFSET :offset"
        ), params).fetchall()

        data = [
            {
                "symbol": r[0],
                "date": r[1],
                "open": float(r[2]) if r[2] is not None else None,
                "high": float(r[3]) if r[3] is not None else None,
                "low": float(r[4]) if r[4] is not None else None,
                "close": float(r[5]) if r[5] is not None else None,
                "volume": r[6],
                "subcategory": r[7]
            }
            for r in rows
        ]

        return {
            "status": "success",
            "view": view_name,
            "total": len(data),
            "data": data
        }

    def get_agg_summary(self, view_name: str, days: int = 30) -> Dict:
        """Aggregate average close per day for a view and subcategories."""
        views = {v["name"] for v in self.get_agg_views()}
        if view_name not in views:
            return {"status": "error", "message": "View not found"}

        params = {"days": days}

        overall_rows = self.db.execute(text(f"""
            SELECT date::date AS date, AVG(close) AS avg_close
            FROM {view_name}
            WHERE date >= (CURRENT_DATE - (:days || ' days')::interval)
            GROUP BY date::date
            ORDER BY date::date
        """), params).fetchall()

        sub_rows = self.db.execute(text(f"""
            SELECT subcategory, date::date AS date, AVG(close) AS avg_close
            FROM {view_name}
            WHERE date >= (CURRENT_DATE - (:days || ' days')::interval)
            GROUP BY subcategory, date::date
            ORDER BY subcategory, date::date
        """), params).fetchall()

        overall = [
            {"date": r[0], "avg_close": float(r[1]) if r[1] is not None else None}
            for r in overall_rows
        ]

        by_subcategory: Dict[str, List[Dict]] = {}
        for subcategory, date_val, avg_close in sub_rows:
            by_subcategory.setdefault(subcategory, []).append({
                "date": date_val,
                "avg_close": float(avg_close) if avg_close is not None else None
            })

        return {
            "status": "success",
            "view": view_name,
            "days": days,
            "overall": overall,
            "by_subcategory": by_subcategory
        }
