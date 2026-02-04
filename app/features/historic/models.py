from sqlalchemy import Column, Text, Real, Integer
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()


class HistoricData(Base):
    """SQLAlchemy model for historic stock data."""
    __abstract__ = True  # This is abstract since table names are dynamic
    
    Date = Column(Text, primary_key=True)
    Open = Column(Real, nullable=False)
    High = Column(Real, nullable=False)
    Low = Column(Real, nullable=False)
    Close = Column(Real, nullable=False)
    Adj_Close = Column("Adj Close", Real, nullable=False)
    Volume = Column(Integer, nullable=False)
