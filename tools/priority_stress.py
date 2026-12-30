#!/usr/bin/env python3
"""Live stress test for the gateway's foreground/background priority scheduler.

Scenario A (same model): saturate the background cap with long Soldier
generations; send one more background request (must wait) and one foreground
request (should use reserved headroom, queue=0 and finish while the extra
background request still waits). Repeat for several rounds.

Scenario B (cross model): saturate Soldier with background work then issue a
foreground Brain request. Active background streams are allowed to finish
(non-preemptive fair gateway); we measure how long foreground waits for the
drain + model switch.

Writes logs/priority_stress.json and prints a concise table.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import statistics
import time

import httpx

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.environ.get("OMLX_GATEWAY_URL", "http://127.0.0.1:8010").rstrip("/")
LOG = os.path.join(ROOT, "logs", "priority_stress.json")
MODEL_KEYS = {"soldier": "Qwen4-35B-A3B-abliterated-UD-Q4_K_M", "brain": "Muse-Glimmer-1.5-30B-Abliterated-QAD-INT4-Vision-MLX"}


async def ask(client, model, prompt, max_tokens, priority, timeout=180):
    headers = {"X-OMLX-Client": "stress", "X-OMLX-Priority": priority}
    started = time.monotonic()
    try:
        r = await client.post(BASE + "/v1/chat/completions", headers=headers, timeout=timeout, json={
            "model": model, "messages": [{"role": "user", "content": prompt}], "max_tokens": max_tokens,
            "temperature": 0, "reasoning_effort": "none", "stream": False,
        })
        wall = time.monotonic() - started
        try:
            body = r.json()
            text = body.get("choices", [{}])[0].get("message", {}).get("content", "")
        except Exception:
            text = r.text[:200]
        return {"ok": r.status_code == 200, "status": r.status_code, "wall": wall,
                "queue_ms": float(r.headers.get("x-omlx-queue-ms", "nan")), "priority": r.headers.get("x-omlx-priority"),
                "auto": r.headers.get("x-omlx-auto-reasoning"), "text": text[:120]}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "wall": time.monotonic() - started, "error": repr(e), "queue_ms": float("nan"), "priority": priority, "text": ""}


async def status(client):
    r = await client.get(BASE + "/__gateway/status", timeout=10)
    return r.json()


async def wait_active(client, model_key, minimum, timeout=15):
    deadline = time.monotonic() + timeout
    last = None
    while time.monotonic() < deadline:
        st = await status(client)
        last = st["active"].get(MODEL_KEYS.get(model_key, model_key), 0)
        if last >= minimum:
            return last
        await asyncio.sleep(0.1)
    return last


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rounds", type=int, default=3)
    ap.add_argument("--bg", type=int, default=32)
    ap.add_argument("--bg-max-tokens", type=int, default=96)
    ap.add_argument("--no-cross", action="store_true")
    args = ap.parse_args()
    out = {"started_at": time.strftime("%Y-%m-%d %H:%M:%S"), "settings": vars(args), "same_model_rounds": [], "cross_model": None}
    limits = httpx.Limits(max_connections=120, max_keepalive_connections=80)
    async with httpx.AsyncClient(limits=limits, timeout=240) as client:
        for rnd in range(1, args.rounds + 1):
            print(f"== same-model round {rnd}: starting {args.bg} background requests", flush=True)
            bg = [asyncio.create_task(ask(client, "soldier", "Write an extremely detailed 200-word essay about ocean waves, tides and marine currents. Use full sentences.", args.bg_max_tokens, "background")) for _ in range(args.bg)]
            active = await wait_active(client, "soldier", args.bg, 25)
            st0 = await status(client)
            print(f"   active={active} waiting={len(st0['waiting'])}", flush=True)
            extra = asyncio.create_task(ask(client, "soldier", "Write an extremely detailed 200-word essay about mountain geology. Use full sentences.", args.bg_max_tokens, "background"))
            await asyncio.sleep(0.35)
            st1 = await status(client)
            fg = asyncio.create_task(ask(client, "soldier", "Reply exactly: FOREGROUND_OK", 24, "foreground"))
            fg_result = await asyncio.wait_for(fg, 120)
            extra_done_when_fg_done = extra.done()
            st2 = await status(client)
            all_results = await asyncio.gather(extra, *bg, return_exceptions=True)
            extra_result = all_results[0]
            bg_results = all_results[1:]
            rec = {"round": rnd, "active_at_saturation": active, "waiting_after_extra_submit": st1.get("waiting_detail", []),
                   "foreground": fg_result, "extra_background": extra_result,
                   "extra_done_when_foreground_done": extra_done_when_fg_done,
                   "background_ok": sum(1 for r in bg_results if isinstance(r, dict) and r.get("ok")),
                   "background_n": len(bg_results),
                   "background_wall_max": round(max([r.get("wall", 0) for r in bg_results if isinstance(r, dict)] or [0]), 3),
                   "stats_after": st2.get("stats", {})}
            out["same_model_rounds"].append(rec)
            print(f"   foreground: ok={fg_result['ok']} wall={fg_result['wall']:.2f}s queue={fg_result['queue_ms']:.0f}ms text={fg_result.get('text')!r}", flush=True)
            print(f"   extra background: done_before_fg_finished={extra_done_when_fg_done} wall={extra_result.get('wall',0):.2f}s queue={extra_result.get('queue_ms',0):.0f}ms; bg ok={rec['background_ok']}/{rec['background_n']}", flush=True)
            await asyncio.sleep(0.5)

        if not args.no_cross:
            print("== cross-model: Soldier background saturation then foreground Brain", flush=True)
            bg = [asyncio.create_task(ask(client, "soldier", "Write an extremely detailed 200-word essay about forests and their ecology. Use full sentences.", 96, "background")) for _ in range(args.bg)]
            active = await wait_active(client, "soldier", args.bg, 25)
            st1 = await status(client)
            fg = await ask(client, "brain", "Reply exactly: BRAIN_FOREGROUND_OK", 64, "foreground", timeout=240)
            st2 = await status(client)
            bg_results = await asyncio.gather(*bg, return_exceptions=True)
            rec = {"active_at_saturation": active, "waiting_before_fg": st1.get("waiting_detail", []), "foreground": fg,
                   "background_ok": sum(1 for r in bg_results if isinstance(r, dict) and r.get("ok")), "background_n": len(bg_results),
                   "background_wall_max": round(max([r.get("wall", 0) for r in bg_results if isinstance(r, dict)] or [0]), 3),
                   "stats_after": st2.get("stats", {})}
            out["cross_model"] = rec
            print(f"   brain foreground: ok={fg['ok']} wall={fg['wall']:.2f}s queue={fg['queue_ms']:.0f}ms text={fg.get('text')!r}; bg ok={rec['background_ok']}/{rec['background_n']}", flush=True)
    with open(LOG, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("wrote", LOG)


if __name__ == "__main__":
    asyncio.run(main())
