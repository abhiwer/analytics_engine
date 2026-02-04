from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

class SectorResponse(BaseModel):
    """Response model for sector summary"""
    id: int
    name: str
    count: int

    class Config:
        from_attributes = True

class SymbolSectorInfo(BaseModel):
    """Symbol with sector and industry information"""
    symbol: str
    sector: str
    industry: Optional[str] = None

    class Config:
        from_attributes = True

class SectorDetailResponse(BaseModel):
    """Detailed sector information with symbols"""
    sector_id: int
    sector_name: str
    symbols: List[SymbolSectorInfo]
    total_count: int

    class Config:
        from_attributes = True

class SectorNewsResponse(BaseModel):
    """News articles for a sector"""
    sector_id: int
    articles: List[dict]
    total: int

    class Config:
        from_attributes = True

class SymbolSearch(BaseModel):
    """Search result for a symbol"""
    symbol: str
    sector: str
    industry: Optional[str] = None

    class Config:
        from_attributes = True

class RelatedSymbols(BaseModel):
    """Related symbols in same sector"""
    symbol: str
    sector: str
    related: List[str]

    class Config:
        from_attributes = True
