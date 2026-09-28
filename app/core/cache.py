import hashlib
import json
import time
import logging
from typing import Optional, Dict, Any
from collections import OrderedDict
from app.api.schemas import ChatCompletionRequest, ProviderResult
from app.config import settings

logger = logging.getLogger("llm_gateway.cache")

class CacheEntry:
    """Represents a cached completion result with an expiration timestamp."""
    def __init__(self, result: ProviderResult, expires_at: float):
        self.result = result
        self.expires_at = expires_at
        self.created_at = time.time()

class ResponseCache:
    """
    High-performance in-memory LRU cache with TTL support
    for OpenAI ChatCompletion requests.
    """

    def __init__(self, max_entries: int = 1000, default_ttl: int = 3600):
        self.max_entries = max_entries
        self.default_ttl = default_ttl
        self._cache: OrderedDict[str, CacheEntry] = OrderedDict()
        self._hits = 0
        self._misses = 0

    @staticmethod
    def compute_key(request: ChatCompletionRequest) -> str:
        """
        Computes a deterministic SHA-256 hash for the request payload
        based on model, messages, temperature, and max_tokens.
        """
        payload_repr = {
            "model": request.model or "auto",
            "messages": [{"role": m.role, "content": m.content} for m in request.messages],
            "temperature": request.temperature,
            "max_tokens": request.max_tokens,
        }
        serialized = json.dumps(payload_repr, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(serialized.encode("utf-8")).hexdigest()

    def get(self, key: str) -> Optional[ProviderResult]:
        """Retrieves a cached result if present and not expired."""
        if key not in self._cache:
            self._misses += 1
            return None

        entry = self._cache[key]
        now = time.time()

        # Check expiration
        if entry.expires_at <= now:
            logger.debug(f"Cache key {key} expired; removing.")
            del self._cache[key]
            self._misses += 1
            return None

        # Move to end to maintain LRU ordering
        self._cache.move_to_end(key)
        self._hits += 1
        logger.info(f"Cache HIT for key {key[:12]}...")

        # Return a copy with fresh latency indication
        cached_result = entry.result.model_copy()
        return cached_result

    def set(self, key: str, result: ProviderResult, ttl: Optional[int] = None) -> None:
        """Stores a result in the cache with LRU eviction and TTL."""
        now = time.time()
        ttl_seconds = ttl if ttl is not None else self.default_ttl
        expires_at = now + ttl_seconds

        # Evict expired keys first if reaching capacity
        if len(self._cache) >= self.max_entries and key not in self._cache:
            expired_keys = [k for k, v in self._cache.items() if v.expires_at <= now]
            for exp_k in expired_keys:
                del self._cache[exp_k]

            # If still at capacity, evict least recently used (first item)
            if len(self._cache) >= self.max_entries:
                evicted_key, _ = self._cache.popitem(last=False)
                logger.debug(f"Evicted LRU cache key: {evicted_key[:12]}...")

        self._cache[key] = CacheEntry(result=result.model_copy(), expires_at=expires_at)
        self._cache.move_to_end(key)
        logger.debug(f"Cached response for key {key[:12]} (TTL: {ttl_seconds}s)")

    def clear(self) -> None:
        """Clears all entries from the cache."""
        self._cache.clear()
        self._hits = 0
        self._misses = 0
        logger.info("Response cache cleared.")

    def stats(self) -> Dict[str, Any]:
        """Returns statistics about the cache."""
        total_lookups = self._hits + self._misses
        hit_ratio = round((self._hits / total_lookups) * 100, 2) if total_lookups > 0 else 0.0
        return {
            "entries": len(self._cache),
            "max_entries": self.max_entries,
            "hits": self._hits,
            "misses": self._misses,
            "hit_ratio_percent": hit_ratio,
        }

# Global cache instance initialized from settings
response_cache = ResponseCache(
    max_entries=settings.CACHE_MAX_ENTRIES,
    default_ttl=settings.CACHE_TTL_SECONDS
)
