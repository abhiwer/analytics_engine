import os
import re
from pathlib import Path
import psycopg2

DB_HOST = os.getenv("PGHOST", "localhost")
DB_PORT = int(os.getenv("PGPORT", "5432"))
DB_NAME = os.getenv("PGDATABASE", "stock_data")
DB_USER = os.getenv("PGUSER", "stock_user")
DB_PASS = os.getenv("PGPASSWORD", "stock_password")

MARKETCAP_DIR = Path(__file__).parent.parent / "app/data/symbols/nasdaq/marketcap"

CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS {table_name} (
    date DATE PRIMARY KEY,
    avg_close NUMERIC,
    symbol_count INTEGER
);
"""

def get_connection():
    return psycopg2.connect(
        host=DB_HOST, port=DB_PORT, dbname=DB_NAME, user=DB_USER, password=DB_PASS
    )

def sanitize_bucket(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")

def sanitize_symbol(symbol: str) -> str:
    clean = re.sub(r"[^a-z0-9]", "_", symbol.lower())
    return f"hist_{clean}"

def main():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT table_name FROM information_schema.tables
        WHERE table_schema = 'public' AND table_name LIKE 'hist_%'
    """)
    existing_tables = {row[0] for row in cur.fetchall()}

    for path in sorted(MARKETCAP_DIR.glob("*.txt")):
        bucket = path.stem
        with open(path) as f:
            symbols = [line.strip() for line in f if line.strip()]
        if not symbols:
            continue

        table_name = f"marketcap_{sanitize_bucket(bucket)}_agg"
        print(f"Building {table_name} from {len(symbols)} symbols")
        cur.execute(CREATE_TABLE_SQL.format(table_name=table_name))
        conn.commit()

        union_parts = []
        for symbol in symbols:
            hist_table = sanitize_symbol(symbol)
            if hist_table not in existing_tables:
                continue
            union_parts.append(
                f"SELECT date, close, '{symbol}' AS symbol FROM {hist_table}"
            )

        if not union_parts:
            print(f"  No historic tables found for {bucket}")
            continue

        union_sql = " UNION ALL ".join(union_parts)
        cur.execute(f"""
            INSERT INTO {table_name} (date, avg_close, symbol_count)
            SELECT date::date AS date,
                   AVG(close) AS avg_close,
                   COUNT(DISTINCT symbol) AS symbol_count
            FROM ({union_sql}) AS combined
            GROUP BY date::date
            ON CONFLICT (date)
            DO UPDATE SET avg_close = EXCLUDED.avg_close,
                          symbol_count = EXCLUDED.symbol_count
        """)
        conn.commit()

    cur.close()
    conn.close()

if __name__ == "__main__":
    main()
