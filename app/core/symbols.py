"""
Centralized symbol normalization utilities.

This module provides consistent symbol handling across the application.
Symbols are stored in the database with underscores (e.g., BTC_USD)
but Yahoo Finance uses hyphens (e.g., BTC-USD).
"""

import re
from typing import List


def to_db_symbol(symbol: str) -> str:
    """
    Convert a symbol to database format (uppercase with underscores).

    Examples:
        to_db_symbol("btc-usd") -> "BTC_USD"
        to_db_symbol("AAPL") -> "AAPL"
        to_db_symbol("BRK.B") -> "BRK_B"

    Args:
        symbol: Raw symbol string

    Returns:
        Normalized symbol for database storage
    """
    return symbol.strip().upper().replace('-', '_').replace('.', '_')


def to_yahoo_symbol(symbol: str) -> str:
    """
    Convert a symbol to Yahoo Finance format (uppercase with hyphens).

    Examples:
        to_yahoo_symbol("BTC_USD") -> "BTC-USD"
        to_yahoo_symbol("aapl") -> "AAPL"
        to_yahoo_symbol("BRK_B") -> "BRK-B"

    Args:
        symbol: Raw symbol string

    Returns:
        Normalized symbol for Yahoo Finance API
    """
    return symbol.strip().upper().replace('_', '-')


def to_db_symbols(symbols: List[str]) -> List[str]:
    """
    Convert a list of symbols to database format.

    Args:
        symbols: List of raw symbol strings

    Returns:
        List of normalized symbols for database storage
    """
    return [to_db_symbol(s) for s in symbols]


def to_yahoo_symbols(symbols: List[str]) -> List[str]:
    """
    Convert a list of symbols to Yahoo Finance format.

    Args:
        symbols: List of raw symbol strings

    Returns:
        List of normalized symbols for Yahoo Finance API
    """
    return [to_yahoo_symbol(s) for s in symbols]


def normalize_symbol(symbol: str) -> str:
    """
    Normalize a symbol to a consistent format (uppercase, trimmed).

    This is a basic normalization that doesn't change separators.
    Use to_db_symbol or to_yahoo_symbol for format-specific normalization.

    Args:
        symbol: Raw symbol string

    Returns:
        Uppercase, trimmed symbol
    """
    return symbol.strip().upper()


def is_valid_symbol(symbol: str) -> bool:
    """
    Check if a symbol is valid.

    Valid symbols:
    - 1-20 characters
    - Alphanumeric, hyphens, underscores, or dots
    - Cannot be empty

    Args:
        symbol: Symbol to validate

    Returns:
        True if valid, False otherwise
    """
    if not symbol or not symbol.strip():
        return False

    normalized = symbol.strip()
    if len(normalized) > 20:
        return False

    # Allow alphanumeric, hyphens, underscores, dots
    pattern = r'^[A-Za-z0-9\-_.]+$'
    return bool(re.match(pattern, normalized))


def parse_symbol_list(symbols_str: str, delimiter: str = ',') -> List[str]:
    """
    Parse a delimited string of symbols into a list.

    Args:
        symbols_str: Comma-separated (or other delimiter) symbol string
        delimiter: Separator character (default: comma)

    Returns:
        List of normalized symbols (empty strings filtered out)
    """
    if not symbols_str:
        return []

    return [
        normalize_symbol(s)
        for s in symbols_str.split(delimiter)
        if s.strip()
    ]
