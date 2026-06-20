import sys
import threading
import unittest
from pathlib import Path
from typing import Dict, List, Optional


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools import benchmark  # noqa: E402


class BenchmarkRateLimitBypassTest(unittest.TestCase):
    def test_default_headers_do_not_bypass_rate_limits(self) -> None:
        self.assertEqual(benchmark.build_request_headers(False), {})

    def test_bypass_headers_use_documented_signal(self) -> None:
        self.assertEqual(
            benchmark.build_request_headers(True),
            {"X-Benchmark-Bypass-Rate-Limit": "true"},
        )

    def test_worker_passes_headers_to_request_layer(self) -> None:
        captured_headers: List[Optional[Dict[str, str]]] = []
        original_make_request = benchmark.make_request

        def fake_make_request(
            url: str,
            method: str = "GET",
            timeout: float = 30.0,
            headers: Optional[Dict[str, str]] = None,
        ) -> tuple[int, float, None]:
            captured_headers.append(headers)
            return 200, 1.0, None

        try:
            benchmark.make_request = fake_make_request
            benchmark.run_worker(
                "http://example.test/health",
                2,
                [],
                threading.Event(),
                1.0,
                headers=benchmark.build_request_headers(True),
            )
        finally:
            benchmark.make_request = original_make_request

        self.assertEqual(
            captured_headers,
            [
                {"X-Benchmark-Bypass-Rate-Limit": "true"},
                {"X-Benchmark-Bypass-Rate-Limit": "true"},
            ],
        )

    def test_bypass_flag_is_available_to_every_mode(self) -> None:
        parser = benchmark.build_parser()

        mode_args = {
            "latency": ["latency", "--requests", "1"],
            "throughput": ["throughput", "--duration", "1"],
            "stress": ["stress", "--max-rps", "1"],
            "soak": ["soak", "--duration", "1"],
            "spike": ["spike", "--duration", "1"],
        }

        for mode, args in mode_args.items():
            with self.subTest(mode=mode):
                parsed = parser.parse_args(
                    ["--endpoint", "http://example.test/health", "--bypass-rate-limit", *args]
                )
                self.assertEqual(parsed.mode, mode)
                self.assertTrue(parsed.bypass_rate_limit)

                parsed_without_flag = parser.parse_args(
                    ["--endpoint", "http://example.test/health", *args]
                )
                self.assertFalse(parsed_without_flag.bypass_rate_limit)


if __name__ == "__main__":
    unittest.main()
