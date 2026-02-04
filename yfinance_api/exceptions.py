"""
Custom exceptions for YFinance API wrapper.
"""


class YFinanceError(Exception):
    """Base exception for YFinance API errors."""
    pass


class TickerNotFoundError(YFinanceError):
    """Raised when ticker symbol is not found."""
    def __init__(self, ticker: str):
        self.ticker = ticker
        super().__init__(f"Ticker '{ticker}' not found or no data available")


class InvalidPeriodError(YFinanceError):
    """Raised when an invalid period is specified."""
    def __init__(self, period: str, valid_periods: list):
        self.period = period
        self.valid_periods = valid_periods
        super().__init__(f"Invalid period '{period}'. Valid periods: {valid_periods}")


class InvalidIntervalError(YFinanceError):
    """Raised when an invalid interval is specified."""
    def __init__(self, interval: str, valid_intervals: list):
        self.interval = interval
        self.valid_intervals = valid_intervals
        super().__init__(f"Invalid interval '{interval}'. Valid intervals: {valid_intervals}")


class RateLimitError(YFinanceError):
    """Raised when rate limit is exceeded."""
    def __init__(self, message: str = "Rate limit exceeded"):
        super().__init__(message)


class ConnectionError(YFinanceError):
    """Raised when connection to Yahoo Finance fails."""
    def __init__(self, message: str = "Failed to connect to Yahoo Finance"):
        super().__init__(message)


class DataProcessingError(YFinanceError):
    """Raised when data processing fails."""
    def __init__(self, ticker: str, message: str):
        self.ticker = ticker
        super().__init__(f"Error processing data for '{ticker}': {message}")


class TimeoutError(YFinanceError):
    """Raised when request times out."""
    def __init__(self, ticker: str, timeout: int):
        self.ticker = ticker
        self.timeout = timeout
        super().__init__(f"Request for '{ticker}' timed out after {timeout} seconds")
