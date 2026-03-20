import time
from typing import Any, Optional


class TTLCache:
    """
    Simple in-memory cache with per-entry TTL (time-to-live).
    Thread-safe enough for single-process async use.
    """

    def __init__(self):
        self._store: dict[str, tuple[Any, float]] = {}

    def get(self, key: str) -> Optional[Any]:
        if key not in self._store:
            return None
        value, expires_at = self._store[key]
        if time.time() > expires_at:
            del self._store[key]
            return None
        return value

    def set(self, key: str, value: Any, ttl_seconds: int) -> None:
        self._store[key] = (value, time.time() + ttl_seconds)

    def invalidate(self, key: str) -> None:
        self._store.pop(key, None)

    def clear(self) -> None:
        self._store.clear()

    def stats(self) -> dict:
        now = time.time()
        active = sum(1 for _, (_, exp) in self._store.items() if exp > now)
        expired = len(self._store) - active
        return {"active_entries": active, "expired_entries": expired}


# TTL constants — tuned per data type
TTL_QUOTE = 60            # 1 minute  — prices move fast
TTL_FUNDAMENTALS = 3600   # 1 hour    — changes quarterly
TTL_NEWS = 900            # 15 minutes — fresh but not real-time
TTL_PEERS = 120           # 2 minutes  — composite of quotes


# Single shared cache instance used across all tools
cache = TTLCache()