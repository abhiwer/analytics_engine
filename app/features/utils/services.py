import os
import csv
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from pathlib import Path


class UtilsService:
    """Service class for utility operations."""
    
    # Base path for symbol data files
    DATA_PATH = Path(__file__).parent.parent.parent / "data" / "symbols"
    
    # File mappings for different categories (folder/filename)
    SYMBOL_FILES = {
        # Crypto symbols
        "crypto": "crypto/1.txt",
        # NASDAQ/Stock symbols - original CSVs
        "us": "nasdaq/us.csv",
        "mega": "nasdaq/mega_greaterthan200B.csv",
        "large": "nasdaq/10_200B.csv",
        "mid": "nasdaq/2_10B.csv",
        "small": "nasdaq/300M_2B.csv",
        "micro": "nasdaq/50m_300M.csv",
        "nano": "nasdaq/lessthan50m.csv",
    }
    
    # Market cap mappings for marketcap folder
    MARKETCAP_FILES = {
        "mega": "nasdaq/marketcap/mega.txt",
        "large": "nasdaq/marketcap/large.txt",
        "mid": "nasdaq/marketcap/mid.txt",
        "small": "nasdaq/marketcap/small.txt",
        "micro": "nasdaq/marketcap/micro.txt",
        "nano": "nasdaq/marketcap/nano.txt",
    }
    
    @staticmethod
    def get_date_range(days: int = 30) -> List[str]:
        """Generate a list of dates for the specified number of days."""
        dates = []
        for i in range(days):
            date = datetime.now() - timedelta(days=i)
            dates.append(date.strftime("%Y-%m-%d"))
        return dates
    
    @classmethod
    def get_currencies(cls, category: str = "crypto") -> List[str]:
        """
        Return a list of available currencies/symbols.
        
        Args:
            category: Symbol category - 'crypto', 'us', 'mega', 'large', 'mid', 'small', 'micro', 'nano'
        
        Returns:
            List of symbol strings
        """
        filename = cls.SYMBOL_FILES.get(category, cls.SYMBOL_FILES["crypto"])
        filepath = cls.DATA_PATH / filename
        
        if not filepath.exists():
            # Fallback to hardcoded crypto list if file doesn't exist
            return cls._get_default_crypto()
        
        symbols = []
        
        if filename.endswith('.txt'):
            # Simple text file - one symbol per line
            with open(filepath, 'r') as f:
                symbols = [line.strip() for line in f if line.strip()]
        
        elif filename.endswith('.csv'):
            with open(filepath, 'r') as f:
                # Check if it's a simple CSV (just symbols) or has headers
                first_line = f.readline().strip()
                f.seek(0)
                
                if ',' in first_line and 'Symbol' in first_line:
                    # CSV with headers - extract Symbol column
                    reader = csv.DictReader(f)
                    symbols = [row['Symbol'].strip() for row in reader if row.get('Symbol')]
                else:
                    # Simple CSV - one symbol per line
                    symbols = [line.strip() for line in f if line.strip()]
        
        return symbols
    
    @classmethod
    def get_all_categories(cls) -> Dict[str, int]:
        """Get all available categories with their symbol counts."""
        categories = {}
        for category in cls.SYMBOL_FILES.keys():
            symbols = cls.get_currencies(category)
            categories[category] = len(symbols)
        return categories
    
    @classmethod
    def get_sectors(cls) -> List[str]:
        """Get list of available sectors."""
        sector_path = cls.DATA_PATH / "nasdaq" / "sector"
        if not sector_path.exists():
            return []
        sectors = []
        for f in sector_path.glob("*.txt"):
            sectors.append(f.stem.replace('_', ' '))
        return sorted(sectors)
    
    @classmethod
    def get_industries(cls) -> List[str]:
        """Get list of available industries."""
        industry_path = cls.DATA_PATH / "nasdaq" / "industry"
        if not industry_path.exists():
            return []
        industries = []
        for f in industry_path.glob("*.txt"):
            industries.append(f.stem.replace('_', ' '))
        return sorted(industries)
    
    @classmethod
    def _sanitize_filename(cls, value: str) -> str:
        return (
            value.lower()
            .replace('&', 'and')
            .replace('-', '_')
            .replace(' ', '_')
            .replace('/', '_')
            .replace('.', '_')
            .replace('(', '')
            .replace(')', '')
            .replace('__', '_')
        )

    @classmethod
    def get_symbols_by_sector(cls, sector: str) -> List[str]:
        """Get symbols for a specific sector."""
        sector_file = cls._sanitize_filename(sector) + '.txt'
        filepath = cls.DATA_PATH / "nasdaq" / "sector" / sector_file
        if not filepath.exists():
            return []
        with open(filepath, 'r') as f:
            return [line.strip() for line in f if line.strip()]
    
    @classmethod
    def get_symbols_by_industry(cls, industry: str) -> List[str]:
        """Get symbols for a specific industry."""
        industry_file = cls._sanitize_filename(industry) + '.txt'
        filepath = cls.DATA_PATH / "nasdaq" / "industry" / industry_file
        if not filepath.exists():
            return []
        with open(filepath, 'r') as f:
            return [line.strip() for line in f if line.strip()]
    
    @classmethod
    def get_symbols_by_marketcap(cls, marketcap: str) -> List[str]:
        """Get symbols for a specific market cap category."""
        filepath = cls.DATA_PATH / "nasdaq" / "marketcap" / f"{marketcap}.txt"
        if not filepath.exists():
            return []
        with open(filepath, 'r') as f:
            return [line.strip() for line in f if line.strip()]
    
    @classmethod
    def get_symbols_filtered(cls, sector: str = None, industry: str = None, marketcap: str = None) -> List[str]:
        """Get symbols filtered by sector, industry, and/or market cap."""
        if sector and industry and marketcap:
            # Use nested structure
            sector_clean = sector.replace(' ', '_')
            industry_clean = industry.replace(' ', '_').replace('(', '').replace(')', '')
            filepath = cls.DATA_PATH / "nasdaq" / "by_category" / sector_clean / industry_clean / f"{marketcap}.txt"
            if filepath.exists():
                with open(filepath, 'r') as f:
                    return [line.strip() for line in f if line.strip()]
            return []
        
        # Get symbols from each filter and intersect
        symbol_sets = []
        
        if sector:
            symbols = cls.get_symbols_by_sector(sector)
            if symbols:
                symbol_sets.append(set(symbols))
        
        if industry:
            symbols = cls.get_symbols_by_industry(industry)
            if symbols:
                symbol_sets.append(set(symbols))
        
        if marketcap:
            symbols = cls.get_symbols_by_marketcap(marketcap)
            if symbols:
                symbol_sets.append(set(symbols))
        
        if not symbol_sets:
            return []
        
        # Intersect all sets
        result = symbol_sets[0]
        for s in symbol_sets[1:]:
            result = result.intersection(s)
        
        return sorted(list(result))
    
    @classmethod
    def get_symbols_with_details(cls, category: str = "mega") -> List[Dict]:
        """
        Get symbols with full details (for CSV files with headers).
        
        Args:
            category: Symbol category
        
        Returns:
            List of dictionaries with symbol details
        """
        filename = cls.SYMBOL_FILES.get(category)
        if not filename or not filename.endswith('.csv'):
            return []
        
        filepath = cls.DATA_PATH / filename
        if not filepath.exists():
            return []
        
        symbols = []
        with open(filepath, 'r') as f:
            first_line = f.readline().strip()
            f.seek(0)
            
            if ',' in first_line and 'Symbol' in first_line:
                reader = csv.DictReader(f)
                for row in reader:
                    symbols.append({
                        'symbol': row.get('Symbol', '').strip(),
                        'name': row.get('Name', '').strip(),
                        'last_sale': row.get('Last Sale', '').strip(),
                        'market_cap': row.get('Market Cap', '').strip(),
                        'country': row.get('Country', '').strip(),
                        'sector': row.get('Sector', '').strip(),
                        'industry': row.get('Industry', '').strip(),
                    })
        
        return symbols
    
    @staticmethod
    def _get_default_crypto() -> List[str]:
        """Return default crypto list as fallback."""
        return [
            "BTC-GBP", "ETH-GBP", "USDT-GBP", "BNB-GBP", "USDC-GBP", "XRP-GBP", 
            "ADA-GBP", "SOL-GBP", "DOGE-GBP", "MATIC-GBP", "HEX-GBP", "DOT-GBP", 
            "DAI-GBP", "SHIB-GBP", "TRX-GBP", "UNI7083-GBP", "AVAX-GBP", "LTC-GBP", 
            "ATOM-GBP", "ETC-GBP", "LINK-GBP", "FTT-GBP", "XLM-GBP", "CRO-GBP", 
            "XMR-GBP", "ALGO-GBP", "BCH-GBP", "QNT-GBP", "FLOW-GBP", "VET-GBP", 
            "FIL-GBP", "LUNC-GBP", "ICP-GBP", "HBAR-GBP", "EGLD-GBP", "XTZ-GBP", 
            "MANA-GBP", "SAND-GBP", "CHZ-GBP", "AAVE-GBP", "EOS-GBP", "THETA-GBP", 
            "BSV-GBP", "MKR-GBP", "AXS-GBP", "ZEC-GBP", "TUSD-GBP", "BTTOLD-GBP", 
            "SNX-GBP", "MIOTA-GBP", "CAKE-GBP", "NEO-GBP", "GRT6719-GBP", "FTM-GBP", 
            "HNT-GBP", "OMI-GBP", "RUNE-GBP", "CRV-GBP", "TWT-GBP", "DASH-GBP", 
            "KAVA-GBP", "ENJ-GBP", "BAT-GBP", "STX4847-GBP", "ZIL-GBP", "DCR-GBP", 
            "XDC-GBP", "1INCH-GBP", "COMP5692-GBP", "RVN-GBP", "LRC-GBP", "WAVES-GBP", 
            "XEM-GBP", "HOT2682-GBP", "AR-GBP", "CELO-GBP", "DFI-GBP", "GNO-GBP", 
            "CCXX-GBP", "ROSE-GBP", "BTG-GBP", "BAL-GBP", "KSM-GBP", "YFI-GBP", 
            "QTUM-GBP", "TFUEL-GBP", "ANKR-GBP", "GLM-GBP", "IOTX-GBP", "RSR-GBP", 
            "KDA-GBP", "OMG-GBP", "ONE3945-GBP", "ZRX-GBP", "HIVE-GBP", "SUSHI-GBP", 
            "IOST-GBP", "ICX-GBP", "AMP-GBP", "SRM-GBP", "ABBC-GBP", "FLUX-GBP"
        ]
