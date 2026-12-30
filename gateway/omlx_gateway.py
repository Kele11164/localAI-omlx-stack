#!/usr/bin/env python3
"""oMLX local gateway: one OpenAI-compatible door for the brain and the soldier.

Why this exists
---------------
The M5 Max has 48 GB.  The brain (Muse-Glimmer QAD-INT4 + assistant draft)
plans about 23.7 GB of Metal memory; the soldier (Qwen4 UD-Q4_K_M + incoai
DFlash2 draft) plans about 28.9 GB.  Only one can be resident at a time.

oMLX's LRU works for requests that arrive one after another.  When two
*different* models are requested at the same time it either admits both over
physical memory (guard off) or refuses the newcomer while the first is busy.
This gateway adds a tiny fair scheduler in front of oMLX:

  * same model: up to its concurrency cap (soldier 64, brain 8) run together;
  * different model: newcomers queue in FIFO order until the active model
    drains, then the model swap happens once and the queue runs in that model;
  * overflow (HTTP 400 context_length_exceeded): requests tagged by DSH
    (X-OMLX-Client: dsh) pass the standard overflow error straight through so
    DSH's own compaction-basic summarises and retries invisibly.  Other
    clients get a context-guard trim of oldest history and one retry.

The gateway never loads a model itself; every byte still comes from oMLX ->
Splash -> DFlash2.
"""

from __future__ import annotations

import asyncio
import copy
import json
import logging
import os
import re
import time
from collections import deque
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, Request, Response
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
from agent_safe import apply_agent_safe, SAFE_MODE, LAB_MODE, agent_safe_enabled

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
LOG = logging.getLogger("omlx-gateway")

UPSTREAM = os.environ.get("OMLX_UPSTREAM", "http://127.0.0.1:8000").rstrip("/")
BRAIN_ID = "Muse-Glimmer-1.5-30B-Abliterated-QAD-INT4-Vision-MLX"
SOLDIER_ID = "Qwen4-35B-A3B-abliterated-UD-Q4_K_M"
BRAIN_ALIASES = {"brain", "muse", "glimmer", "🧠"}
SOLDIER_ALIASES = {"soldier", "qwen4", "🪖"}
AUTO_REASON_ALIASES = {"soldier-auto", "soldier-smart", "smart-soldier", "soldier-reason"}
ALIASES = {
    "brain": BRAIN_ID,
    "soldier": SOLDIER_ID,
    "soldier-auto": SOLDIER_ID,
    BRAIN_ID: BRAIN_ID,
    SOLDIER_ID: SOLDIER_ID,
    BRAIN_ID.lower(): BRAIN_ID,
    SOLDIER_ID.lower(): SOLDIER_ID,
}
CAPS = {
    BRAIN_ID: int(os.environ.get("OMLX_BRAIN_MAX_CONCURRENCY", "8")),
    SOLDIER_ID: int(os.environ.get("OMLX_SOLDIER_MAX_CONCURRENCY", "64")),
}
# Admission priorities: foreground (interactive DSH) > normal (scripts) >
# background (evaluation / batch). Background traffic is capped below the
# model's full capacity so interactive requests always find a free slot.
PRIORITY_LEVELS = {"background": 0, "normal": 1, "foreground": 2}
BACKGROUND_CAPS = {
    BRAIN_ID: max(1, int(os.environ.get("OMLX_BRAIN_BACKGROUND_CAP", "2"))),
    SOLDIER_ID: max(1, int(os.environ.get("OMLX_SOLDIER_BACKGROUND_CAP", "2"))),
}
PRIORITY_AGING_SECONDS = float(os.environ.get("OMLX_PRIORITY_AGING_SECONDS", "60"))
PRIORITY_AGING_MAX = float(os.environ.get("OMLX_PRIORITY_AGING_MAX", "2.5"))
MAX_CONTEXT = int(os.environ.get("OMLX_MAX_CONTEXT", "262144"))
# Conservative character budget used only by the non-DSH context guard.
# English JSON is near 3-4 chars/token and CJK near 1-1.5 chars/token, so
# 200k characters stays below 256K tokens with room for tools.
GUARD_CHARS = int(os.environ.get("OMLX_GUARD_CHARS", "200000"))
UPSTREAM_RETRY_STATUS = {408, 409, 425, 429, 500, 502, 503, 504}


def resolve_model(name: str | None) -> str | None:
    if not name:
        return None
    if name in ALIASES:
        return ALIASES[name]
    low = name.strip().lower()
    if low in ALIASES:
        return ALIASES[low]
    if low in BRAIN_ALIASES:
        return BRAIN_ID
    if low in SOLDIER_ALIASES:
        return SOLDIER_ID
    return None


AUTO_REASON_HARD_PATTERNS = (
    # arithmetic / math / logic puzzles (CN + EN)
    r"计算|求解|证明|推导|数列|概率|排列组合|方程|不等式|找规律|进制|多少小时|多少天|多少钱|总共多少|等于多少|逻辑推理|说谎|谁最矮|谁最高|脑筋急转弯|是否必然|真假",
    r"\b(calculate|compute|solve|prove|derive|equation|inequality|probability|permutation|combinatorics|number sequence|find the pattern|how many|how much|how long|how old|how far|how fast|who is lying|who tells the truth|true or false|logical deduction|deduce|arithmetic)\b",
    # debugging / algorithmic reasoning
    r"为什么|错在哪|报错原因|代码审查|复杂度|算法题|手写推导|逐步推理|一步步",
    r"\b(root cause|stack trace|traceback|debug this|debug why|why does (this|the) .* (fail|error|crash)|why is (this|the) .* (wrong|failing)|time complexity|space complexity|step by step|reason carefully|chain of thought)\b",
    # calendar / date arithmetic
    r"\b(what|which) (is the )?(date|day|weekday|year)\b|\bcalendar\b|几月几|星期几|哪一年|几号",
)


def _message_text(content: object) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(str(p.get("text", "")) for p in content if isinstance(p, dict) and p.get("type") == "text")
    return ""


def last_real_user_text(payload: dict) -> str:
    """Last user message that is not a DSH injected <system-reminder> block."""
    for msg in reversed(payload.get("messages") or []):
        if not isinstance(msg, dict) or msg.get("role") != "user":
            continue
        text = _message_text(msg.get("content")).strip()
        if not text:
            continue
        if text.startswith("<system-reminder>"):
            continue
        return text
    return ""


def needs_reasoning(payload: dict) -> tuple[bool, str]:
    """Opt-in classifier used only by the soldier-auto alias.

    Returns (needs_low_effort, matched_pattern). It is intentionally narrow:
    plain code writing, greetings, format tasks and chat stay at effort=none.
    """
    text = last_real_user_text(payload).lower()
    if not text:
        return False, ""
    for pat in AUTO_REASON_HARD_PATTERNS:
        m = re.search(pat, text, re.I | re.S)
        if m:
            return True, m.group(0)[:40]
    return False, ""


def apply_auto_reasoning(payload: dict, requested_model: object, default_effort: str = "low") -> tuple[dict, bool, str]:
    """For the soldier-auto alias, escalate none/omitted effort on hard prompts."""
    name = requested_model.strip().lower() if isinstance(requested_model, str) else ""
    if name not in AUTO_REASON_ALIASES:
        return payload, False, ""
    current = str(payload.get("reasoning_effort", "") or "").strip().lower()
    if current and current not in ("none", "off", "auto"):
        return payload, False, ""
    hit, matched = needs_reasoning(payload)
    if not hit:
        return payload, False, ""
    new_payload = dict(payload)
    new_payload["reasoning_effort"] = default_effort
    return new_payload, True, matched


def resolve_priority(request: Request, client_tag: str) -> str:
    """Map an explicit header or client identity to background/normal/foreground."""
    raw = request.headers.get("x-omlx-priority", "").strip().lower()
    aliases = {
        "vip": "foreground", "high": "foreground", "interactive": "foreground", "foreground": "foreground", "2": "foreground",
        "normal": "normal", "default": "normal", "1": "normal",
        "low": "background", "batch": "background", "eval": "background", "background": "background", "0": "background",
    }
    if raw in aliases:
        return aliases[raw]
    if client_tag in ("dsh", "dsh-desktop", "interactive"):
        return "foreground"
    if client_tag in ("eval", "benchmark", "batch", "background"):
        return "background"
    return "normal"


class ModelScheduler:
    """Priority-aware admission across models plus per-model concurrency caps.

    * ``foreground`` and ``normal`` requests may use the full per-model cap.
    * ``background`` requests are capped at BACKGROUND_CAPS[model], reserving
      headroom so interactive work never queues behind a saturated batch.
    * Waiting requests are selected by effective priority (base priority plus
      bounded aging credit), ties broken by arrival order. A foreground caller
      therefore jumps ahead of queued background work, while aging prevents
      indefinite starvation of background jobs under a continuous foreground.
    """

    def __init__(self) -> None:
        self.cond = asyncio.Condition()
        self.current: str | None = None
        self.active: dict[str, int] = {m: 0 for m in CAPS}
        self.waiters: list[dict] = []
        self._seq = 0
        self.stats = {
            "requests": 0,
            "completed": 0,
            "failed": 0,
            "switches": 0,
            "total_queue_seconds": 0.0,
            "max_queue_seconds": 0.0,
            "overflows_seen": 0,
            "context_guard_trims": 0,
            "overflow_passed_to_dsh": 0,
            "upstream_retries": 0,
            "priority_requests": {name: 0 for name in PRIORITY_LEVELS},
            "priority_queue_seconds": {name: 0.0 for name in PRIORITY_LEVELS},
            "priority_max_queue_seconds": {name: 0.0 for name in PRIORITY_LEVELS},
            "auto_reasoning_escalations": 0,
            "auto_reasoning_kept_none": 0,
            "agent_safe_requests": 0,
            "agent_safe_blocked": 0,
            "agent_safe_redactions": 0,
        }

    def _capacity(self, model: str, base_priority: int) -> int:
        if base_priority == 0:
            return min(CAPS[model], BACKGROUND_CAPS[model])
        return CAPS[model]

    def _can_start(self, model: str, base_priority: int) -> bool:
        if self.active[model] >= self._capacity(model, base_priority):
            return False
        if self.current == model:
            return True
        # Switching models is allowed only once every other model is idle.
        return all(count == 0 for name, count in self.active.items() if name != model)

    @staticmethod
    def _effective_priority(entry: dict, now: float | None = None) -> float:
        now = time.monotonic() if now is None else now
        waited = max(0.0, now - entry["enqueued"])
        # Full aging credit (default 2.5) after PRIORITY_AGING_SECONDS (60 s):
        # enough for an old background waiter to outrank fresh foreground work,
        # preventing indefinite starvation under continuous interactive load.
        aging = min(PRIORITY_AGING_MAX, PRIORITY_AGING_MAX * waited / PRIORITY_AGING_SECONDS) if PRIORITY_AGING_SECONDS > 0 else 0.0
        return entry["priority"] + aging

    def _choose_locked(self) -> dict | None:
        now = time.monotonic()
        eligible = [w for w in self.waiters if self._can_start(w["model"], w["priority"])]
        if not eligible:
            return None
        return max(eligible, key=lambda w: (self._effective_priority(w, now), -w["seq"]))

    def _admit_locked(self, model: str) -> None:
        if self.current != model:
            if self.current is not None:
                self.stats["switches"] += 1
            self.current = model
        self.active[model] += 1

    async def acquire(self, model: str, priority: str = "normal") -> float:
        """Wait for a slot; returns seconds spent waiting."""
        pname = priority if priority in PRIORITY_LEVELS else "normal"
        base = PRIORITY_LEVELS[pname]
        started = time.monotonic()
        self.stats["priority_requests"][pname] += 1
        async with self.cond:
            if not self.waiters and self._can_start(model, base):
                self._admit_locked(model)
                return 0.0
            self._seq += 1
            entry = {"model": model, "priority": base, "priority_name": pname, "enqueued": time.monotonic(), "seq": self._seq, "token": object()}
            self.waiters.append(entry)
            try:
                while True:
                    if self._choose_locked() is entry:
                        break
                    await self.cond.wait()
                self.waiters.remove(entry)
                self._admit_locked(model)
                # Wake other waiters so same-priority/background peers can fill
                # remaining slots without waiting for a release.
                self.cond.notify_all()
            except BaseException:
                try:
                    self.waiters.remove(entry)
                except ValueError:
                    pass
                self.cond.notify_all()
                raise
        waited = time.monotonic() - started
        self.stats["total_queue_seconds"] += waited
        self.stats["max_queue_seconds"] = max(self.stats["max_queue_seconds"], waited)
        self.stats["priority_queue_seconds"][pname] += waited
        self.stats["priority_max_queue_seconds"][pname] = max(self.stats["priority_max_queue_seconds"][pname], waited)
        return waited

    async def release(self, model: str) -> None:
        async with self.cond:
            self.active[model] = max(0, self.active[model] - 1)
            self.cond.notify_all()

    def snapshot(self) -> dict:
        now = time.monotonic()
        return {
            "active_model": self.current,
            "active": dict(self.active),
            "waiting": [w["model"] for w in self.waiters],
            "waiting_detail": [
                {"model": "brain" if w["model"] == BRAIN_ID else "soldier", "priority": w["priority_name"], "waited_s": round(now - w["enqueued"], 3)}
                for w in self.waiters
            ],
            "caps": {("brain" if k == BRAIN_ID else "soldier"): v for k, v in CAPS.items()},
            "background_caps": {("brain" if k == BRAIN_ID else "soldier"): v for k, v in BACKGROUND_CAPS.items()},
            "priorities": list(PRIORITY_LEVELS),
            "stats": json.loads(json.dumps(self.stats)),
        }


SCHED = ModelScheduler()
STARTED_AT = time.time()


class Observability:
    """In-memory request/usage observations for status, Prometheus and dashboard."""

    def __init__(self, maxlen: int = 200) -> None:
        self.recent: deque[dict] = deque(maxlen=maxlen)
        self.totals = {
            "requests": 0,
            "ok": 0,
            "failed": 0,
            "wall_seconds_sum": 0.0,
            "queue_seconds_sum": 0.0,
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "cached_tokens": 0,
            "ttft_seconds_sum": 0.0,
            "ttft_samples": 0,
            "by_model": {name: {"requests": 0, "ok": 0, "failed": 0, "wall_seconds_sum": 0.0, "prompt_tokens": 0, "completion_tokens": 0, "cached_tokens": 0, "ttft_seconds_sum": 0.0, "ttft_samples": 0} for name in ("brain", "soldier")},
            "by_priority": {p: {"requests": 0, "failed": 0, "queue_seconds_sum": 0.0} for p in PRIORITY_LEVELS},
        }

    def record(self, rec: dict) -> None:
        self.recent.append(rec)
        t = self.totals
        t["requests"] += 1
        ok = rec.get("outcome") == "ok"
        t["ok" if ok else "failed"] += 1
        t["wall_seconds_sum"] += rec.get("wall_seconds", 0.0) or 0.0
        t["queue_seconds_sum"] += rec.get("queue_seconds", 0.0) or 0.0
        m = t["by_model"].setdefault(rec["model"], {"requests": 0, "ok": 0, "failed": 0, "wall_seconds_sum": 0.0, "prompt_tokens": 0, "completion_tokens": 0, "cached_tokens": 0, "ttft_seconds_sum": 0.0, "ttft_samples": 0})
        m["requests"] += 1; m["ok" if ok else "failed"] += 1; m["wall_seconds_sum"] += rec.get("wall_seconds", 0.0) or 0.0
        for key in ("prompt_tokens", "completion_tokens", "cached_tokens"):
            v = rec.get(key)
            if isinstance(v, (int, float)):
                t[key] += int(v); m[key] += int(v)
        ttft = rec.get("ttft_seconds")
        if isinstance(ttft, (int, float)):
            t["ttft_seconds_sum"] += ttft; t["ttft_samples"] += 1; m["ttft_seconds_sum"] += ttft; m["ttft_samples"] += 1
        p = t["by_priority"].setdefault(rec.get("priority", "normal"), {"requests": 0, "failed": 0, "queue_seconds_sum": 0.0})
        p["requests"] += 1; p["failed"] += 0 if ok else 1; p["queue_seconds_sum"] += rec.get("queue_seconds", 0.0) or 0.0

    def snapshot(self) -> dict:
        return {"totals": json.loads(json.dumps(self.totals)), "recent": list(self.recent)}

    def render_prometheus(self) -> str:
        t = self.totals
        out = ["# HELP omlx_gateway_requests_total Gateway requests by model and outcome",
               "# TYPE omlx_gateway_requests_total counter"]
        # Derive outcome totals per model from model counters (total - ok = failed).
        for m, v in t["by_model"].items():
            name = "brain" if m == "brain" else "soldier"
            out.append(f'omlx_gateway_requests_total{{model="{name}",outcome="ok"}} {v["ok"]}')
            out.append(f'omlx_gateway_requests_total{{model="{name}",outcome="failed"}} {v["failed"]}')
        out.append("# HELP omlx_gateway_request_wall_seconds_sum End-to-end gateway wall time")
        out.append("# TYPE omlx_gateway_request_wall_seconds_sum summary")
        for m, v in t["by_model"].items():
            name = "brain" if m == "brain" else "soldier"
            out.append(f'omlx_gateway_request_wall_seconds_sum{{model="{name}"}} {v["wall_seconds_sum"]:.6f}')
            out.append(f'omlx_gateway_request_wall_seconds_count{{model="{name}"}} {v["requests"]}')
        out.append("# TYPE omlx_gateway_queue_seconds_sum summary")
        for name, v in t["by_priority"].items():
            out.append(f'omlx_gateway_queue_seconds_sum{{priority="{name}"}} {v["queue_seconds_sum"]:.6f}')
            out.append(f'omlx_gateway_queue_seconds_count{{priority="{name}"}} {v["requests"]}')
        out.append("# TYPE omlx_gateway_tokens_total counter")
        for m, v in t["by_model"].items():
            name = "brain" if m == "brain" else "soldier"
            for kind in ("prompt_tokens", "completion_tokens", "cached_tokens"):
                out.append(f'omlx_gateway_tokens_total{{model="{name}",kind="{kind}"}} {v[kind]}')
        out.append("# TYPE omlx_gateway_cache_hit_ratio gauge")
        for m, v in t["by_model"].items():
            name = "brain" if m == "brain" else "soldier"
            ratio = (v["cached_tokens"] / v["prompt_tokens"]) if v["prompt_tokens"] else 0.0
            out.append(f'omlx_gateway_cache_hit_ratio{{model="{name}"}} {ratio:.6f}')
        out.append("# TYPE omlx_gateway_ttft_seconds_sum summary")
        for m, v in t["by_model"].items():
            name = "brain" if m == "brain" else "soldier"
            out.append(f'omlx_gateway_ttft_seconds_sum{{model="{name}"}} {v["ttft_seconds_sum"]:.6f}')
            out.append(f'omlx_gateway_ttft_seconds_count{{model="{name}"}} {v["ttft_samples"]}')
        snap = SCHED.snapshot()
        out.append("# TYPE omlx_gateway_active_requests gauge")
        for m, v in snap["active"].items():
            name = "brain" if m == "brain" else "soldier"
            out.append(f'omlx_gateway_active_requests{{model="{name}"}} {v}')
        out.append("# TYPE omlx_gateway_queue_waiting gauge")
        out.append(f"omlx_gateway_queue_waiting {len(snap['waiting'])}")
        out.append("# TYPE omlx_gateway_background_cap gauge")
        for k, v in snap["background_caps"].items():
            out.append(f'omlx_gateway_background_cap{{model="{k}"}} {v}')
        for k, v in snap["stats"].items():
            if isinstance(v, (int, float)) and k not in ("requests", "completed", "failed"):
                safe = "omlx_gateway_" + k
                out.append(f"# TYPE {safe} gauge"); out.append(f"{safe} {v}")
        return "\n".join(out) + "\n"


OBS = Observability(int(os.environ.get("OMLX_GATEWAY_RECENT_LOG", "200")))


def _extract_usage(value: object) -> dict:
    """Pull token/TTFT fields from a JSON response object (non-stream or SSE chunk)."""
    if not isinstance(value, dict):
        return {}
    usage = value.get("usage") or {}
    if not isinstance(usage, dict):
        return {}
    if not usage:
        return {}
    details = usage.get("prompt_tokens_details") or {}
    prompt = usage.get("prompt_tokens", usage.get("input_tokens"))
    completion = usage.get("completion_tokens", usage.get("output_tokens"))
    cached = details.get("cached_tokens") if isinstance(details, dict) else usage.get("cached_tokens")
    return {"prompt_tokens": prompt, "completion_tokens": completion, "cached_tokens": cached,
            "ttft_seconds": usage.get("time_to_first_token"), "generation_tps": usage.get("generation_tokens_per_second")}


def _parse_sse_usage(buf: str, chunk: str) -> tuple[str, dict]:
    """Consume complete SSE lines from buf+chunk and return (remainder, last usage)."""
    buf += chunk
    found: dict = {}
    while "\n" in buf:
        line, buf = buf.split("\n", 1)
        line = line.strip()
        if not line.startswith("data:"):
            continue
        data = line[5:].strip()
        if not data or data == "[DONE]":
            continue
        try:
            obj = json.loads(data)
        except Exception:
            continue
        usage = _extract_usage(obj)
        if usage:
            found.update(usage)
    return buf, found


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.client = httpx.AsyncClient(
        base_url=UPSTREAM,
        timeout=httpx.Timeout(connect=10.0, read=None, write=60.0, pool=None),
        limits=httpx.Limits(max_connections=256, max_keepalive_connections=64),
    )
    LOG.info("gateway up: upstream=%s caps=%s", UPSTREAM, {("brain" if k == BRAIN_ID else "soldier"): v for k, v in CAPS.items()})
    try:
        yield
    finally:
        await app.state.client.aclose()


app = FastAPI(title="oMLX Brain+Soldier Gateway", lifespan=lifespan)


def _error_body(message: str, code: str, status: int = 400) -> JSONResponse:
    return JSONResponse(status_code=status, content={"error": {"message": message, "type": "invalid_request_error", "code": code}})


def _is_overflow(status: int, body: bytes) -> bool:
    if status not in (400, 413, 422):
        return False
    text = body.decode("utf-8", "replace").lower()
    needles = (
        "context_length_exceeded",
        "prompt is too long",
        "maximum context length",
        "exceeds the available context size",
        "exceeds the model's maximum context length",
        "exceeds the context window",
        "too many tokens",
        "token limit exceeded",
        "context window exceeded",
    )
    return any(n in text for n in needles)


def _estimate_tokens(payload: dict) -> int:
    # Only used for the non-DSH guard; deliberately conservative.
    text = json.dumps({"messages": payload.get("messages"), "tools": payload.get("tools")}, ensure_ascii=False)
    return int(len(text) / 2.0)


def _msg_len(message: dict) -> int:
    return len(json.dumps(message, ensure_ascii=False))


def _shrink_message(message: dict, budget_chars: int) -> dict:
    """Keep the head and tail of an oversized single message's text."""
    msg = copy.deepcopy(message)
    content = msg.get("content")
    marker = "\n\n[... middle of an oversized message truncated by context guard ...]\n\n"
    if isinstance(content, str):
        if len(content) > budget_chars:
            keep = max(0, budget_chars - len(marker))
            head = keep // 2
            tail = keep - head
            msg["content"] = content[:head] + marker + content[-tail:] if tail else content[:head] + marker
        return msg
    if isinstance(content, list):
        parts = []
        remaining = budget_chars
        text_parts = [p for p in content if isinstance(p, dict) and p.get("type") == "text"]
        other_parts = [p for p in content if isinstance(p, dict) and p.get("type") != "text"]
        joined = "\n".join(str(p.get("text", "")) for p in text_parts)
        if len(joined) > remaining:
            keep = max(0, remaining - len(marker))
            head = keep // 2
            tail = keep - head
            joined = joined[:head] + marker + joined[-tail:] if tail else joined[:head] + marker
        parts.append({"type": "text", "text": joined})
        # Keep at most the newest two non-text parts (images) when trimming.
        parts.extend(other_parts[-2:])
        msg["content"] = parts
        return msg
    return msg


def guard_trim(payload: dict, max_chars: int = GUARD_CHARS) -> tuple[dict, int, bool] | None:
    """Drop oldest non-system messages until the request fits the character budget.

    Returns (new_payload, dropped_messages, changed) or None when no messages.
    System messages are preserved; if even the newest message is oversized its
    text is condensed to head+tail. This is the fallback for clients that do
    not have their own compaction (DSH never takes this path: it compacts).
    """
    messages = payload.get("messages")
    if not isinstance(messages, list) or not messages:
        return None
    system = [m for m in messages if isinstance(m, dict) and m.get("role") == "system"]
    rest = [m for m in messages if not (isinstance(m, dict) and m.get("role") == "system")]
    changed = False
    sys_chars = sum(_msg_len(m) for m in system)
    budget = max(4000, max_chars - sys_chars)
    if not rest:
        return payload, 0, False
    kept: list[dict] = []
    used = 0
    for msg in reversed(rest):
        size = _msg_len(msg)
        if not kept:
            # Always keep the newest message; shrink it if it alone overflows.
            if size + used > budget:
                msg = _shrink_message(msg, max(1000, budget - used))
                changed = True
                size = _msg_len(msg)
            kept.append(msg)
            used += size
            continue
        if used + size > budget:
            break
        kept.append(msg)
        used += size
    kept.reverse()
    dropped = len(rest) - len(kept)
    if dropped == 0 and not changed:
        return payload, 0, False
    note = {
        "role": "system",
        "content": (
            "[Context guard] Older conversation turns were trimmed because this request exceeded the "
            f"{MAX_CONTEXT}-token context window. Continue with the retained recent turns."
        ),
    }
    new_messages = system + [note] + kept
    new_payload = dict(payload)
    new_payload["messages"] = new_messages
    return new_payload, dropped, True


async def _send_upstream(client: httpx.AsyncClient, path: str, payload: dict, stream: bool, extra_headers: dict) -> httpx.Response:
    headers = {
        "content-type": "application/json",
        "accept": "text/event-stream" if stream else "application/json",
        "accept-encoding": "identity",
    }
    headers.update(extra_headers)
    last_exc: Exception | None = None
    for attempt in range(1, 4):
        try:
            request = client.build_request("POST", path, headers=headers, json=payload)
            response = await client.send(request, stream=stream)
            if response.status_code in UPSTREAM_RETRY_STATUS and attempt < 3:
                await response.aread()
                await response.aclose()
                SCHED.stats["upstream_retries"] += 1
                LOG.warning("upstream %s on %s, retry %d", response.status_code, path, attempt)
                await asyncio.sleep(0.6 * attempt)
                continue
            return response
        except (httpx.TransportError, httpx.ReadError, httpx.RemoteProtocolError) as exc:  # noqa: PERF203
            last_exc = exc
            if attempt >= 3:
                break
            SCHED.stats["upstream_retries"] += 1
            LOG.warning("upstream transport error %r, retry %d", exc, attempt)
            await asyncio.sleep(0.6 * attempt)
    raise RuntimeError(f"upstream unreachable: {last_exc}")


async def _handle(request: Request, path: str) -> Response:
    raw = await request.body()
    try:
        payload = json.loads(raw) if raw else {}
    except Exception:  # noqa: BLE001
        return _error_body("request body is not valid JSON", "invalid_json")
    if not isinstance(payload, dict):
        return _error_body("request body must be a JSON object", "invalid_json")
    requested = payload.get("model")
    model = resolve_model(requested)
    if model is None:
        return _error_body(
            f"unknown model {requested!r}; use {BRAIN_ID!r}, {SOLDIER_ID!r}, or aliases 'brain'/'soldier'",
            "model_not_found",
        )
    client_tag = request.headers.get("x-omlx-client", "").strip().lower()
    from_dsh = client_tag == "dsh"
    priority = resolve_priority(request, client_tag)
    stream = bool(payload.get("stream"))
    payload = dict(payload)
    auto_effort = os.environ.get("OMLX_AUTO_REASON_EFFORT", "low")
    requested_name = requested.strip().lower() if isinstance(requested, str) else ""
    auto_requested = requested_name in AUTO_REASON_ALIASES
    payload, escalated, auto_hit = apply_auto_reasoning(payload, requested, auto_effort)
    requested_mode = request.headers.get("x-omlx-mode", "").strip().lower()
    if agent_safe_enabled():
        # switch ON (repo default): safe unless the client explicitly opts out for lab work
        mode = LAB_MODE if requested_mode in ("lab-unrestricted", "lab", "unrestricted", "off") else SAFE_MODE
    else:
        # switch OFF (this local workspace's default): completely unfiltered
        mode = LAB_MODE
    safe_info = None
    if mode == SAFE_MODE:
        payload, safe_info = apply_agent_safe(payload)
        SCHED.stats["agent_safe_requests"] += 1
        SCHED.stats["agent_safe_redactions"] += safe_info.get("redactions", 0)
        if safe_info.get("blocked"):
            SCHED.stats["agent_safe_blocked"] += 1
            LOG.warning("agent-safe blocked request category=%s", safe_info.get("category"))
            return JSONResponse(status_code=403, content={"error": {"message": safe_info["reason"], "type": "policy_error", "code": "agent_safe_blocked", "category": safe_info.get("category")}}, headers={"X-OMLX-Mode": mode})
    payload["model"] = model
    if auto_requested:
        if escalated:
            SCHED.stats["auto_reasoning_escalations"] += 1
            LOG.info("soldier-auto escalated reasoning_effort=%s (matched %r)", auto_effort, auto_hit)
        else:
            SCHED.stats["auto_reasoning_kept_none"] += 1
    SCHED.stats["requests"] += 1
    started = time.monotonic()
    recorded = False
    auto_label = ("escalated:" + str(payload.get("reasoning_effort"))) if escalated else ("kept" if auto_requested else "off")

    def record_request(outcome: str, status_code: int, meta: dict | None = None) -> None:
        nonlocal recorded
        if recorded:
            return
        recorded = True
        m = meta or {}
        prompt = m.get("prompt_tokens")
        cached = m.get("cached_tokens")
        try:
            hit = round(100.0 * float(cached) / float(prompt), 2) if prompt else None
        except Exception:
            hit = None
        OBS.record({
            "ts": round(time.time(), 3), "request_id": request.headers.get("x-request-id"),
            "model": "brain" if model == BRAIN_ID else "soldier", "priority": priority, "stream": stream,
            "outcome": outcome, "http_status": status_code, "queue_seconds": round(waited, 3),
            "wall_seconds": round(time.monotonic() - started, 3), "prompt_tokens": prompt,
            "completion_tokens": m.get("completion_tokens"), "cached_tokens": cached, "cache_hit_pct": hit,
            "ttft_seconds": m.get("ttft_seconds"), "generation_tps": m.get("generation_tps"),
            "auto_reasoning": auto_label, "context_trimmed": trimmed_dropped,
        })

    # Queue admission happens before contacting oMLX. A different model waits
    # here until every in-flight request on the resident model has finished,
    # so oMLX only ever swaps idle models and never aborts a live stream.
    waited = await SCHED.acquire(model, priority)
    if waited > 0.05:
        LOG.info("admitted %s priority=%s after queueing %.2fs", "brain" if model == BRAIN_ID else "soldier", priority, waited)

    client: httpx.AsyncClient = request.app.state.client
    upstream_headers: dict[str, str] = {}
    # Never forward the gateway's own marker or hop-by-hop headers.
    if request.headers.get("x-request-id"):
        upstream_headers["x-request-id"] = request.headers["x-request-id"]

    released = False

    async def release() -> None:
        nonlocal released
        if not released:
            released = True
            await SCHED.release(model)
        # A model switch completes only when the old stream is fully closed.
        # Yield once so queued waiter tasks get scheduled.

    trimmed_dropped = 0
    tries = 0
    current_payload = payload
    while True:
        tries += 1
        try:
            resp = await _send_upstream(client, path, current_payload, stream, upstream_headers)
        except Exception as exc:  # noqa: BLE001
            await release()
            SCHED.stats["failed"] += 1
            record_request("error", 503, {"error": str(exc)[:200]})
            LOG.error("upstream failure: %s", exc)
            return _error_body(f"oMLX upstream unavailable: {exc}", "upstream_unavailable", 503)

        if resp.status_code == 200:
            ctype = resp.headers.get("content-type", "application/octet-stream")
            base_headers = {
                "X-OMLX-Model": model,
                "X-OMLX-Queue-Ms": str(int(waited * 1000)),
                "X-OMLX-Priority": priority,
                "X-OMLX-Auto-Reasoning": ("escalated:" + str(payload.get("reasoning_effort"))) if escalated else ("kept" if auto_requested else "off"),
                "X-OMLX-Mode": mode,
                "X-OMLX-Safe-Tools": (str(safe_info.get("tools_after")) if safe_info else ""),
                "X-OMLX-Safe-Redactions": (str(safe_info.get("redactions")) if safe_info else ""),
                "Cache-Control": "no-cache" if stream else "no-store",
            }
            if trimmed_dropped:
                base_headers["X-OMLX-Context-Guard"] = f"trimmed-{trimmed_dropped}-messages"
            if stream:
                async def body_iter():
                    sse_buf = ""
                    usage_meta: dict = {}
                    finished = False
                    try:
                        async for chunk in resp.aiter_raw():
                            if chunk:
                                yield chunk
                                try:
                                    sse_buf, found = _parse_sse_usage(sse_buf, chunk.decode("utf-8", "ignore"))
                                    if found:
                                        usage_meta.update(found)
                                except Exception:
                                    pass
                        finished = True
                    finally:
                        await resp.aclose()
                        await release()
                        SCHED.stats["completed"] += 1
                        record_request("ok" if finished else "disconnected", 200 if finished else 499, usage_meta)

                return StreamingResponse(body_iter(), status_code=200, media_type=ctype, headers=base_headers)

            content = await resp.aread()
            await resp.aclose()
            await release()
            SCHED.stats["completed"] += 1
            meta = {}
            try:
                meta = _extract_usage(json.loads(content))
            except Exception:
                pass
            record_request("ok", 200, meta)
            LOG.info("%s completed in %.2fs (queued %.2fs)%s", "brain" if model == BRAIN_ID else "soldier",
                     time.monotonic() - started, waited, f", guard trimmed {trimmed_dropped} msgs" if trimmed_dropped else "")
            return Response(content=content, status_code=200, media_type=ctype, headers=base_headers)

        err_body = await resp.aread()
        await resp.aclose()
        status = resp.status_code

        if status == 400 and _is_overflow(status, err_body):
            SCHED.stats["overflows_seen"] += 1
            if from_dsh:
                # DSH compaction-basic recognises this standard 400, summarises
                # the conversation with the same model, then retries. Let it.
                SCHED.stats["overflow_passed_to_dsh"] += 1
                LOG.info("overflow passed to DSH for native compaction (%s)", "brain" if model == BRAIN_ID else "soldier")
            elif tries <= 3:
                guarded = guard_trim(current_payload)
                if guarded is not None:
                    new_payload, dropped, changed = guarded
                    if changed:
                        current_payload = new_payload
                        trimmed_dropped += max(dropped, 0) or 1
                        SCHED.stats["context_guard_trims"] += 1
                        LOG.warning("context guard trimmed %d messages; retrying (try %d)", dropped, tries)
                        continue
            # Out of recovery options, or a deliberate overflow hand-off to DSH
            # (which compacts and retries): return the upstream diagnostic.
            await release()
            if not from_dsh:
                SCHED.stats["failed"] += 1
            record_request("error", status)
            return Response(content=err_body, status_code=status, media_type=resp.headers.get("content-type", "application/json"))

        # Not an overflow: pass the upstream error through unchanged.
        await release()
        SCHED.stats["failed"] += 1
        record_request("error", status)
        LOG.warning("upstream error %s for %s: %s", status, "brain" if model == BRAIN_ID else "soldier", err_body[:300])
        return Response(content=err_body, status_code=status, media_type=resp.headers.get("content-type", "application/json"))


@app.post("/v1/chat/completions")
async def chat_completions(request: Request) -> Response:
    return await _handle(request, "/v1/chat/completions")


@app.post("/v1/completions")
async def completions(request: Request) -> Response:
    return await _handle(request, "/v1/completions")


@app.post("/v1/responses")
async def responses(request: Request) -> Response:
    return await _handle(request, "/v1/responses")


@app.get("/v1/models")
async def models(request: Request) -> Response:
    client: httpx.AsyncClient = request.app.state.client
    try:
        resp = await client.get("/v1/models", timeout=10.0)
        data = resp.json()
    except Exception as exc:  # noqa: BLE001
        return JSONResponse(status_code=503, content={"error": {"message": f"oMLX unavailable: {exc}", "type": "server_error", "code": "upstream_unavailable"}})
    if isinstance(data, dict) and isinstance(data.get("data"), list):
        seen = {m.get("id") for m in data["data"] if isinstance(m, dict)}
        for alias, target in (("brain", BRAIN_ID), ("soldier", SOLDIER_ID), ("soldier-auto", SOLDIER_ID)):
            if alias not in seen:
                data["data"].append({"id": alias, "object": "model", "created": int(STARTED_AT), "owned_by": "omlx-gateway", "target": target})
    return JSONResponse(content=data)


@app.get("/health")
async def health() -> Response:
    return JSONResponse({"ok": True, "upstream": UPSTREAM, "gateway": SCHED.snapshot()})


@app.get("/__gateway/status")
async def gateway_status() -> Response:
    return JSONResponse({
        "upstream": UPSTREAM,
        "brain_model": BRAIN_ID,
        "soldier_model": SOLDIER_ID,
        "max_context": MAX_CONTEXT,
        "uptime_seconds": round(time.time() - STARTED_AT, 1),
        "agent_safe_enabled": agent_safe_enabled(),
        **SCHED.snapshot(),
        "observability": OBS.snapshot(),
    })


@app.get("/__gateway/metrics")
async def gateway_metrics() -> Response:
    return Response(content=OBS.render_prometheus(), media_type="text/plain; version=0.0.4; charset=utf-8")


@app.get("/__gateway/dashboard")
async def gateway_dashboard() -> Response:
    return HTMLResponse(content=DASHBOARD_HTML)


DASHBOARD_HTML = """<!doctype html><html lang="zh"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>LocalAI Gateway Observatory</title><style>
body{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;background:#08111f;color:#dbeafe;margin:24px}h1{font-size:22px;color:#93c5fd}
.card{background:#0f1e33;border:1px solid #24415e;border-radius:12px;padding:16px;margin:12px 0}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px}
.big{font-size:30px;font-weight:bold;color:#5eead4}.muted{color:#94a3b8;font-size:12px}table{width:100%;border-collapse:collapse;font-size:12px}
th,td{padding:6px;border-bottom:1px solid #24415e;text-align:left}th{color:#93c5fd}a{color:#7dd3fc}</style></head><body>
<h1>LocalAI · Gateway Observatory</h1><div class="muted">Auto-refresh every 2s · <a href="/__gateway/status">JSON</a> · <a href="/__gateway/metrics">Prometheus</a></div>
<div class="grid" id="cards"></div><div class="card"><div class="muted">Recent requests (latest first)</div><table id="rt"><thead><tr><th>time</th><th>model</th><th>priority</th><th>outcome</th><th>queue</th><th>wall</th><th>prompt</th><th>cached</th><th>completion</th><th>TTFT</th><th>tok/s</th><th>auto</th></tr></thead><tbody></tbody></table></div>
<script>
async function tick(){try{const d=await (await fetch('/__gateway/status')).json();const o=d.observability.totals;const cards=[['Active model',d.active_model||'idle'],['Active requests',JSON.stringify(d.active)],['Background caps',JSON.stringify(d.background_caps)],['Requests / ok / failed',`${o.requests} / ${o.ok} / ${o.failed}`],['Prompt tokens',o.prompt_tokens],['Cached tokens',o.cached_tokens],['Completion tokens',o.completion_tokens],['Avg TTFT (s)',o.ttft_samples?(o.ttft_seconds_sum/o.ttft_samples).toFixed(3):'—'],['Avg wall (s)',o.requests?(o.wall_seconds_sum/o.requests).toFixed(3):'—'],['Waiting',d.waiting.length]];document.getElementById('cards').innerHTML=cards.map(([k,v])=>`<div class="card"><div class="muted">${k}</div><div class="big">${v}</div></div>`).join('');document.querySelector('#rt tbody').innerHTML=o.recent.slice().reverse().map(r=>`<tr><td>${new Date(r.ts*1000).toLocaleTimeString()}</td><td>${r.model}</td><td>${r.priority}</td><td>${r.outcome}</td><td>${r.queue_seconds}s</td><td>${r.wall_seconds}s</td><td>${r.prompt_tokens??''}</td><td>${r.cached_tokens??''}</td><td>${r.completion_tokens??''}</td><td>${r.ttft_seconds??''}</td><td>${r.generation_tps??''}</td><td>${r.auto_reasoning}</td></tr>`).join('');}catch(e){document.getElementById('cards').innerHTML='<div class="card">'+e+'</div>'}}tick();setInterval(tick,2000);
</script></body></html>"""


def main() -> None:
    import uvicorn

    host = os.environ.get("OMLX_GATEWAY_HOST", "127.0.0.1")
    port = int(os.environ.get("OMLX_GATEWAY_PORT", "8010"))
    uvicorn.run(app, host=host, port=port, log_level=os.environ.get("OMLX_GATEWAY_LOG", "warning"), access_log=False)


if __name__ == "__main__":
    main()
