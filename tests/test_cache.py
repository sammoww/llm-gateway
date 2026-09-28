import unittest
import time
from app.api.schemas import ChatCompletionRequest, ChatMessage, ProviderResult
from app.core.cache import ResponseCache

class TestResponseCache(unittest.TestCase):

    def test_cache_compute_key_determinism(self):
        req1 = ChatCompletionRequest(
            model="auto",
            messages=[
                ChatMessage(role="user", content="Hello world"),
                ChatMessage(role="assistant", content="Hi there!")
            ],
            temperature=0.7
        )
        req2 = ChatCompletionRequest(
            model="auto",
            messages=[
                ChatMessage(role="user", content="Hello world"),
                ChatMessage(role="assistant", content="Hi there!")
            ],
            temperature=0.7
        )
        req3 = ChatCompletionRequest(
            model="auto",
            messages=[
                ChatMessage(role="user", content="Different message")
            ],
            temperature=0.7
        )

        key1 = ResponseCache.compute_key(req1)
        key2 = ResponseCache.compute_key(req2)
        key3 = ResponseCache.compute_key(req3)

        self.assertEqual(key1, key2)
        self.assertNotEqual(key1, key3)

    def test_cache_hit_and_miss(self):
        cache = ResponseCache(max_entries=10, default_ttl=60)
        key = "test-key-1"

        result = ProviderResult(
            content="Cached output",
            provider_name="gemini",
            model_name="gemini-3.5-flash",
            prompt_tokens=10,
            completion_tokens=5,
            latency_ms=120.0
        )

        # Initially Miss
        self.assertIsNone(cache.get(key))
        self.assertEqual(cache.stats()["misses"], 1)
        self.assertEqual(cache.stats()["hits"], 0)

        # Store
        cache.set(key, result)
        self.assertEqual(cache.stats()["entries"], 1)

        # Now Hit
        cached = cache.get(key)
        self.assertIsNotNone(cached)
        self.assertEqual(cached.content, "Cached output")
        self.assertEqual(cached.provider_name, "gemini")
        self.assertEqual(cache.stats()["hits"], 1)

    def test_cache_ttl_expiration(self):
        cache = ResponseCache(max_entries=10, default_ttl=1)
        key = "test-key-ttl"
        result = ProviderResult(
            content="Expiring output",
            provider_name="groq",
            model_name="llama-3.1-8b-instant"
        )

        cache.set(key, result, ttl=1)
        self.assertIsNotNone(cache.get(key))

        # Wait for TTL to pass
        time.sleep(1.1)
        self.assertIsNone(cache.get(key))

    def test_cache_lru_eviction(self):
        cache = ResponseCache(max_entries=2, default_ttl=60)
        res = ProviderResult(content="test", provider_name="p", model_name="m")

        cache.set("k1", res)
        cache.set("k2", res)

        # Access k1 to make k2 the least recently used
        _ = cache.get("k1")

        # Add k3, which should evict k2
        cache.set("k3", res)

        self.assertIsNotNone(cache.get("k1"))
        self.assertIsNone(cache.get("k2"))
        self.assertIsNotNone(cache.get("k3"))

if __name__ == "__main__":
    unittest.main()
