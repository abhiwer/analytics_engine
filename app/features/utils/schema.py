from pydantic import BaseModel
from typing import List, Dict, Optional


class DateRangeResponse(BaseModel):
    date_range: List[str]


class CurrenciesResponse(BaseModel):
    currencies: List[str]


class CategoriesResponse(BaseModel):
    categories: Dict[str, int]


class SectorsResponse(BaseModel):
    sectors: List[str]


class IndustriesResponse(BaseModel):
    industries: List[str]


class SymbolDetail(BaseModel):
    symbol: str
    name: str
    last_sale: Optional[str] = None
    market_cap: Optional[str] = None
    country: Optional[str] = None
    sector: Optional[str] = None
    industry: Optional[str] = None


class SymbolDetailsResponse(BaseModel):
    symbols: List[SymbolDetail]
