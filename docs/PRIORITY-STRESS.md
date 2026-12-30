# Gateway priority queue · live stress test

Date: 2026-12-30 · script: `tools/priority_stress.py` · gateway caps: brain 8 / soldier 64

## What was tested

**Scenario A — same-model reservation.** Start `B` long background Soldier requests (priority=background, `max_tokens` 192–256), wait until the gateway shows exactly `B` active Soldier requests. Submit one extra background request (should wait because the background cap is full), then submit a short foreground request `Reply exactly: FOREGROUND_OK`. Record response headers (`x-omlx-queue-ms`) and wall time.

**Scenario B — cross-model drain.** Saturate Soldier with background work, then send one foreground Brain request. Running background streams are allowed to finish (the gateway is intentionally non-preemptive); measure header queue time and total wall time including the model swap.

Every run: 100% of requests succeeded (HTTP 200). No request was cancelled or aborted.

## Measured results

| Soldier background cap | same-model foreground, warm round | foreground admission queue | extra background wait | cross-model foreground admission queue | cross-model foreground total wall |
|---:|---:|---:|---:|---:|---:|
| 32 (old default, half of 64) | 10.56–19.98 s | 0 ms | 2.5–14.1 s | **17.56 s** | **31.44 s** |
| 8 | 5.53 s | 0 ms | 1.47–13.24 s | 4.63 s | 18.51 s |
| **2 (new default)** | **0.08 s** | **0 ms** | **1.35–12.37 s** | **1.26 s** | 14.26 s |

Notes:
- The first round immediately after a model swap includes the One-time load/switch; e.g. the cap-2 first round was 10.76 s while the following warm round was **0.08 s**. Warm same-model numbers are the meaningful interactive figure.
- `extra background wait` is measured from headers of the extra request submitted after saturation: it waited (1.35–12.37 s at cap 2) while the foreground request was admitted immediately with queue 0 ms. This verifies priority ordering and headroom reservation.
- Cross-model foreground `queue` waits only for active Soldier background streams to drain (1.26 s at cap 2), then the rest is unavoidable model swap/load time (total 14.26 s after an idle Soldier→Brain switch in this run).
- Priority here is **admission priority + reserved headroom**, not GPU preemption. Under cap 32 the foreground request entered instantly but shared the GPU with 32 generation jobs and still took 10–20 s. Lowering the background default to **2** for both models is what actually restored interactive latency.

Raw evidence:
- `logs/priority_stress_cap32.log` (32 background, 2 same-model rounds + cross-model)
- `logs/priority_stress_cap8.log` (8 background)
- `logs/priority_stress_cap2.log` (2 background, first experiment)
- `logs/priority_stress_final.log` + `logs/priority_stress.json` (final config after restart, default caps brain 2 / soldier 2)

## Decision

- Default background caps changed to **brain 2 / soldier 2** (`OMLX_BRAIN_BACKGROUND_CAP`, `OMLX_SOLDIER_BACKGROUND_CAP` in `start-omlx.sh` and `env.sh`).
- Normal and foreground traffic may still use the full caps (brain 8 / soldier 64). Only requests tagged `X-OMLX-Client: eval` or `X-OMLX-Priority: background` are constrained by the background cap.
- For large offline evaluations, requests can explicitly opt back to `normal`/`foreground` (e.g. concurrency benchmark already uses normal) at the cost of interactive latency. Use background (default for eval) when someone is also chatting.
- Re-run: `.venv/bin/python tools/priority_stress.py --rounds 2 --bg 2 --bg-max-tokens 192` (requires the default cap=2; wait for model warm between scenarios to separate queueing from model load).
