"""
YFinance API Configuration

Customize these settings to tweak the API behavior.
"""
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class YFinanceConfig:
    """Configuration for YFinance API client."""
    
    # Request settings
    timeout: int = 30  # Request timeout in seconds
    max_retries: int = 3  # Number of retries on failure
    retry_delay: float = 1.0  # Delay between retries (seconds)
    
    # Rate limiting
    rate_limit_enabled: bool = True
    requests_per_minute: int = 60  # Max requests per minute
    
    # Caching
    cache_enabled: bool = False
    cache_ttl: int = 300  # Cache time-to-live in seconds (5 minutes)
    
    # Default data settings
    default_period: str = "1mo"  # Default period for historic data
    default_interval: str = "1d"  # Default interval
    
    # Available periods: 1d, 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y, 10y, ytd, max
    valid_periods: List[str] = field(default_factory=lambda: [
        "1d", "5d", "1mo", "3mo", "6mo", "1y", "2y", "5y", "10y", "ytd", "max"
    ])
    
    # Available intervals: 1m, 2m, 5m, 15m, 30m, 60m, 90m, 1h, 1d, 5d, 1wk, 1mo, 3mo
    valid_intervals: List[str] = field(default_factory=lambda: [
        "1m", "2m", "5m", "15m", "30m", "60m", "90m", "1h", "1d", "5d", "1wk", "1mo", "3mo"
    ])
    
    # Progress bar (set False for cleaner logs)
    show_progress: bool = False
    
    # Error handling
    raise_on_error: bool = False  # Raise exception or return None
    log_errors: bool = True
    
    # Data processing
    auto_adjust: bool = True  # Auto-adjust OHLC for splits/dividends
    prepost: bool = False  # Include pre/post market data
    actions: bool = True  # Include dividends and stock splits
    
    def validate_period(self, period: str) -> bool:
        """Check if period is valid."""
        return period in self.valid_periods
    
    def validate_interval(self, interval: str) -> bool:
        """Check if interval is valid."""
        return interval in self.valid_intervals


# Default configuration instance
default_config = YFinanceConfig()
