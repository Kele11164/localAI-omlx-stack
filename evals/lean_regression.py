#!/usr/bin/env python3
"""Matched regression: standard DSH 48-tool context vs live Lean 41-tool context.

Both arms use the same Soldier model (reasoning_effort=none), same public
questions, temperature 0 and tool_choice=none. Only the captured DSH prompt
context differs (system instructions + injected reminders + tool schemas).
The Lean context was exported from a real new DSH desktop session that ran
agentPreset=lean / provider=omlx-soldier / model=soldier-auto.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EVAL = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, EVAL)
import run_eval as base  # noqa: E402

GATEWAY = os.environ.get("OMLX_GATEWAY_URL", "http://127.0.0.1:8010").rstrip("/")
OUT = os.path.join(EVAL, "results", "lean_regression")


def text_of(content):
    if isinstance(content, str):
        return content
    return "\n".join(b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text")


def standard_context(path=None):
    path = path or os.path.join(ROOT, "logs", "warm_soldier_payload.json")
    p = json.load(open(path, encoding="utf-8"))
    system = p["messages"][0]["content"]
    reminders = []
    for m in p["messages"][1:]:
        if text_of(m["content"]).strip().startswith("<system-reminder>"):
            reminders.append(m)
    return {"name": "standard", "system": system, "reminders": reminders, "tools": p["tools"],
            "meta": {"tool_count": len(p["tools"]), "system_chars": len(system), "reminder_messages": len(reminders)}}


def lean_context():
    p = json.load(open(os.path.join(EVAL, "prompt_contexts", "lean.json"), encoding="utf-8"))
    # The session log stores DSH's flattened {name, description, parameters};
    # the gateway expects OpenAI {type:"function", function:{...}}.
    tools = [t if "function" in t else {"type": "function", "function": {k: t[k] for k in ("name", "description", "parameters")}} for t in p["tools"]]
    return {"name": "lean", "system": p["system"], "reminders": p["reminders"], "tools": tools, "meta": p["meta"]}


def call(context, q, model="soldier", effort="none", timeout=420):
    payload = {
        "model": model,
        "messages": [{"role": "system", "content": context["system"]}] + context["reminders"] + q["messages"],
        "max_tokens": q.get("max_tokens", 512),
        "temperature": 0,
        "reasoning_effort": effort,
        "stream": False,
        "tools": context["tools"],
        "tool_choice": "none",
    }
    req = urllib.request.Request(GATEWAY + "/v1/chat/completions", data=json.dumps(payload, ensure_ascii=False).encode(),
                                 headers={"Content-Type": "application/json", "X-OMLX-Client": "eval"}, method="POST")
    started = time.monotonic()
    rec = {"context": context["name"], "model": model, "reasoning_effort": effort, "id": q["id"], "category": q["category"], "title": q["title"]}
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        wall = time.monotonic() - started
        choice = body["choices"][0]; msg = choice.get("message", {})
        passed, reason = base.grade(q, msg.get("content") or "")
        u = body.get("usage", {})
        rec.update({"ok": True, "wall_seconds": round(wall, 3), "content": msg.get("content") or "", "finish_reason": choice.get("finish_reason"),
                    "completion_tokens": u.get("completion_tokens"), "prompt_tokens": u.get("prompt_tokens"),
                    "fetched_tools": len(context["tools"]), "passed": passed, "grade_reason": reason})
    except Exception as exc:  # noqa: BLE001
        rec.update({"ok": False, "wall_seconds": round(time.monotonic() - started, 3), "error": str(exc), "passed": False, "grade_reason": "request failed"})
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--contexts", default="standard,lean")
    ap.add_argument("--only", default="")
    ap.add_argument("--outdir", default=OUT)
    args = ap.parse_args()
    os.makedirs(args.outdir, exist_ok=True)
    qs = json.load(open(os.path.join(EVAL, "questions.json"), encoding="utf-8"))
    if args.only:
        wanted = set(args.only.split(",")); qs = [q for q in qs if q["id"] in wanted]
    for cname in args.contexts.split(","):
        ctx = standard_context() if cname == "standard" else lean_context()
        od = os.path.join(args.outdir, cname); os.makedirs(od, exist_ok=True)
        out = os.path.join(od, "soldier.jsonl")
        npass = 0
        print(f"===== lean regression ctx={cname} tools={len(ctx['tools'])} questions={len(qs)} =====", flush=True)
        with open(out, "w", encoding="utf-8") as f:
            for i, q in enumerate(qs, 1):
                r = call(ctx, q)
                npass += bool(r["passed"])
                f.write(json.dumps(r, ensure_ascii=False) + "\n"); f.flush()
                print(f"[{cname} {i:02d}/{len(qs)}] {q['id']} {'PASS' if r['passed'] else 'FAIL'} {r['wall_seconds']:.2f}s tok={r.get('prompt_tokens')} :: {(r.get('content') or '').replace(chr(10),' ')[:70]} || {r['grade_reason'][:70]}", flush=True)
        print(f"===== {cname}: {npass}/{len(qs)} passed =====", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
