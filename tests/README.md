# Tests

This folder contains tests for the application.

## Running Tests

```bash
# Install test dependencies
pip install pytest pytest-asyncio httpx

# Run all tests
pytest

# Run with verbose output
pytest -v

# Run specific test file
pytest tests/test_api.py
```

## Test Structure

- `test_api.py` - API endpoint tests
- `test_services.py` - Service layer tests
- `conftest.py` - Test fixtures and configuration
