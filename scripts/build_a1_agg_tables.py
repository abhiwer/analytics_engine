import os
import sys
from pathlib import Path
import psycopg2
import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta

# CONFIGURATION
# DB_HOST = os.getenv('PGHOST', 'localhost')
# DB_PORT = os.getenv('PGPORT', '5432')
# DB_NAME = os.getenv('PGDATABASE', 'your_db')
# DB_USER = os.getenv('PGUSER', 'your_user')
# DB_PASS = os.getenv('PGPASSWORD', 'your_password')
DB_HOST: str = "localhost"
DB_PORT: int = 5432
DB_NAME: str = "stock_data"
DB_USER: str = "stock_user"
DB_PASS: str = "stock_password"

# Directory containing all.txt files for a1-level categories
BY_CATEGORY_DIR = Path(__file__).parent.parent / 'app/data/symbols/nasdaq/by_category'

# Full-history aggregation (no date cutoff)
START_DATE = None

CREATE_TABLE_SQL = '''
CREATE TABLE IF NOT EXISTS {table_name} (
    id SERIAL PRIMARY KEY,
    symbol TEXT NOT NULL,
    date DATE NOT NULL,
    open NUMERIC,
    high NUMERIC,
    low NUMERIC,
    close NUMERIC,
    volume BIGINT
);
'''

INSERT_SQL = '''
INSERT INTO {table_name} (symbol, date, open, high, low, close, volume)
VALUES (%s, %s, %s, %s, %s, %s, %s)
'''

SELECT_SQL = '''
SELECT date, open, high, low, close, volume FROM {hist_table}
{where_clause}
ORDER BY date ASC
'''

def get_connection():
    return psycopg2.connect(
        host=DB_HOST, port=DB_PORT, dbname=DB_NAME, user=DB_USER, password=DB_PASS
    )

def sanitize_name(name):
    return (
        name.lower()
        .replace('&', 'and')
        .replace('-', '_')
        .replace(' ', '_')
        .replace('/', '_')
        .replace('.', '_')
        .replace('__', '_')
    )

def main():
    conn = get_connection()
    cur = conn.cursor()
    # Get all existing per-symbol tables
    cur.execute("""
        SELECT table_name FROM information_schema.tables
        WHERE table_schema = 'public' AND table_name LIKE 'hist_%'
    """)
    existing_tables = {row[0] for row in cur.fetchall()}

    for a in BY_CATEGORY_DIR.iterdir():
        if not a.is_dir():
            continue
        for a1 in a.iterdir():
            if not a1.is_dir():
                continue
            all_txt = a1 / 'all.txt'
            if not all_txt.exists():
                continue
            with open(all_txt) as f:
                symbols = [line.strip() for line in f if line.strip()]
            if not symbols:
                continue
            # Table name: nasdaq_{main_category}_{subcategory}_agg3y
            table_name = f"nasdaq_{sanitize_name(a.name)}_{sanitize_name(a1.name)}_agg3y"
            print(f"Building table: {table_name} for {len(symbols)} symbols")
            cur.execute(CREATE_TABLE_SQL.format(table_name=table_name))
            conn.commit()
            for symbol in symbols:
                hist_table = f"hist_{symbol.lower()}"
                if hist_table not in existing_tables:
                    print(f"  Table {hist_table} does not exist for {symbol}, trying Yahoo Finance...")
                    try:
                        if START_DATE:
                            df = yf.download(symbol, start=START_DATE, progress=False)
                        else:
                            df = yf.download(symbol, period="max", progress=False)
                        if not df.empty:
                            for idx, row in df.iterrows():
                                date_val = idx.date() if hasattr(idx, 'date') else idx
                                open_ = float(row['Open']) if not pd.isna(row.get('Open')) else None
                                high_ = float(row['High']) if not pd.isna(row.get('High')) else None
                                low_ = float(row['Low']) if not pd.isna(row.get('Low')) else None
                                close_ = float(row['Close']) if not pd.isna(row.get('Close')) else None
                                volume_ = int(row['Volume']) if not pd.isna(row.get('Volume')) else None
                                cur.execute(INSERT_SQL.format(table_name=table_name), (symbol, date_val, open_, high_, low_, close_, volume_))
                            conn.commit()
                            print(f"    Inserted Yahoo data for {symbol}")
                        else:
                            print(f"    No Yahoo data for {symbol}")
                    except Exception as e:
                        print(f"    Error fetching/inserting Yahoo data for {symbol}: {e}")
                        conn.rollback()
                    continue
                try:
                    if START_DATE:
                        where_clause = "WHERE date >= %s"
                        params = (START_DATE,)
                    else:
                        where_clause = ""
                        params = ()
                    cur.execute(SELECT_SQL.format(hist_table=hist_table, where_clause=where_clause), params)
                    rows = cur.fetchall()
                    for row in rows:
                        cur.execute(INSERT_SQL.format(table_name=table_name), (symbol, *row))
                    conn.commit()
                except Exception as e:
                    print(f"  Skipping {symbol}: {e}")
                    conn.rollback()
    cur.close()
    conn.close()

if __name__ == "__main__":
    main()
