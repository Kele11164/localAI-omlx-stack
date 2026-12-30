# Gateway observability (P1)

Gateway :8010 now exposes three read-only views. No dependencies needed.

| URL | Format | Use |
|---|---|---|
| `/__gateway/status` | JSON | Full scheduler snapshot + `observability.totals` + last 200 request records (`observability.recent`) |
| `/__gateway/metrics` | Prometheus text 0.0.4 | Scrape `omlx_gateway_*` counters/summaries; includes per-model/priority counters, queue & wall time sums, prompt/completion/cached tokens, cache-hit ratio, TTFT sums, active requests, background caps |
| `/__gateway/dashboard` | HTML | Self-contained live page (auto refresh 2s): model, active requests, caps, totals, average TTFT/wall, recent request table with queue, cache, tokens, tok/s and auto-reasoning |

Examples:

```bash
curl -s http://127.0.0.1:8010/__gateway/status | python3 -m json.tool
curl -s http://127.0.0.1:8010/__gateway/metrics | grep omlx_gateway_
open http://127.0.0.1:8010/__gateway/dashboard
```

Per-request record fields: `ts, request_id, model, priority, stream, outcome, http_status, queue_seconds, wall_seconds, prompt_tokens, completion_tokens, cached_tokens, cache_hit_pct, ttft_seconds, generation_tps, auto_reasoning, context_trimmed`.

**Streaming note:** oMLX/OpenAI only sends token usage on SSE when the client includes `stream_options: {"include_usage": true}` (DSH's pi-ai does; our live test confirmed `usage` parsed from the final stream chunk). Without it, gateway still records wall time/priority/outcome but token fields stay null for that stream. Non-stream requests always parse `usage`.

**In-memory:** observations reset on gateway restart; counters are process-local and not meant as billing records. Recent ring is configurable with `OMLX_GATEWAY_RECENT_LOG` (default 200).
