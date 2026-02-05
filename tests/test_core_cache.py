"""
Tests for app.core.cache module.
"""

import pytest
import time
import threading
from datetime import datetime, timedelta
from unittest.mock import MagicMock, patch

from app.core.cache import (
    CacheEntry,
    InMemoryCache,
    CacheManager,
)


class TestCacheEntry:
    """Tests for CacheEntry dataclass."""

    def test_creation(self):
        expires = datetime.utcnow() + timedelta(seconds=300)
        entry = CacheEntry(value="test", expires_at=expires)

        assert entry.value == "test"
        assert entry.expires_at == expires
        assert entry.created_at is not None

    def test_is_expired_false(self):
        expires = datetime.utcnow() + timedelta(seconds=300)
        entry = CacheEntry(value="test", expires_at=expires)

        assert entry.is_expired is False

    def test_is_expired_true(self):
        expires = datetime.utcnow() - timedelta(seconds=1)
        entry = CacheEntry(value="test", expires_at=expires)

        assert entry.is_expired is True


class TestInMemoryCache:
    """Tests for InMemoryCache backend."""

    @pytest.fixture
    def cache(self):
        return InMemoryCache(max_size=100)

    def test_set_and_get(self, cache):
        cache.set("key1", "value1", ttl_seconds=300)
        result = cache.get("key1")
        assert result == "value1"

    def test_get_nonexistent_key(self, cache):
        result = cache.get("nonexistent")
        assert result is None

    def test_get_expired_key(self, cache):
        cache.set("key1", "value1", ttl_seconds=0)
        time.sleep(0.01)  # Wait for expiration
        result = cache.get("key1")
        assert result is None

    def test_delete_existing_key(self, cache):
        cache.set("key1", "value1", ttl_seconds=300)
        result = cache.delete("key1")
        assert result is True
        assert cache.get("key1") is None

    def test_delete_nonexistent_key(self, cache):
        result = cache.delete("nonexistent")
        assert result is False

    def test_exists_true(self, cache):
        cache.set("key1", "value1", ttl_seconds=300)
        assert cache.exists("key1") is True

    def test_exists_false(self, cache):
        assert cache.exists("nonexistent") is False

    def test_exists_expired(self, cache):
        cache.set("key1", "value1", ttl_seconds=0)
        time.sleep(0.01)
        assert cache.exists("key1") is False

    def test_clear(self, cache):
        cache.set("key1", "value1", ttl_seconds=300)
        cache.set("key2", "value2", ttl_seconds=300)

        result = cache.clear()
        assert result is True
        assert cache.get("key1") is None
        assert cache.get("key2") is None

    def test_get_stats(self, cache):
        cache.set("key1", "value1", ttl_seconds=300)
        cache.get("key1")  # Hit
        cache.get("key2")  # Miss

        stats = cache.get_stats()
        assert stats["backend"] == "in_memory"
        assert stats["size"] == 1
        assert stats["max_size"] == 100
        assert stats["hits"] == 1
        assert stats["misses"] == 1

    def test_evict_expired(self, cache):
        cache.set("key1", "value1", ttl_seconds=0)
        cache.set("key2", "value2", ttl_seconds=300)
        time.sleep(0.01)

        evicted = cache._evict_expired()
        assert evicted == 1
        assert cache.exists("key2") is True

    def test_evict_oldest_when_max_size_reached(self):
        cache = InMemoryCache(max_size=3)

        cache.set("key1", "value1", ttl_seconds=300)
        cache.set("key2", "value2", ttl_seconds=300)
        cache.set("key3", "value3", ttl_seconds=300)
        cache.set("key4", "value4", ttl_seconds=300)  # Should evict key1

        assert cache.get("key4") is not None
        stats = cache.get_stats()
        assert stats["size"] <= 3

    def test_thread_safety(self, cache):
        """Test that cache is thread-safe."""
        errors = []

        def writer():
            try:
                for i in range(100):
                    cache.set(f"key{i}", f"value{i}", ttl_seconds=300)
            except Exception as e:
                errors.append(e)

        def reader():
            try:
                for i in range(100):
                    cache.get(f"key{i}")
            except Exception as e:
                errors.append(e)

        threads = [
            threading.Thread(target=writer),
            threading.Thread(target=reader),
            threading.Thread(target=writer),
            threading.Thread(target=reader),
        ]

        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert len(errors) == 0

    def test_hit_rate_calculation(self, cache):
        cache.set("key1", "value1", ttl_seconds=300)

        # Generate 3 hits and 2 misses
        cache.get("key1")  # Hit
        cache.get("key1")  # Hit
        cache.get("key1")  # Hit
        cache.get("missing1")  # Miss
        cache.get("missing2")  # Miss

        stats = cache.get_stats()
        assert stats["hits"] == 3
        assert stats["misses"] == 2
        assert "60.00%" in stats["hit_rate"]


class TestCacheManager:
    """Tests for CacheManager high-level interface."""

    @pytest.fixture
    def manager(self):
        backend = InMemoryCache()
        return CacheManager(backend)

    def test_set_and_get_dict(self, manager):
        data = {"name": "test", "value": 123}
        manager.set("key1", data, ttl_seconds=300)
        result = manager.get("key1")

        assert result == data
        assert result["name"] == "test"
        assert result["value"] == 123

    def test_set_and_get_list(self, manager):
        data = [1, 2, 3, "four", {"five": 5}]
        manager.set("key1", data, ttl_seconds=300)
        result = manager.get("key1")

        assert result == data

    def test_set_and_get_string(self, manager):
        manager.set("key1", "simple string", ttl_seconds=300)
        result = manager.get("key1")

        assert result == "simple string"

    def test_get_nonexistent(self, manager):
        result = manager.get("nonexistent")
        assert result is None

    def test_delete(self, manager):
        manager.set("key1", "value", ttl_seconds=300)
        result = manager.delete("key1")

        assert result is True
        assert manager.get("key1") is None

    def test_get_or_set_cache_miss(self, manager):
        factory_called = [False]

        def factory():
            factory_called[0] = True
            return {"computed": True}

        result = manager.get_or_set("key1", factory, ttl_seconds=300)

        assert factory_called[0] is True
        assert result == {"computed": True}

    def test_get_or_set_cache_hit(self, manager):
        manager.set("key1", {"cached": True}, ttl_seconds=300)
        factory_called = [False]

        def factory():
            factory_called[0] = True
            return {"computed": True}

        result = manager.get_or_set("key1", factory, ttl_seconds=300)

        assert factory_called[0] is False
        assert result == {"cached": True}

    def test_get_stats(self, manager):
        stats = manager.get_stats()
        assert "backend" in stats

    def test_serialization_error_handling(self, manager):
        # Test with non-serializable object
        class NonSerializable:
            pass

        result = manager.set("key1", NonSerializable(), ttl_seconds=300)
        # Should handle the error gracefully (returns False due to serialization error)

    def test_datetime_serialization(self, manager):
        """Test that datetime objects are serialized properly."""
        data = {
            "timestamp": datetime.utcnow(),
            "value": 123
        }
        manager.set("key1", data, ttl_seconds=300)
        result = manager.get("key1")

        # datetime is converted to string by default=str
        assert result is not None
        assert result["value"] == 123


class TestCacheManagerWithDefaultBackend:
    """Tests for CacheManager with default backend."""

    def test_default_backend_is_in_memory(self):
        manager = CacheManager()
        stats = manager.get_stats()
        assert stats["backend"] == "in_memory"

    def test_default_ttl(self):
        manager = CacheManager()
        manager.set("key1", "value")  # Uses default TTL of 300
        assert manager.get("key1") == "value"
