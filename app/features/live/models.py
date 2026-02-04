from sqlalchemy import Column, Text, Real, Integer
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()


class LiveData(Base):
    """SQLAlchemy model for live stock data."""
    __abstract__ = True  # This is abstract since table names are dynamic
    
    Date = Column(Text, primary_key=True)
    Open = Column(Real, nullable=False)
    High = Column(Real, nullable=False)
    Low = Column(Real, nullable=False)
    Close = Column(Real, nullable=False)
    Volume = Column(Integer, nullable=False)
    Dividends = Column(Real, nullable=False)
    Stock_Splits = Column("Stock Splits", Real, nullable=False)
