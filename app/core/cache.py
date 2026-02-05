"""
Thread-safe caching module with Redis support.

Provides a unified caching interface that can use either:
- Redis (production, distributed)
- In-memory fallback (development, single instance)
"""

import json
import logging
import threading
from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from typing import Any, Dict, Optional, TypeVar, Generic
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)

T = TypeVar('T')


@dataclass
class CacheEntry(Generic[T]):
    """A cache entry with value and expiration."""
    value: T
    expires_at: datetime
    created_at: datetime = field(default_factory=datetime.utcnow)

    @property
    def is_expired(self) -> bool:
        return datetime.utcnow() > self.expires_at


class CacheBackend(ABC):
    """Abstract cache backend interface."""

    @abstractmethod
    def get(self, key: str) -> Optional[str]:
        """Get a value from cache."""
        pass

    @abstractmethod
    def set(self, key: str, value: str, ttl_seconds: int) -> bool:
        """Set a value in cache with TTL."""
        pass

    @abstractmethod
    def delete(self, key: str) -> bool:
        """Delete a value from cache."""
        pass

    @abstractmethod
    def exists(self, key: str) -> bool:
        """Check if key exists in cache."""
        pass

    @abstractmethod
    def clear(self) -> bool:
        """Clear all cache entries."""
        pass

    @abstractmethod
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        pass


class InMemoryCache(CacheBackend):
    """
    Thread-safe in-memory cache implementation.

    Use this as a fallback when Redis is not available.
    Note: This cache is not distributed and will be lost on restart.
    """

    def __init__(self, max_size: int = 10000):
        self._cache: Dict[str, CacheEntry[str]] = {}
        self._lock = threading.RLock()
        self._max_size = max_size
        self._hits = 0
        self._misses = 0

    def get(self, key: str) -> Optional[str]:
        with self._lock:
            entry = self._cache.get(key)
            if entry is None:
                self._misses += 1
                return None

            if entry.is_expired:
                del self._cache[key]
                self._misses += 1
                return None

            self._hits += 1
            return entry.value

    def set(self, key: str, value: str, ttl_seconds: int) -> bool:
        with self._lock:
            # Evict expired entries if at max size
            if len(self._cache) >= self._max_size:
                self._evict_expired()

            # If still at max, evict oldest entries
            if len(self._cache) >= self._max_size:
                self._evict_oldest(len(self._cache) - self._max_size + 1)

            expires_at = datetime.utcnow() + timedelta(seconds=ttl_seconds)
            self._cache[key] = CacheEntry(value=value, expires_at=expires_at)
            return True

    def delete(self, key: str) -> bool:
        with self._lock:
            if key in self._cache:
                del self._cache[key]
                return True
            return False

    def exists(self, key: str) -> bool:
        with self._lock:
            entry = self._cache.get(key)
            if entry is None:
                return False
            if entry.is_expired:
                del self._cache[key]
                return False
            return True

    def clear(self) -> bool:
        with self._lock:
            self._cache.clear()
            return True

    def get_stats(self) -> Dict[str, Any]:
        with self._lock:
            total_requests = self._hits + self._misses
            hit_rate = (self._hits / total_requests * 100) if total_requests > 0 else 0

            return {
                "backend": "in_memory",
                "size": len(self._cache),
                "max_size": self._max_size,
                "hits": self._hits,
                "misses": self._misses,
                "hit_rate": f"{hit_rate:.2f}%"
            }

    def _evict_expired(self) -> int:
        """Remove all expired entries. Returns count of evicted entries."""
        now = datetime.utcnow()
        expired_keys = [
            key for key, entry in self._cache.items()
            if entry.expires_at <= now
        ]
        for key in expired_keys:
            del self._cache[key]
        return len(expired_keys)

    def _evict_oldest(self, count: int) -> int:
        """Remove the oldest entries. Returns count of evicted entries."""
        if count <= 0:
            return 0

        # Sort by created_at and remove oldest
        sorted_keys = sorted(
            self._cache.keys(),
            key=lambda k: self._cache[k].created_at
        )

        evicted = 0
        for key in sorted_keys[:count]:
            del self._cache[key]
            evicted += 1

        return evicted


class RedisCache(CacheBackend):
    """
    Redis-based cache implementation.

    Provides distributed, thread-safe caching for production use.
    """

    def __init__(
        self,
        host: str = "localhost",
        port: int = 6379,
        db: int = 0,
        password: Optional[str] = None,
        prefix: str = "analytics:"
    ):
        self._prefix = prefix
        self._connected = False
        self._client = None

        try:
            import redis
            self._client = redis.Redis(
                host=host,
                port=port,
                db=db,
                password=password,
                decode_responses=True,
                socket_connect_timeout=5,
                socket_timeout=5
            )
            # Test connection
            self._client.ping()
            self._connected = True
            logger.info(f"Redis cache connected: {host}:{port}")
        except Exception as e:
            logger.warning(f"Redis connection failed: {e}. Cache operations will fail.")
            self._connected = False

    def _key(self, key: str) -> str:
        """Add prefix to key."""
        return f"{self._prefix}{key}"

    def get(self, key: str) -> Optional[str]:
        if not self._connected:
            return None
        try:
            return self._client.get(self._key(key))
        except Exception as e:
            logger.error(f"Redis get error: {e}")
            return None

    def set(self, key: str, value: str, ttl_seconds: int) -> bool:
        if not self._connected:
            return False
        try:
            self._client.setex(self._key(key), ttl_seconds, value)
            return True
        except Exception as e:
            logger.error(f"Redis set error: {e}")
            return False

    def delete(self, key: str) -> bool:
        if not self._connected:
            return False
        try:
            return self._client.delete(self._key(key)) > 0
        except Exception as e:
            logger.error(f"Redis delete error: {e}")
            return False

    def exists(self, key: str) -> bool:
        if not self._connected:
            return False
        try:
            return self._client.exists(self._key(key)) > 0
        except Exception as e:
            logger.error(f"Redis exists error: {e}")
            return False

    def clear(self) -> bool:
        if not self._connected:
            return False
        try:
            keys = self._client.keys(f"{self._prefix}*")
            if keys:
                self._client.delete(*keys)
            return True
        except Exception as e:
            logger.error(f"Redis clear error: {e}")
            return False

    def get_stats(self) -> Dict[str, Any]:
        if not self._connected:
            return {"backend": "redis", "connected": False}

        try:
            info = self._client.info("stats")
            memory = self._client.info("memory")
            keyspace = self._client.info("keyspace")

            return {
                "backend": "redis",
                "connected": True,
                "hits": info.get("keyspace_hits", 0),
                "misses": info.get("keyspace_misses", 0),
                "used_memory": memory.get("used_memory_human", "unknown"),
                "keys": sum(db.get("keys", 0) for db in keyspace.values() if isinstance(db, dict))
            }
        except Exception as e:
            logger.error(f"Redis stats error: {e}")
            return {"backend": "redis", "connected": True, "error": str(e)}


class CacheManager:
    """
    High-level cache manager with automatic serialization.

    Uses Redis if available, falls back to in-memory cache.
    """

    def __init__(self, backend: Optional[CacheBackend] = None):
        self._backend = backend or InMemoryCache()

    def get(self, key: str) -> Optional[Any]:
        """Get a value from cache (auto-deserializes JSON)."""
        raw = self._backend.get(key)
        if raw is None:
            return None
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return raw

    def set(self, key: str, value: Any, ttl_seconds: int = 300) -> bool:
        """Set a value in cache (auto-serializes to JSON)."""
        try:
            serialized = json.dumps(value, default=str)
            return self._backend.set(key, serialized, ttl_seconds)
        except (TypeError, ValueError) as e:
            logger.error(f"Cache serialization error: {e}")
            return False

    def delete(self, key: str) -> bool:
        """Delete a value from cache."""
        return self._backend.delete(key)

    def get_or_set(
        self,
        key: str,
        factory,
        ttl_seconds: int = 300
    ) -> Any:
        """Get from cache or compute and cache the value."""
        cached = self.get(key)
        if cached is not None:
            return cached

        value = factory()
        self.set(key, value, ttl_seconds)
        return value

    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        return self._backend.get_stats()


# Global cache instance (lazy initialization)
_cache_manager: Optional[CacheManager] = None
_cache_lock = threading.Lock()


def get_cache() -> CacheManager:
    """Get the global cache manager instance."""
    global _cache_manager

    if _cache_manager is None:
        with _cache_lock:
            if _cache_manager is None:
                _cache_manager = _create_cache_manager()

    return _cache_manager


def _create_cache_manager() -> CacheManager:
    """Create cache manager with Redis or fallback to in-memory."""
    from app.config import settings

    # Try Redis if configured
    redis_host = getattr(settings, 'REDIS_HOST', None)
    if redis_host:
        redis_port = getattr(settings, 'REDIS_PORT', 6379)
        redis_password = getattr(settings, 'REDIS_PASSWORD', None)

        redis_backend = RedisCache(
            host=redis_host,
            port=redis_port,
            password=redis_password
        )

        if redis_backend._connected:
            logger.info("Using Redis cache backend")
            return CacheManager(redis_backend)

    # Fallback to in-memory
    logger.info("Using in-memory cache backend")
    return CacheManager(InMemoryCache())
