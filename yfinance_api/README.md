# YFinance API Wrapper

A standalone, customizable wrapper for Yahoo Finance API (yfinance).

## Structure

```
yfinance_api/
├── __init__.py         # Main exports
├── client.py           # Core yfinance client wrapper
├── config.py           # Configuration settings
├── models.py           # Data models
├── exceptions.py       # Custom exceptions
├── cache.py            # Caching layer (optional)
└── README.md
```

## Features

- **Configurable**: Timeouts, retries, rate limiting
- **Robust Error Handling**: Custom exceptions, fallbacks
- **Caching**: Optional caching layer to reduce API calls
- **Type Hints**: Full type annotations
- **Extensible**: Easy to add new methods

## Usage

```python
from yfinance_api import YFinanceClient

client = YFinanceClient()

# Get historic data
data = client.get_historic_data("BTC-GBP", period="max")

# Get live price
price = client.get_live_price("AAPL")

# Get multiple tickers
data = client.get_multiple_tickers(["AAPL", "GOOGL", "MSFT"])

# Analyze performance
performance = client.analyze_performance(["BTC-GBP", "ETH-GBP"], period="daily")
```

## Configuration

```python
from yfinance_api import YFinanceConfig

config = YFinanceConfig(
    timeout=30,
    max_retries=3,
    retry_delay=1.0,
    cache_enabled=True,
    cache_ttl=300,  # 5 minutes
)

client = YFinanceClient(config=config)
```

## Customization

Edit `config.py` to change default settings:
- Timeout values
- Retry logic
- Rate limiting
- Default periods and intervals
