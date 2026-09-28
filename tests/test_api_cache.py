import unittest
from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient
from app.main import app
from app.core.cache import response_cache
from app.api.schemas import ProviderResult

class TestAPICache(unittest.TestCase):

    def setUp(self):
        self.client = TestClient(app)
        response_cache.clear()

    @patch("app.api.routes.failover_router.route")
    def test_cache_miss_then_hit(self, mock_route):
        mock_route.return_value = ProviderResult(
            content="Mocked response for prompt",
            provider_name="gemini",
            model_name="gemini-3.5-flash",
            prompt_tokens=15,
            completion_tokens=20,
            latency_ms=250.0,
            fallback_triggered=False
        )

        payload = {
            "model": "gemini-3.5-flash",
            "messages": [{"role": "user", "content": "Tell me a fun fact"}],
            "temperature": 0.5
        }

        # 1. First request -> Should MISS cache and invoke router
        res1 = self.client.post("/v1/chat/completions", json=payload)
        self.assertEqual(res1.status_code, 200)
        self.assertEqual(res1.headers.get("X-Gateway-Cache"), "MISS")
        self.assertEqual(res1.headers.get("X-Gateway-Provider-Used"), "gemini")
        data1 = res1.json()
        self.assertEqual(data1["choices"][0]["message"]["content"], "Mocked response for prompt")
        self.assertEqual(mock_route.call_count, 1)

        # 2. Second request -> Should HIT cache and NOT invoke router again
        res2 = self.client.post("/v1/chat/completions", json=payload)
        self.assertEqual(res2.status_code, 200)
        self.assertEqual(res2.headers.get("X-Gateway-Cache"), "HIT")
        self.assertEqual(res2.headers.get("X-Gateway-Provider-Used"), "gemini")
        data2 = res2.json()
        self.assertEqual(data2["choices"][0]["message"]["content"], "Mocked response for prompt")
        # Router should NOT have been called a second time
        self.assertEqual(mock_route.call_count, 1)

    def test_cache_stats_and_clear_endpoints(self):
        # Stats endpoint
        res = self.client.get("/v1/cache/stats")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data["enabled"])
        self.assertIn("entries", data)
        self.assertIn("hits", data)
        self.assertIn("misses", data)

        # Clear endpoint
        clear_res = self.client.post("/v1/cache/clear")
        self.assertEqual(clear_res.status_code, 200)
        self.assertEqual(clear_res.json()["status"], "success")

if __name__ == "__main__":
    unittest.main()
