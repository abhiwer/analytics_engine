#!/usr/bin/env python3
"""
Archive Cron Job Script

This script archives live minute data older than 7 days to per-symbol historic tables.
Run this script daily after market close via cron.

Usage:
    python archive_cron.py                    # Archive with default 7 days
    python archive_cron.py --days 5           # Keep only 5 days
    python archive_cron.py --dry-run          # Preview without making changes

Cron example (run daily at 5:30 PM EST after market close):
    30 17 * * 1-5 cd /path/to/project && /path/to/venv/bin/python scripts/archive_cron.py >> logs/archive.log 2>&1
"""

import argparse
import sys
import os
from datetime import datetime, timedelta
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Now import app modules
from app.database import get_db_connection, TableManager, HistoricDataManager


def archive_live_to_historic(days_to_keep: int = 7, dry_run: bool = False) -> dict:
    """
    Archive live minute data to per-symbol historic tables.
    
    Process:
    1. Find all data in live_prices older than `days_to_keep` days
    2. For each symbol with old data:
       - Aggregate minute data to daily OHLCV
       - Insert into hist_{symbol} table
    3. Delete archived data from live_prices
    
    Args:
        days_to_keep: Number of days to keep in live_prices (default: 7)
        dry_run: If True, only show what would happen without making changes
        
    Returns:
        Dict with archive statistics
    """
    cutoff_date = datetime.now() - timedelta(days=days_to_keep)
    
    results = {
        'cutoff_date': cutoff_date.isoformat(),
        'days_to_keep': days_to_keep,
        'dry_run': dry_run,
        'symbols_processed': 0,
        'rows_archived': 0,
        'rows_deleted': 0,
        'errors': []
    }
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Get distinct symbols with old data
        cursor.execute("""
            SELECT DISTINCT symbol, COUNT(*) as row_count
            FROM live_prices
            WHERE date < %s
            GROUP BY symbol
            ORDER BY symbol
        """, (cutoff_date,))
        
        symbols_with_old_data = cursor.fetchall()
        
        if not symbols_with_old_data:
            print(f"No data older than {days_to_keep} days found. Nothing to archive.")
            cursor.close()
            conn.close()
            return results
        
        print(f"Found {len(symbols_with_old_data)} symbols with data to archive")
        print(f"Cutoff date: {cutoff_date}")
        print("-" * 60)
        
        for symbol, row_count in symbols_with_old_data:
            try:
                print(f"Processing {symbol}: {row_count} rows to archive...")
                
                if dry_run:
                    results['symbols_processed'] += 1
                    results['rows_archived'] += row_count
                    continue
                
                # Get the historic table name
                table_name = TableManager.sanitize_table_name(symbol)
                
                # Ensure historic table exists
                TableManager.create_historic_table(symbol)
                
                # Aggregate minute data to daily OHLCV and insert
                cursor.execute(f"""
                    INSERT INTO {table_name} (date, open, high, low, close, volume)
                    SELECT 
                        DATE(date) as day,
                        (ARRAY_AGG(open ORDER BY date))[1] as open,
                        MAX(high) as high,
                        MIN(low) as low,
                        (ARRAY_AGG(close ORDER BY date DESC))[1] as close,
                        SUM(volume) as volume
                    FROM live_prices
                    WHERE symbol = %s AND date < %s
                    GROUP BY DATE(date)
                    ON CONFLICT (date) DO UPDATE SET
                        open = EXCLUDED.open,
                        high = EXCLUDED.high,
                        low = EXCLUDED.low,
                        close = EXCLUDED.close,
                        volume = EXCLUDED.volume
                """, (symbol, cutoff_date))
                
                archived_rows = cursor.rowcount
                results['rows_archived'] += archived_rows
                results['symbols_processed'] += 1
                
                print(f"  → Archived {archived_rows} daily records to {table_name}")
                
            except Exception as e:
                error_msg = f"Error processing {symbol}: {str(e)}"
                print(f"  ✗ {error_msg}")
                results['errors'].append(error_msg)
        
        # Delete archived data from live_prices
        if not dry_run:
            print("-" * 60)
            print("Deleting archived data from live_prices...")
            
            cursor.execute("""
                DELETE FROM live_prices
                WHERE date < %s
            """, (cutoff_date,))
            
            results['rows_deleted'] = cursor.rowcount
            print(f"Deleted {results['rows_deleted']} rows from live_prices")
            
            conn.commit()
        
        cursor.close()
        conn.close()
        
    except Exception as e:
        results['errors'].append(f"Fatal error: {str(e)}")
        print(f"Fatal error: {e}")
    
    return results


def vacuum_live_prices():
    """
    Run VACUUM on live_prices to reclaim space.
    Call this after archiving large amounts of data.
    """
    try:
        conn = get_db_connection()
        conn.autocommit = True  # VACUUM requires autocommit
        cursor = conn.cursor()
        
        print("Running VACUUM on live_prices...")
        cursor.execute("VACUUM ANALYZE live_prices")
        print("VACUUM completed")
        
        cursor.close()
        conn.close()
    except Exception as e:
        print(f"Error running VACUUM: {e}")


def print_stats():
    """Print current database statistics."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Live prices stats
        cursor.execute("SELECT COUNT(*) FROM live_prices")
        live_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(DISTINCT symbol) FROM live_prices")
        live_symbols = cursor.fetchone()[0]
        
        cursor.execute("SELECT MIN(date), MAX(date) FROM live_prices")
        date_range = cursor.fetchone()
        
        # Historic tables count
        cursor.execute("""
            SELECT COUNT(*) FROM information_schema.tables
            WHERE table_schema = 'public' AND table_name LIKE 'hist_%'
        """)
        hist_tables = cursor.fetchone()[0]
        
        print("\n" + "=" * 60)
        print("DATABASE STATISTICS")
        print("=" * 60)
        print(f"Live Prices Table:")
        print(f"  - Total rows: {live_count:,}")
        print(f"  - Distinct symbols: {live_symbols}")
        print(f"  - Date range: {date_range[0]} to {date_range[1]}")
        print(f"\nHistoric Tables: {hist_tables}")
        print("=" * 60 + "\n")
        
        cursor.close()
        conn.close()
    except Exception as e:
        print(f"Error getting stats: {e}")


def main():
    parser = argparse.ArgumentParser(
        description="Archive live minute data to historic tables",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python archive_cron.py                  # Archive data older than 7 days
  python archive_cron.py --days 5         # Archive data older than 5 days
  python archive_cron.py --dry-run        # Preview without making changes
  python archive_cron.py --stats          # Show database statistics
  python archive_cron.py --vacuum         # Run VACUUM after archive
        """
    )
    
    parser.add_argument(
        '--days', '-d',
        type=int,
        default=7,
        help='Number of days to keep in live_prices (default: 7)'
    )
    
    parser.add_argument(
        '--dry-run', '-n',
        action='store_true',
        help='Preview what would happen without making changes'
    )
    
    parser.add_argument(
        '--stats', '-s',
        action='store_true',
        help='Show database statistics'
    )
    
    parser.add_argument(
        '--vacuum', '-v',
        action='store_true',
        help='Run VACUUM after archiving to reclaim space'
    )
    
    args = parser.parse_args()
    
    print(f"\n{'='*60}")
    print(f"ARCHIVE CRON JOB - {datetime.now().isoformat()}")
    print(f"{'='*60}\n")
    
    if args.stats:
        print_stats()
        return
    
    if args.dry_run:
        print("*** DRY RUN MODE - No changes will be made ***\n")
    
    # Run archive
    results = archive_live_to_historic(
        days_to_keep=args.days,
        dry_run=args.dry_run
    )
    
    # Print summary
    print("\n" + "=" * 60)
    print("ARCHIVE SUMMARY")
    print("=" * 60)
    print(f"Cutoff date: {results['cutoff_date']}")
    print(f"Days to keep: {results['days_to_keep']}")
    print(f"Symbols processed: {results['symbols_processed']}")
    print(f"Rows archived: {results['rows_archived']}")
    print(f"Rows deleted: {results['rows_deleted']}")
    
    if results['errors']:
        print(f"\nErrors ({len(results['errors'])}):")
        for error in results['errors']:
            print(f"  - {error}")
    
    print("=" * 60 + "\n")
    
    # Run VACUUM if requested
    if args.vacuum and not args.dry_run:
        vacuum_live_prices()
    
    # Show stats after archive
    print_stats()


if __name__ == "__main__":
    main()
