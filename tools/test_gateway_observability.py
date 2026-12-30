#!/usr/bin/env python3
"""Unit tests for gateway request observability and Prometheus exposition."""
import os, sys, json, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "gateway"))
import omlx_gateway as gw


class ObservabilityTests(unittest.TestCase):
    def test_extract_usage(self):
        u = gw._extract_usage({"usage": {"prompt_tokens": 100, "completion_tokens": 20,
                                             "prompt_tokens_details": {"cached_tokens": 80},
                                             "time_to_first_token": 0.2, "generation_tokens_per_second": 120}})
        self.assertEqual(u["prompt_tokens"], 100); self.assertEqual(u["completion_tokens"], 20)
        self.assertEqual(u["cached_tokens"], 80); self.assertAlmostEqual(u["ttft_seconds"], 0.2)
        self.assertEqual(gw._extract_usage({"foo": 1}), {})

    def test_parse_split_sse_chunks(self):
        buf = ""
        chunks = [
            'data: {"choices":[{"delta":{"content":"hi"}}]}\n\n',
            'data: {"choices":[],"usage":{"prompt_tokens":123,"completion_tokens":7,',
            '"prompt_tokens_details":{"cached_tokens":99},"time_to_first_token":0.3}}\n\ndata: [DONE]\n\n',
        ]
        meta = {}
        for c in chunks:
            buf, found = gw._parse_sse_usage(buf, c); meta.update(found)
        self.assertEqual(meta["prompt_tokens"], 123); self.assertEqual(meta["completion_tokens"], 7); self.assertEqual(meta["cached_tokens"], 99)

    def test_totals_and_prometheus(self):
        obs = gw.Observability()
        obs.record({"model": "brain", "priority": "foreground", "outcome": "ok", "wall_seconds": 1.0, "queue_seconds": 0.0,
                    "prompt_tokens": 200, "completion_tokens": 30, "cached_tokens": 150, "ttft_seconds": 0.25})
        obs.record({"model": "brain", "priority": "background", "outcome": "error", "wall_seconds": 0.1, "queue_seconds": 0.2})
        t = obs.snapshot()["totals"]
        self.assertEqual((t["requests"], t["ok"], t["failed"]), (2, 1, 1))
        self.assertEqual(t["by_model"]["brain"]["cached_tokens"], 150)
        text = obs.render_prometheus()
        self.assertIn('omlx_gateway_requests_total{model="brain",outcome="ok"} 1', text)
        self.assertIn('omlx_gateway_tokens_total{model="brain",kind="cached_tokens"} 150', text)
        self.assertIn('omlx_gateway_cache_hit_ratio{model="brain"} 0.750000', text)
        self.assertIn('omlx_gateway_queue_seconds_sum{priority="background"} 0.200000', text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
