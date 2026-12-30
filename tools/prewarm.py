#!/usr/bin/env python3
"""Warm both DSH prompt prefixes after an oMLX startup.

The payloads in logs/ were reconstructed from the DSH desktop session logs
and reproduce the real DSH token counts exactly (18,298 brain / 18,315
soldier).  Sequence: brain -> soldier -> brain leaves the default brain
resident AND both models' in-memory prefix caches hot.  Soldier's prefix is
saved to its persistent cache when the gateway switches back to brain.
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GATEWAY = os.environ.get("OMLX_GATEWAY_URL", "http://127.0.0.1:8010").rstrip("/")
SEQUENCE = [
    ("brain", "warm_brain_payload.json"),
    ("soldier", "warm_soldier_payload.json"),
    ("brain", "warm_brain_payload.json"),
]


def log(msg: str) -> None:
    print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] [prewarm] {msg}", flush=True)


def wait_gateway(seconds: int = 180) -> bool:
    deadline = time.time() + seconds
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(GATEWAY + "/health", timeout=3) as resp:
                if resp.status == 200:
                    return True
        except Exception:
            pass
        time.sleep(1)
    return False


def send(name: str, filename: str, timeout: int = 420, attempts: int = 1) -> bool:
    path = os.path.join(ROOT, "logs", filename)
    with open(path, "rb") as f:
        body = f.read()
    req = urllib.request.Request(
        GATEWAY + "/v1/chat/completions",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    started = time.monotonic()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except Exception as exc:  # noqa: BLE001
        log(f"{name} FAILED after {time.monotonic() - started:.1f}s: {exc}")
        return False
    elapsed = time.monotonic() - started
    usage = data.get("usage", {})
    cached = usage.get("prompt_tokens_details", {}).get("cached_tokens") or 0
    prompt = usage.get("prompt_tokens") or 0
    ratio = cached / prompt if prompt else 0.0
    log(
        f"{name} warm OK in {elapsed:.2f}s prompt={prompt} cached={cached} ({ratio*100:.1f}%) "
        f"load={usage.get('model_load_duration')} ttft={usage.get('time_to_first_token')} "
        f"gen_tok/s={usage.get('generation_tokens_per_second')}"
    )
    min_ratio = float(os.environ.get("PREWARM_MIN_CACHE_RATIO", "0.75"))
    if ratio < min_ratio and attempts == 1:
        log(f"{name} cache-hit {ratio*100:.1f}% below {min_ratio*100:.0f}%: payload may be stale or cache cold; retrying once")
        time.sleep(1.0)
        again = send(name, filename, timeout, attempts=2)
        if again:
            return True
    if ratio < min_ratio:
        log(f"{name} WARNING: cache-hit stayed at {ratio*100:.1f}% (HTTP request still warmed in-memory); run tools/refresh_warm_payloads.py if DSH changed")
    return True


def main() -> int:
    if not wait_gateway():
        log("gateway did not become ready before timeout")
        return 1
    # Give oMLX discovery/model scan a moment to settle after health returns.
    time.sleep(2)
    failures = 0
    for name, filename in SEQUENCE:
        if not send(name, filename):
            failures += 1
    if failures:
        log(f"finished with {failures} failed warm requests")
        return 1
    log("done: both prefixes warm, brain resident")
    return 0


if __name__ == "__main__":
    sys.exit(main())
