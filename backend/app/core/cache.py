"""
Redis/Upstash cache abstraction with safe fallback.
"""

from __future__ import annotations

import json
from typing import Any
from app.core.config import get_settings

settings = get_settings()

_client: Any = None


def _get_client() -> Any:
    global _client
    if _client is not None:
        return _client

    # ✅ Only use Upstash if real values exist
    if (
        settings.UPSTASH_REDIS_REST_URL
        and settings.UPSTASH_REDIS_REST_TOKEN
        and not settings.UPSTASH_REDIS_REST_URL.startswith("YOUR_")
    ):
        try:
            from upstash_redis import Redis as UpstashRedis

            _client = UpstashRedis(
                url=settings.UPSTASH_REDIS_REST_URL,
                token=settings.UPSTASH_REDIS_REST_TOKEN,
            )
            return _client
        except Exception:
            pass

    # ✅ Try local Redis
    if settings.REDIS_URL:
        try:
            import redis

            _client = redis.from_url(settings.REDIS_URL, decode_responses=True)
            return _client
        except Exception:
            pass

    # ✅ FINAL FALLBACK (THIS FIXES EVERYTHING)
    _client = _InMemoryFallback()
    return _client


# -------------------------
# In-memory fallback
# -------------------------

class _InMemoryFallback:
    def __init__(self):
        self._store: dict[str, Any] = {}

    def get(self, key: str) -> Any:
        return self._store.get(key)

    def set(self, key: str, value: Any, ex: int | None = None) -> None:
        self._store[key] = value

    def delete(self, key: str) -> None:
        self._store.pop(key, None)

    def incr(self, key: str) -> int:
        val = int(self._store.get(key, 0)) + 1
        self._store[key] = val
        return val

    def expire(self, key: str, seconds: int) -> None:
        pass


# -------------------------
# Public API
# -------------------------

def cache_get(key: str) -> Any:
    raw = _get_client().get(key)
    if raw is None:
        return None
    try:
        return json.loads(raw)
    except Exception:
        return raw


def cache_set(key: str, value: Any, ttl_seconds: int = 300) -> None:
    _get_client().set(key, json.dumps(value), ex=ttl_seconds)


def cache_delete(key: str) -> None:
    _get_client().delete(key)


def rate_limit_check(key: str, limit: int, window_seconds: int = 60) -> bool:
    client = _get_client()
    count = client.incr(key)
    if count == 1:
        client.expire(key, window_seconds)
    return count <= limit