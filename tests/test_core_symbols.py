"""
Tests for app.core.symbols module.
"""

import pytest
from app.core.symbols import (
    to_db_symbol,
    to_yahoo_symbol,
    to_db_symbols,
    to_yahoo_symbols,
    normalize_symbol,
    is_valid_symbol,
    parse_symbol_list
)


class TestToDbSymbol:
    """Tests for to_db_symbol function."""

    def test_uppercase_conversion(self):
        assert to_db_symbol("aapl") == "AAPL"
        assert to_db_symbol("Aapl") == "AAPL"

    def test_hyphen_to_underscore(self):
        assert to_db_symbol("BTC-USD") == "BTC_USD"
        assert to_db_symbol("btc-usd") == "BTC_USD"

    def test_dot_to_underscore(self):
        assert to_db_symbol("BRK.B") == "BRK_B"
        assert to_db_symbol("brk.b") == "BRK_B"

    def test_strip_whitespace(self):
        assert to_db_symbol("  AAPL  ") == "AAPL"
        assert to_db_symbol("\tMSFT\n") == "MSFT"

    def test_already_normalized(self):
        assert to_db_symbol("AAPL") == "AAPL"
        assert to_db_symbol("BTC_USD") == "BTC_USD"


class TestToYahooSymbol:
    """Tests for to_yahoo_symbol function."""

    def test_uppercase_conversion(self):
        assert to_yahoo_symbol("aapl") == "AAPL"
        assert to_yahoo_symbol("Aapl") == "AAPL"

    def test_underscore_to_hyphen(self):
        assert to_yahoo_symbol("BTC_USD") == "BTC-USD"
        assert to_yahoo_symbol("btc_usd") == "BTC-USD"

    def test_strip_whitespace(self):
        assert to_yahoo_symbol("  AAPL  ") == "AAPL"

    def test_already_normalized(self):
        assert to_yahoo_symbol("AAPL") == "AAPL"
        assert to_yahoo_symbol("BTC-USD") == "BTC-USD"


class TestBatchConversions:
    """Tests for batch conversion functions."""

    def test_to_db_symbols(self):
        result = to_db_symbols(["aapl", "BTC-USD", "  MSFT  "])
        assert result == ["AAPL", "BTC_USD", "MSFT"]

    def test_to_yahoo_symbols(self):
        result = to_yahoo_symbols(["aapl", "BTC_USD", "  MSFT  "])
        assert result == ["AAPL", "BTC-USD", "MSFT"]

    def test_empty_list(self):
        assert to_db_symbols([]) == []
        assert to_yahoo_symbols([]) == []


class TestNormalizeSymbol:
    """Tests for normalize_symbol function."""

    def test_uppercase_and_trim(self):
        assert normalize_symbol("aapl") == "AAPL"
        assert normalize_symbol("  msft  ") == "MSFT"

    def test_preserves_separators(self):
        assert normalize_symbol("btc-usd") == "BTC-USD"
        assert normalize_symbol("btc_usd") == "BTC_USD"


class TestIsValidSymbol:
    """Tests for is_valid_symbol function."""

    def test_valid_symbols(self):
        assert is_valid_symbol("AAPL") is True
        assert is_valid_symbol("BTC-USD") is True
        assert is_valid_symbol("BRK.B") is True
        assert is_valid_symbol("A") is True
        assert is_valid_symbol("GOOGL") is True

    def test_invalid_symbols(self):
        assert is_valid_symbol("") is False
        assert is_valid_symbol("   ") is False
        assert is_valid_symbol(None) is False

    def test_too_long(self):
        assert is_valid_symbol("A" * 21) is False
        assert is_valid_symbol("A" * 20) is True

    def test_invalid_characters(self):
        assert is_valid_symbol("AAP!L") is False
        assert is_valid_symbol("AAP L") is False
        assert is_valid_symbol("AAP@L") is False


class TestParseSymbolList:
    """Tests for parse_symbol_list function."""

    def test_comma_separated(self):
        result = parse_symbol_list("AAPL,MSFT,GOOGL")
        assert result == ["AAPL", "MSFT", "GOOGL"]

    def test_with_whitespace(self):
        result = parse_symbol_list("AAPL, MSFT , GOOGL")
        assert result == ["AAPL", "MSFT", "GOOGL"]

    def test_empty_string(self):
        assert parse_symbol_list("") == []
        assert parse_symbol_list(None) == []

    def test_custom_delimiter(self):
        result = parse_symbol_list("AAPL;MSFT;GOOGL", delimiter=";")
        assert result == ["AAPL", "MSFT", "GOOGL"]

    def test_filters_empty_parts(self):
        result = parse_symbol_list("AAPL,,MSFT,")
        assert result == ["AAPL", "MSFT"]
