"""
Database connection and session management.

This module provides centralized database connection handling for the application.
All API routes should import `get_db` from here for FastAPI dependency injection.
"""

from typing import Generator
import psycopg2
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from contextlib import contextmanager
from app.config import settings

# SQLAlchemy engine for PostgreSQL with connection pooling
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20
)

# SQLAlchemy session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    """
    FastAPI dependency for database session.

    Yields a SQLAlchemy session and ensures proper cleanup.

    Usage:
        from app.database.connection import get_db

        @router.get("/example")
        def example(db: Session = Depends(get_db)):
            ...
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def get_db_context() -> Generator[Session, None, None]:
    """
    Context manager for database session (for non-FastAPI usage).

    Usage:
        from app.database.connection import get_db_context

        with get_db_context() as db:
            ...
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def get_raw_connection():
    """Context manager for raw PostgreSQL connection using psycopg2."""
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
    """Get a raw PostgreSQL database connection (non-context manager)."""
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
    with get_db_context() as db:
        yield db


@contextmanager
def get_live_db():
    """Context manager for live database connection (PostgreSQL)."""
    with get_db_context() as db:
        yield db


# Engine aliases for backward compatibility
engine_historic = engine
engine_live = engine
