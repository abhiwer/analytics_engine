"""
Database initialization and migration script.
Creates all required tables in PostgreSQL.
"""

from sqlalchemy import create_engine, text
from app.config import settings
from app.database.models import Base


def _get_columns(conn, table_name: str) -> set:
    result = conn.execute(text(
        """
        SELECT column_name
        FROM information_schema.columns
        WHERE table_name = :table_name
        """
    ), {"table_name": table_name})
    return {row[0] for row in result.fetchall()}


def _ensure_live_prices_schema(conn) -> None:
    """Ensure live_prices has all expected columns."""
    if not conn.execute(text(
        "SELECT to_regclass('public.live_prices')"
    )).scalar():
        return

    existing = _get_columns(conn, "live_prices")
    columns = {
        "price": "NUMERIC(15, 2)",
        "bid": "NUMERIC(15, 2)",
        "ask": "NUMERIC(15, 2)",
        "volume": "INTEGER",
        "timestamp": "TIMESTAMP",
        "change": "NUMERIC(15, 2)",
        "change_percent": "NUMERIC(10, 4)",
        "market_cap": "NUMERIC(20, 2)",
        "pe_ratio": "NUMERIC(10, 2)",
        "updated_at": "TIMESTAMP"
    }

    for name, col_type in columns.items():
        if name not in existing:
            conn.execute(text(f"ALTER TABLE live_prices ADD COLUMN {name} {col_type}"))


def init_database():
    """Initialize database by creating all tables."""
    print("🔧 Initializing PostgreSQL database...")

    # Create engine
    engine = create_engine(settings.DATABASE_URL)

    # Create all tables (checkfirst=True prevents errors on existing tables)
    Base.metadata.create_all(bind=engine, checkfirst=True)

    # Ensure schema matches models for existing tables
    with engine.begin() as conn:
        _ensure_live_prices_schema(conn)
        total_tables = conn.execute(text(
            "SELECT count(*) FROM information_schema.tables WHERE table_type='BASE TABLE'"
        )).scalar()

    print("✅ Database initialization complete!")
    print(f"   Database URL: {settings.DATABASE_URL}")
    print(f"   Tables created/verified: {len(Base.metadata.tables)} tables")
    print(f"   Total tables in database: {total_tables}")

    return engine


def drop_all_tables():
    """Drop all tables (use with caution)."""
    print("⚠️  WARNING: This will drop ALL tables!")
    response = input("Type 'yes' to confirm: ")

    if response.lower() != 'yes':
        print("Cancelled.")
        return

    print("🗑️  Dropping all tables...")

    engine = create_engine(settings.DATABASE_URL)
    Base.metadata.drop_all(bind=engine)

    print("✅ All tables dropped!")


def get_table_info():
    """Get information about all tables."""
    print("\n📊 Database Tables:")
    print("-" * 80)

    for table_name, table in Base.metadata.tables.items():
        print(f"\n  📋 {table_name}")
        print(f"     Columns: {', '.join([col.name for col in table.columns])}")


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1:
        if sys.argv[1] == "init":
            init_database()
        elif sys.argv[1] == "drop":
            drop_all_tables()
        elif sys.argv[1] == "info":
            get_table_info()
        else:
            print("Usage: python init_db.py [init|drop|info]")
    else:
        print("Usage: python init_db.py [init|drop|info]")
        print("\nCommands:")
        print("  init  - Initialize database (create all tables)")
        print("  drop  - Drop all tables (use with caution!)")
        print("  info  - Show database table information")
