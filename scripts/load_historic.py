#!/usr/bin/env python3
"""
Bulk Historic Data Loader

Loads historic stock data from Yahoo Finance into per-symbol tables.
Handles rate limiting, retries, and batch processing efficiently.

Usage:
    python load_historic.py                     # Load all symbols from CSV
    python load_historic.py --symbols AAPL MSFT # Load specific symbols
    python load_historic.py --category mega     # Load by market cap category
    python load_historic.py --test              # Test with 5 symbols
    python load_historic.py --period 5y         # Custom period (default: max)
"""

import argparse
import csv
import sys
import time
import os
from datetime import datetime
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Dict, Optional, Tuple
import pandas as pd

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Import after path setup
import yfinance as yf
from app.database import (
    TableManager, 
    HistoricDataManager, 
    SymbolMetadataManager,
    get_db_connection
)
from app.config import settings


class BulkHistoricLoader:
    """Bulk loader for historic stock data."""
    
    def __init__(
        self,
        period: str = "max",
        batch_size: int = 50,
        max_workers: int = 5,
        delay_between_batches: float = 1.0,
        retry_count: int = 3,
        retry_delay: float = 2.0
    ):
        """
        Initialize the bulk loader.
        
        Args:
            period: Time period to fetch (1mo, 3mo, 6mo, 1y, 2y, 5y, 10y, max)
            batch_size: Number of symbols per batch for yfinance
            max_workers: Number of parallel workers for DB insertion
            delay_between_batches: Delay between API batches (seconds)
            retry_count: Number of retries on failure
            retry_delay: Delay between retries (seconds)
        """
        self.period = period
        self.batch_size = batch_size
        self.max_workers = max_workers
        self.delay_between_batches = delay_between_batches
        self.retry_count = retry_count
        self.retry_delay = retry_delay
        
        # Statistics
        self.stats = {
            'total_symbols': 0,
            'success': 0,
            'failed': 0,
            'skipped': 0,
            'total_rows': 0,
            'start_time': None,
            'errors': []
        }
    
    def get_symbols_from_csv(self, csv_path: str = None) -> List[str]:
        """Load symbols from CSV file."""
        if csv_path is None:
            csv_path = settings.CURRENCY_LIST_PATH
        
        symbols = []
        try:
            with open(csv_path, 'r') as f:
                reader = csv.reader(f)
                for row in reader:
                    if row and row[0].strip():
                        symbols.append(row[0].strip())
        except Exception as e:
            print(f"Error reading CSV: {e}")
        
        return symbols
    
    def get_symbols_from_folder(self, folder_path: str) -> List[str]:
        """Load symbols from all CSV files in a folder."""
        symbols = set()
        folder = Path(folder_path)
        
        for csv_file in folder.glob("**/*.csv"):
            try:
                df = pd.read_csv(csv_file)
                if 'Symbol' in df.columns:
                    symbols.update(df['Symbol'].dropna().tolist())
                elif 'symbol' in df.columns:
                    symbols.update(df['symbol'].dropna().tolist())
                else:
                    # First column might be symbol
                    symbols.update(df.iloc[:, 0].dropna().tolist())
            except Exception as e:
                print(f"Error reading {csv_file}: {e}")
        
        return list(symbols)
    
    def fetch_batch_data(self, symbols: List[str]) -> Dict[str, pd.DataFrame]:
        """
        Fetch data for a batch of symbols using yfinance.
        
        Args:
            symbols: List of stock symbols
            
        Returns:
            Dict mapping symbol to DataFrame of OHLCV data
        """
        result = {}
        
        for attempt in range(self.retry_count):
            try:
                # Use yfinance batch download
                data = yf.download(
                    symbols,
                    period=self.period,
                    progress=False,
                    group_by='ticker',
                    threads=True
                )
                
                if data.empty:
                    return result
                
                # Handle single vs multiple symbols
                if len(symbols) == 1:
                    symbol = symbols[0]
                    if not data.empty:
                        result[symbol] = data.reset_index()
                else:
                    # Multi-level columns: (ticker, ohlcv)
                    for symbol in symbols:
                        try:
                            if symbol in data.columns.get_level_values(0):
                                symbol_data = data[symbol].dropna(how='all')
                                if not symbol_data.empty:
                                    result[symbol] = symbol_data.reset_index()
                        except Exception as e:
                            print(f"      Warning: Could not extract {symbol}: {e}")
                
                return result
                
            except Exception as e:
                if attempt < self.retry_count - 1:
                    print(f"      Retry {attempt + 1}/{self.retry_count} after error: {e}")
                    time.sleep(self.retry_delay)
                else:
                    print(f"      Failed after {self.retry_count} attempts: {e}")
                    self.stats['errors'].append(f"Batch {symbols[:3]}...: {e}")
        
        return result
    
    def insert_symbol_data(self, symbol: str, df: pd.DataFrame) -> Tuple[bool, int]:
        """
        Insert data for a single symbol into its historic table.
        
        Args:
            symbol: Stock symbol
            df: DataFrame with OHLCV data
            
        Returns:
            Tuple of (success, rows_inserted)
        """
        try:
            # Prepare data for insertion
            data_list = []
            
            for _, row in df.iterrows():
                # Handle different column names from yfinance
                date_col = 'Date' if 'Date' in df.columns else 'index'
                
                date_val = row.get(date_col) or row.get('Date') or row.name
                if pd.isna(date_val):
                    continue
                
                # Convert to date
                if hasattr(date_val, 'date'):
                    date_val = date_val.date()
                
                data_list.append({
                    'date': date_val,
                    'open': float(row['Open']) if pd.notna(row.get('Open')) else None,
                    'high': float(row['High']) if pd.notna(row.get('High')) else None,
                    'low': float(row['Low']) if pd.notna(row.get('Low')) else None,
                    'close': float(row['Close']) if pd.notna(row.get('Close')) else None,
                    'volume': int(row['Volume']) if pd.notna(row.get('Volume')) else None
                })
            
            if not data_list:
                return False, 0
            
            # Insert into database
            inserted = HistoricDataManager.insert_historic_data(symbol, data_list)
            return True, inserted
            
        except Exception as e:
            print(f"      Error inserting {symbol}: {e}")
            self.stats['errors'].append(f"{symbol}: {e}")
            return False, 0
    
    def get_existing_tables(self) -> set:
        """Get set of symbols that already have historic tables."""
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT table_name FROM information_schema.tables
            WHERE table_schema = 'public' AND table_name LIKE 'hist_%'
        """)
        existing = {row[0].replace('hist_', '').upper() for row in cursor.fetchall()}
        cursor.close()
        conn.close()
        return existing
    
    def load_symbols(self, symbols: List[str]) -> Dict:
        """
        Load historic data for a list of symbols.
        
        Args:
            symbols: List of stock symbols to load
            
        Returns:
            Statistics dict
        """
        # Filter out already-loaded symbols
        existing = self.get_existing_tables()
        original_count = len(symbols)
        symbols = [s for s in symbols if s.upper() not in existing]
        skipped_existing = original_count - len(symbols)
        
        self.stats['total_symbols'] = len(symbols)
        self.stats['start_time'] = datetime.now()
        
        print(f"\n{'='*60}")
        print(f"LOADING HISTORIC DATA")
        print(f"{'='*60}")
        print(f"Total symbols: {original_count}")
        if skipped_existing > 0:
            print(f"Already loaded: {skipped_existing} (skipped)")
        print(f"To load: {len(symbols)}")
        print(f"Period: {self.period}")
        print(f"Batch size: {self.batch_size}")
        print(f"Workers: {self.max_workers}")
        print(f"{'='*60}\n")
        
        if not symbols:
            print("All symbols already loaded!")
            return self.stats
        
        # Process in batches
        batches = [symbols[i:i + self.batch_size] for i in range(0, len(symbols), self.batch_size)]
        
        for batch_idx, batch in enumerate(batches):
            print(f"Batch {batch_idx + 1}/{len(batches)} ({len(batch)} symbols)...")
            
            # Fetch data for batch
            batch_data = self.fetch_batch_data(batch)
            
            if not batch_data:
                print(f"   No data returned for batch")
                self.stats['skipped'] += len(batch)
                continue
            
            # Insert data in parallel
            with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
                futures = {
                    executor.submit(self.insert_symbol_data, symbol, df): symbol
                    for symbol, df in batch_data.items()
                }
                
                for future in as_completed(futures):
                    symbol = futures[future]
                    try:
                        success, rows = future.result()
                        if success:
                            self.stats['success'] += 1
                            self.stats['total_rows'] += rows
                            print(f"   ✅ {symbol}: {rows} rows")
                        else:
                            self.stats['failed'] += 1
                            print(f"   ❌ {symbol}: No data")
                    except Exception as e:
                        self.stats['failed'] += 1
                        print(f"   ❌ {symbol}: {e}")
            
            # Track symbols not in batch_data
            missing = set(batch) - set(batch_data.keys())
            if missing:
                self.stats['skipped'] += len(missing)
                for sym in missing:
                    print(f"   ⚠️  {sym}: No data available")
            
            # Delay between batches
            if batch_idx < len(batches) - 1:
                time.sleep(self.delay_between_batches)
        
        # Calculate elapsed time
        elapsed = (datetime.now() - self.stats['start_time']).total_seconds()
        self.stats['elapsed_seconds'] = elapsed
        
        return self.stats
    
    def print_summary(self):
        """Print loading summary."""
        print(f"\n{'='*60}")
        print("LOADING SUMMARY")
        print(f"{'='*60}")
        print(f"Total symbols: {self.stats['total_symbols']}")
        print(f"Success: {self.stats['success']}")
        print(f"Failed: {self.stats['failed']}")
        print(f"Skipped: {self.stats['skipped']}")
        print(f"Total rows inserted: {self.stats['total_rows']:,}")
        print(f"Elapsed time: {self.stats.get('elapsed_seconds', 0):.1f}s")
        
        if self.stats['errors']:
            print(f"\nErrors ({len(self.stats['errors'])}):")
            for err in self.stats['errors'][:10]:
                print(f"   - {err}")
            if len(self.stats['errors']) > 10:
                print(f"   ... and {len(self.stats['errors']) - 10} more")
        
        print(f"{'='*60}\n")


def load_symbol_metadata(symbols: List[str], max_workers: int = 5):
    """
    Load metadata (sector, industry, market cap) for symbols from yfinance.
    
    Args:
        symbols: List of stock symbols
        max_workers: Number of parallel workers
    """
    print(f"\nLoading metadata for {len(symbols)} symbols...")
    
    def fetch_and_store_metadata(symbol: str) -> bool:
        try:
            ticker = yf.Ticker(symbol)
            info = ticker.info
            
            # Determine market cap category
            market_cap = info.get('marketCap', 0)
            if market_cap >= 200_000_000_000:
                cap_category = 'mega'
            elif market_cap >= 10_000_000_000:
                cap_category = 'large'
            elif market_cap >= 2_000_000_000:
                cap_category = 'mid'
            elif market_cap >= 300_000_000:
                cap_category = 'small'
            else:
                cap_category = 'micro'
            
            SymbolMetadataManager.upsert_symbol(
                symbol=symbol,
                name=info.get('shortName') or info.get('longName'),
                sector=info.get('sector'),
                industry=info.get('industry'),
                market_cap_category=cap_category,
                market_cap_value=market_cap
            )
            return True
        except Exception as e:
            print(f"   Warning: Could not get metadata for {symbol}: {e}")
            return False
    
    success = 0
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {executor.submit(fetch_and_store_metadata, sym): sym for sym in symbols}
        for future in as_completed(futures):
            if future.result():
                success += 1
    
    print(f"   Loaded metadata for {success}/{len(symbols)} symbols")


def main():
    parser = argparse.ArgumentParser(
        description="Load historic stock data from Yahoo Finance",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python load_historic.py                        # Load all symbols from data folder
  python load_historic.py --symbols AAPL MSFT    # Load specific symbols
  python load_historic.py --category mega        # Load mega cap stocks only
  python load_historic.py --test                 # Test with 5 symbols
  python load_historic.py --period 5y            # Load 5 years of data
  python load_historic.py --with-metadata        # Also load symbol metadata
        """
    )
    
    parser.add_argument(
        '--symbols', '-s',
        nargs='+',
        help='Specific symbols to load'
    )
    
    parser.add_argument(
        '--csv',
        help='Path to CSV file with symbols'
    )
    
    parser.add_argument(
        '--folder',
        default='app/data/symbols/nasdaq',
        help='Folder containing CSV files with symbols'
    )
    
    parser.add_argument(
        '--category', '-c',
        choices=['mega', 'large', 'mid', 'small', 'micro'],
        help='Load only symbols in this market cap category'
    )
    
    parser.add_argument(
        '--period', '-p',
        default='max',
        choices=['1mo', '3mo', '6mo', '1y', '2y', '5y', '10y', 'max'],
        help='Time period to fetch (default: max)'
    )
    
    parser.add_argument(
        '--batch-size', '-b',
        type=int,
        default=50,
        help='Number of symbols per API batch (default: 50)'
    )
    
    parser.add_argument(
        '--workers', '-w',
        type=int,
        default=5,
        help='Number of parallel workers for DB insertion (default: 5)'
    )
    
    parser.add_argument(
        '--test', '-t',
        action='store_true',
        help='Test mode: load only 5 symbols'
    )
    
    parser.add_argument(
        '--with-metadata', '-m',
        action='store_true',
        help='Also load symbol metadata (sector, industry, etc.)'
    )
    
    parser.add_argument(
        '--limit',
        type=int,
        help='Limit number of symbols to load'
    )
    
    args = parser.parse_args()
    
    # Initialize loader
    loader = BulkHistoricLoader(
        period=args.period,
        batch_size=args.batch_size,
        max_workers=args.workers
    )
    
    # Determine symbols to load
    if args.symbols:
        symbols = args.symbols
    elif args.csv:
        symbols = loader.get_symbols_from_csv(args.csv)
    elif args.category:
        symbols = SymbolMetadataManager.get_symbols_by_filter(market_cap_category=args.category)
        if not symbols:
            print(f"No symbols found for category '{args.category}'. Load metadata first.")
            sys.exit(1)
    else:
        # Load from folder
        folder_path = Path(project_root) / args.folder
        if folder_path.exists():
            symbols = loader.get_symbols_from_folder(str(folder_path))
        else:
            print(f"Folder not found: {folder_path}")
            sys.exit(1)
    
    # Apply test/limit filters
    if args.test:
        symbols = symbols[:5]
        print("TEST MODE: Loading only 5 symbols")
    elif args.limit:
        symbols = symbols[:args.limit]
    
    if not symbols:
        print("No symbols to load!")
        sys.exit(1)
    
    # Load metadata if requested
    if args.with_metadata:
        load_symbol_metadata(symbols, max_workers=args.workers)
    
    # Load historic data
    loader.load_symbols(symbols)
    loader.print_summary()


if __name__ == "__main__":
    main()
