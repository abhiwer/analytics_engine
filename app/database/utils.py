from typing import Any


def table_exists(conn: Any, table_name: str) -> bool:
    """Check if a table exists in the PostgreSQL database."""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT EXISTS (
            SELECT FROM information_schema.tables 
            WHERE table_schema = 'public' 
            AND table_name = %s
        );
    """, (table_name,))
    result = cursor.fetchone()
    return result[0] if result else False


def create_historic_table(conn: Any, table_name: str) -> None:
    """Create a historic data table if it doesn't exist."""
    cursor = conn.cursor()
    cursor.execute(f'''
        CREATE TABLE IF NOT EXISTS "{table_name}" (
            "Date" TIMESTAMP PRIMARY KEY,
            "Open" DOUBLE PRECISION NOT NULL,
            "High" DOUBLE PRECISION NOT NULL,
            "Low" DOUBLE PRECISION NOT NULL,
            "Close" DOUBLE PRECISION NOT NULL,
            "Adj Close" DOUBLE PRECISION NOT NULL,
            "Volume" BIGINT NOT NULL
        )
    ''')
    conn.commit()


def create_live_table(conn: Any, table_name: str) -> None:
    """Create a live data table if it doesn't exist."""
    cursor = conn.cursor()
    cursor.execute(f'''
        CREATE TABLE IF NOT EXISTS "{table_name}" (
            "Date" TIMESTAMP PRIMARY KEY,
            "Open" DOUBLE PRECISION NOT NULL,
            "High" DOUBLE PRECISION NOT NULL,
            "Low" DOUBLE PRECISION NOT NULL,
            "Close" DOUBLE PRECISION NOT NULL,
            "Volume" BIGINT NOT NULL,
            "Dividends" DOUBLE PRECISION NOT NULL,
            "Stock Splits" DOUBLE PRECISION NOT NULL
        )
    ''')
    conn.commit()
