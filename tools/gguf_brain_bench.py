#!/usr/bin/env python3
"""Prefill/TTFT A/B probe for a Brain model exposed by local oMLX (:8000).

Measures:
  1. first tiny request (current model load time, if it had to load)
  2. uncached full DSH 18.3K prompt (unique cache-buster at the start) -> cold prefill
  3. same prompt again -> warm prefix hit
Records usage.prompt_tokens/cached_tokens/time_to_first_token/generation speed.

Usage: .venv/bin/python tools/gguf_brain_bench.py --label qad --model <omlx-model-id>
"""
from __future__ import annotations

import argparse
import copy
import json
import os
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.environ.get("OMLX_DIRECT_URL", "http://127.0.0.1:8000").rstrip("/")


def post(path, payload, timeout=240):
    body = json.dumps(payload, ensure_ascii=False).encode()
    req = urllib.request.Request(BASE + path, data=body, headers={"Content-Type": "application/json"}, method="POST")
    t = time.monotonic()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            obj = json.loads(r.read().decode()); dt = time.monotonic() - t
        u = obj.get("usage", {})
        return {"ok": True, "http": 200, "client_wall_s": round(dt, 3), "model": obj.get("model"),
                "usage": u, "content": obj.get("choices", [{}])[0].get("message", {}).get("content", "")[:200]}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "client_wall_s": round(time.monotonic() - t, 3), "error": str(e)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--out", default="")
    args = ap.parse_args()
    warm = json.load(open(os.path.join(ROOT, "logs", "warm_brain_payload.json"), encoding="utf-8"))
    result = {"label": args.label, "model_id": args.model, "at": time.strftime("%Y-%m-%d %H:%M:%S")}
    # 1. tiny request just to load model if needed
    tiny = {"model": args.model, "messages": [{"role": "user", "content": "Reply exactly: LOAD_OK"}], "max_tokens": 1, "temperature": 0, "reasoning_effort": "none", "stream": False}
    result["load_probe"] = post("/v1/chat/completions", tiny, timeout=240)
    # 2. cold full prompt with unique prefix buster; no previous prefix can match
    cold = copy.deepcopy(warm); cold["model"] = args.model; cold["max_tokens"] = 8; cold["temperature"] = 0; cold["reasoning_effort"] = "none"; cold["stream"] = False
    nonce = f"[PREFILL_BENCH {args.label} {time.time_ns()}] "
    cold["messages"][0]["content"] = nonce + cold["messages"][0]["content"]
    result["cold"] = post("/v1/chat/completions", cold, timeout=300)
    # 3. same prompt again -> should hit new prefix cache
    result["warm"] = post("/v1/chat/completions", cold, timeout=120)
    out = args.out or os.path.join(ROOT, "logs", f"gguf_brain_bench_{args.label}.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    for k in ("load_probe", "cold", "warm"):
        x = result[k]; u = x.get("usage", {})
        print(k, "ok=", x.get("ok"), "wall=", x.get("client_wall_s"), "prompt=", u.get("prompt_tokens"), "cached=", (u.get("prompt_tokens_details") or {}).get("cached_tokens"), "ttft=", u.get("time_to_first_token"), "gen_tps=", u.get("generation_tokens_per_second"), "load=", u.get("model_load_duration"), x.get("error", "")[:120])
    print("wrote", out)


if __name__ == "__main__":
    main()
