import psycopg2
from sqlalchemy import create_engine
from contextlib import contextmanager
from app.config import settings

# SQLAlchemy engine for PostgreSQL
engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)


@contextmanager
def get_db():
    """Context manager for PostgreSQL database connection."""
    conn = psycopg2.connect(
        host=settings.DB_HOST,
        port=settings.DB_PORT,
        database=settings.DB_NAME,
        user=settings.DB_USER,
        password=settings.DB_PASSWORD
    )
    try:
        yield conn
    finally:
        conn.close()


def get_db_connection():
    """Get a PostgreSQL database connection (non-context manager)."""
    return psycopg2.connect(
        host=settings.DB_HOST,
        port=settings.DB_PORT,
        database=settings.DB_NAME,
        user=settings.DB_USER,
        password=settings.DB_PASSWORD
    )


# Backward compatibility aliases
@contextmanager
def get_historic_db():
    """Context manager for historic database connection (PostgreSQL)."""
    with get_db() as conn:
        yield conn


@contextmanager
def get_live_db():
    """Context manager for live database connection (PostgreSQL)."""
    with get_db() as conn:
        yield conn


# Engine aliases for backward compatibility
engine_historic = engine
engine_live = engine
