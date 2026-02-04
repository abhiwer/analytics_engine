from sqlalchemy import Column, String, Date, Numeric, BigInteger
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class AggResultModel(Base):
    __abstract__ = True  # This is a base for dynamic reflection
    symbol = Column(String, primary_key=True)
    date = Column(Date, primary_key=True)
    open = Column(Numeric)
    high = Column(Numeric)
    low = Column(Numeric)
    close = Column(Numeric)
    volume = Column(BigInteger)
    subcategory = Column(String)
