"""
Table Manager for Dynamic Historic Tables

Handles creation and management of per-symbol historic tables.
"""
from typing import List, Optional, Dict, Any
import re
from .connection import get_db_connection


class TableManager:
    """Manages dynamic historic tables for each symbol."""
    
    @staticmethod
    def sanitize_table_name(symbol: str) -> str:
        """
        Convert symbol to valid table name.
        AAPL -> hist_aapl
        BRK.B -> hist_brk_b
        BRK-A -> hist_brk_a
        """
        clean_symbol = symbol.lower()
        clean_symbol = re.sub(r'[^a-z0-9]', '_', clean_symbol)
        return f"hist_{clean_symbol}"
    
    @staticmethod
    def create_historic_table(symbol: str) -> bool:
        """Create a historic table for a symbol if it doesn't exist."""
        table_name = TableManager.sanitize_table_name(symbol)
        
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute(f"""
                CREATE TABLE IF NOT EXISTS {table_name} (
                    date DATE PRIMARY KEY,
                    open DECIMAL(12,4),
                    high DECIMAL(12,4),
                    low DECIMAL(12,4),
                    close DECIMAL(12,4),
                    volume BIGINT
                )
            """)
            
            conn.commit()
            cursor.close()
            conn.close()
            return True
        except Exception as e:
            print(f"Error creating table {table_name}: {e}")
            return False
    
    @staticmethod
    def table_exists(table_name: str) -> bool:
        """Check if a table exists in the database."""
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_schema = 'public' 
                    AND table_name = %s
                )
            """, (table_name,))
            
            exists = cursor.fetchone()[0]
            cursor.close()
            conn.close()
            return exists
        except Exception as e:
            print(f"Error checking table existence: {e}")
            return False
    
    @staticmethod
    def get_all_historic_tables() -> List[str]:
        """Get list of all historic tables (hist_*)."""
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT table_name FROM information_schema.tables 
                WHERE table_schema = 'public' 
                AND table_name LIKE 'hist_%'
                ORDER BY table_name
            """)
            
            tables = [row[0] for row in cursor.fetchall()]
            cursor.close()
            conn.close()
            return tables
        except Exception as e:
            print(f"Error listing historic tables: {e}")
            return []
    
    @staticmethod
    def drop_historic_table(symbol: str) -> bool:
        """Drop a historic table for a symbol."""
        table_name = TableManager.sanitize_table_name(symbol)
        
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute(f"DROP TABLE IF EXISTS {table_name}")
            
            conn.commit()
            cursor.close()
            conn.close()
            return True
        except Exception as e:
            print(f"Error dropping table {table_name}: {e}")
            return False
    
    @staticmethod
    def get_table_row_count(table_name: str) -> int:
        """Get row count for a table."""
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
            count = cursor.fetchone()[0]
            
            cursor.close()
            conn.close()
            return count
        except Exception as e:
            print(f"Error getting row count for {table_name}: {e}")
            return 0


class LivePricesManager:
    """Manages the live_prices table."""
    
    @staticmethod
    def insert_live_data(symbol: str, data: List[Dict[str, Any]]) -> int:
        """
        Insert live price data for a symbol.
        
        Args:
            symbol: Stock symbol
            data: List of dicts with date, open, high, low, close, volume
            
        Returns:
            Number of rows inserted
        """
        if not data:
            return 0
            
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            inserted = 0
            for row in data:
                try:
                    cursor.execute("""
                        INSERT INTO live_prices (symbol, date, open, high, low, close, volume)
                        VALUES (%s, %s, %s, %s, %s, %s, %s)
                        ON CONFLICT (symbol, date) DO UPDATE SET
                            open = EXCLUDED.open,
                            high = EXCLUDED.high,
                            low = EXCLUDED.low,
                            close = EXCLUDED.close,
                            volume = EXCLUDED.volume
                    """, (
                        symbol,
                        row['date'],
                        row.get('open'),
                        row.get('high'),
                        row.get('low'),
                        row.get('close'),
                        row.get('volume')
                    ))
                    inserted += 1
                except Exception as e:
                    print(f"Error inserting row for {symbol}: {e}")
            
            conn.commit()
            cursor.close()
            conn.close()
            return inserted
        except Exception as e:
            print(f"Error inserting live data for {symbol}: {e}")
            return 0
    
    @staticmethod
    def get_live_data(symbol: str, limit: int = 100) -> List[Dict[str, Any]]:
        """Get latest live data for a symbol."""
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT date, open, high, low, close, volume
                FROM live_prices
                WHERE symbol = %s
                ORDER BY date DESC
                LIMIT %s
            """, (symbol, limit))
            
            columns = ['date', 'open', 'high', 'low', 'close', 'volume']
            rows = cursor.fetchall()
            
            cursor.close()
            conn.close()
            
            return [dict(zip(columns, row)) for row in rows]
        except Exception as e:
            print(f"Error getting live data for {symbol}: {e}")
            return []
    
    @staticmethod
    def get_live_data_count() -> int:
        """Get total row count in live_prices table."""
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute("SELECT COUNT(*) FROM live_prices")
            count = cursor.fetchone()[0]
            
            cursor.close()
            conn.close()
            return count
        except Exception as e:
            print(f"Error getting live data count: {e}")
            return 0
    
    @staticmethod
    def get_distinct_symbols() -> List[str]:
        """Get list of symbols with live data."""
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute("SELECT DISTINCT symbol FROM live_prices ORDER BY symbol")
            symbols = [row[0] for row in cursor.fetchall()]
            
            cursor.close()
            conn.close()
            return symbols
        except Exception as e:
            print(f"Error getting distinct symbols: {e}")
            return []
    
    @staticmethod
    def cleanup_old_data(days_to_keep: int = 7) -> int:
        """Delete data older than specified days. Returns rows deleted."""
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                DELETE FROM live_prices 
                WHERE date < NOW() - INTERVAL '%s days'
            """, (days_to_keep,))
            
            deleted = cursor.rowcount
            conn.commit()
            
            cursor.close()
            conn.close()
            return deleted
        except Exception as e:
            print(f"Error cleaning up old data: {e}")
            return 0


class HistoricDataManager:
    """Manages historic data in per-symbol tables."""
    
    @staticmethod
    def insert_historic_data(symbol: str, data: List[Dict[str, Any]]) -> int:
        """
        Insert historic data for a symbol.
        Creates table if it doesn't exist.
        
        Args:
            symbol: Stock symbol
            data: List of dicts with date, open, high, low, close, volume
            
        Returns:
            Number of rows inserted
        """
        if not data:
            return 0
        
        # Ensure table exists
        TableManager.create_historic_table(symbol)
        table_name = TableManager.sanitize_table_name(symbol)
        
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            inserted = 0
            for row in data:
                try:
                    cursor.execute(f"""
                        INSERT INTO {table_name} (date, open, high, low, close, volume)
                        VALUES (%s, %s, %s, %s, %s, %s)
                        ON CONFLICT (date) DO UPDATE SET
                            open = EXCLUDED.open,
                            high = EXCLUDED.high,
                            low = EXCLUDED.low,
                            close = EXCLUDED.close,
                            volume = EXCLUDED.volume
                    """, (
                        row['date'],
                        row.get('open'),
                        row.get('high'),
                        row.get('low'),
                        row.get('close'),
                        row.get('volume')
                    ))
                    inserted += 1
                except Exception as e:
                    print(f"Error inserting historic row for {symbol}: {e}")
            
            conn.commit()
            cursor.close()
            conn.close()
            return inserted
        except Exception as e:
            print(f"Error inserting historic data for {symbol}: {e}")
            return 0
    
    @staticmethod
    def get_historic_data(symbol: str, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """Get historic data for a symbol."""
        table_name = TableManager.sanitize_table_name(symbol)
        
        if not TableManager.table_exists(table_name):
            return []
        
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            query = f"""
                SELECT date, open, high, low, close, volume
                FROM {table_name}
                ORDER BY date DESC
            """
            if limit:
                query += f" LIMIT {limit}"
            
            cursor.execute(query)
            
            columns = ['date', 'open', 'high', 'low', 'close', 'volume']
            rows = cursor.fetchall()
            
            cursor.close()
            conn.close()
            
            return [dict(zip(columns, row)) for row in rows]
        except Exception as e:
            print(f"Error getting historic data for {symbol}: {e}")
            return []
    
    @staticmethod
    def get_date_range(symbol: str) -> Optional[Dict[str, Any]]:
        """Get the date range of data for a symbol."""
        table_name = TableManager.sanitize_table_name(symbol)
        
        if not TableManager.table_exists(table_name):
            return None
        
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute(f"""
                SELECT MIN(date) as start_date, MAX(date) as end_date, COUNT(*) as row_count
                FROM {table_name}
            """)
            
            row = cursor.fetchone()
            cursor.close()
            conn.close()
            
            if row:
                return {
                    'start_date': row[0],
                    'end_date': row[1],
                    'row_count': row[2]
                }
            return None
        except Exception as e:
            print(f"Error getting date range for {symbol}: {e}")
            return None


class SymbolMetadataManager:
    """Manages the symbols_metadata table."""
    
    @staticmethod
    def upsert_symbol(
        symbol: str,
        name: Optional[str] = None,
        sector: Optional[str] = None,
        industry: Optional[str] = None,
        market_cap_category: Optional[str] = None,
        market_cap_value: Optional[int] = None
    ) -> bool:
        """Insert or update a symbol's metadata."""
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO symbols_metadata (symbol, name, sector, industry, market_cap_category, market_cap_value, updated_at)
                VALUES (%s, %s, %s, %s, %s, %s, NOW())
                ON CONFLICT (symbol) DO UPDATE SET
                    name = COALESCE(EXCLUDED.name, symbols_metadata.name),
                    sector = COALESCE(EXCLUDED.sector, symbols_metadata.sector),
                    industry = COALESCE(EXCLUDED.industry, symbols_metadata.industry),
                    market_cap_category = COALESCE(EXCLUDED.market_cap_category, symbols_metadata.market_cap_category),
                    market_cap_value = COALESCE(EXCLUDED.market_cap_value, symbols_metadata.market_cap_value),
                    updated_at = NOW()
            """, (symbol, name, sector, industry, market_cap_category, market_cap_value))
            
            conn.commit()
            cursor.close()
            conn.close()
            return True
        except Exception as e:
            print(f"Error upserting symbol {symbol}: {e}")
            return False
    
    @staticmethod
    def get_symbol(symbol: str) -> Optional[Dict[str, Any]]:
        """Get metadata for a symbol."""
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT symbol, name, sector, industry, market_cap_category, market_cap_value, 
                       exchange, is_active, created_at, updated_at
                FROM symbols_metadata
                WHERE symbol = %s
            """, (symbol,))
            
            row = cursor.fetchone()
            cursor.close()
            conn.close()
            
            if row:
                return {
                    'symbol': row[0],
                    'name': row[1],
                    'sector': row[2],
                    'industry': row[3],
                    'market_cap_category': row[4],
                    'market_cap_value': row[5],
                    'exchange': row[6],
                    'is_active': row[7],
                    'created_at': row[8],
                    'updated_at': row[9]
                }
            return None
        except Exception as e:
            print(f"Error getting symbol {symbol}: {e}")
            return None
    
    @staticmethod
    def get_symbols_by_filter(
        sector: Optional[str] = None,
        industry: Optional[str] = None,
        market_cap_category: Optional[str] = None,
        is_active: bool = True
    ) -> List[str]:
        """Get symbols matching filter criteria."""
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            conditions = ["is_active = %s"]
            params = [is_active]
            
            if sector:
                conditions.append("sector = %s")
                params.append(sector)
            if industry:
                conditions.append("industry = %s")
                params.append(industry)
            if market_cap_category:
                conditions.append("market_cap_category = %s")
                params.append(market_cap_category)
            
            query = f"""
                SELECT symbol FROM symbols_metadata
                WHERE {' AND '.join(conditions)}
                ORDER BY symbol
            """
            
            cursor.execute(query, params)
            symbols = [row[0] for row in cursor.fetchall()]
            
            cursor.close()
            conn.close()
            return symbols
        except Exception as e:
            print(f"Error filtering symbols: {e}")
            return []
    
    @staticmethod
    def get_all_sectors() -> List[str]:
        """Get list of all unique sectors."""
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT DISTINCT sector FROM symbols_metadata 
                WHERE sector IS NOT NULL 
                ORDER BY sector
            """)
            
            sectors = [row[0] for row in cursor.fetchall()]
            cursor.close()
            conn.close()
            return sectors
        except Exception as e:
            print(f"Error getting sectors: {e}")
            return []
    
    @staticmethod
    def get_all_industries() -> List[str]:
        """Get list of all unique industries."""
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT DISTINCT industry FROM symbols_metadata 
                WHERE industry IS NOT NULL 
                ORDER BY industry
            """)
            
            industries = [row[0] for row in cursor.fetchall()]
            cursor.close()
            conn.close()
            return industries
        except Exception as e:
            print(f"Error getting industries: {e}")
            return []
    
    @staticmethod
    def get_symbol_count() -> int:
        """Get total symbol count."""
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute("SELECT COUNT(*) FROM symbols_metadata")
            count = cursor.fetchone()[0]
            
            cursor.close()
            conn.close()
            return count
        except Exception as e:
            print(f"Error getting symbol count: {e}")
            return 0
    
    @staticmethod
    def bulk_import_from_csv(csv_path: str) -> int:
        """Import symbols from CSV file."""
        import csv
        
        try:
            imported = 0
            with open(csv_path, 'r') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    symbol = row.get('Symbol') or row.get('symbol')
                    if symbol:
                        SymbolMetadataManager.upsert_symbol(
                            symbol=symbol,
                            name=row.get('Name') or row.get('name'),
                            sector=row.get('Sector') or row.get('sector'),
                            industry=row.get('Industry') or row.get('industry'),
                            market_cap_category=row.get('Market Cap') or row.get('market_cap_category')
                        )
                        imported += 1
            return imported
        except Exception as e:
            print(f"Error importing from CSV: {e}")
            return 0
