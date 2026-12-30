#!/usr/bin/env python3
"""Rebuild logs/warm_{brain,soldier}_payload.json from the newest DSH desktop sessions.

DSH injects the current system prompt, tools (currently 48) and skills reminders
into the first request of every new session.  When DSH or its plugins change,
that prefix changes and the old pre-warm payload no longer matches.  This tool
reads the newest compressed session logs, reconstructs the exact first-turn
request (system text joined with "\n", user text blocks, OpenAI function tools),
and writes fresh payloads plus a manifest for traceability.

Usage: .venv/bin/python tools/refresh_warm_payloads.py [--sessions DIR] [--outdir DIR]
Needs the `zstandard` Python package (already present in the workspace venv).
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROVIDERS = {"omlx-brain": ("brain", "Muse-Glimmer-1.5-30B-Abliterated-QAD-INT4-Vision-MLX"),
             "omlx-soldier": ("soldier", "Qwen4-35B-A3B-abliterated-UD-Q4_K_M")}


def parse_session(path: str) -> dict | None:
    import zstandard as zstd
    try:
        raw = zstd.ZstdDecompressor().stream_reader(open(path, "rb")).read().decode("utf-8", "replace")
    except Exception:
        return None
    system = None
    users: list[dict] = []
    tools = None
    provider = None
    model = None
    for line in raw.splitlines():
        try:
            ev = json.loads(line)
        except Exception:
            continue
        typ = ev.get("type"); data = ev.get("data", {})
        if typ == "system/message" and system is None:
            msg = data.get("message", {})
            blocks = [b.get("text", "") for b in msg.get("content", []) if isinstance(b, dict) and b.get("type") == "text"]
            system = "\n".join(blocks)
        elif typ == "user/message":
            content = [b for b in data.get("content", []) if isinstance(b, dict) and b.get("type") == "text"]
            if content:
                users.append({"role": "user", "content": [{"type": "text", "text": b.get("text", "")} for b in content]})
        elif typ == "request/header":
            hdr = data.get("header", {})
            cfg = hdr.get("config", {})
            provider = cfg.get("provider")
            model = cfg.get("model")
            tools = hdr.get("tools")
        elif typ == "assistant/message":
            break
    if not system or not users or not tools or provider not in PROVIDERS:
        return None
    openai_tools = [{"type": "function", "function": {"name": t["name"], "description": t["description"], "parameters": t["parameters"]}} for t in tools]
    role, expected_model = PROVIDERS[provider]
    return {"role": role, "expected_model": expected_model, "provider": provider, "session": os.path.basename(os.path.dirname(path)),
            "system_chars": len(system), "tool_count": len(openai_tools), "user_messages": len(users),
            "payload": {"model": role, "messages": [{"role": "system", "content": system}] + users, "tools": openai_tools,
                        "max_tokens": 64, "reasoning_effort": "low" if role == "brain" else "none", "temperature": 0, "stream": False}}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sessions", default=os.path.expanduser("~/.dsh/sessions"))
    ap.add_argument("--outdir", default=os.path.join(ROOT, "logs"))
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    paths = glob.glob(os.path.join(args.sessions, "*", "*", "session.v4.jsonl.zstd"))
    paths.sort(key=lambda p: os.path.getmtime(p), reverse=True)
    found: dict[str, dict] = {}
    for p in paths:
        try:
            info = parse_session(p)
        except Exception:
            info = None
        if not info:
            continue
        if info["role"] not in found:
            # Prefer the model recorded in request header; old sessions from other providers are skipped.
            if info["expected_model"] and info.get("provider") in PROVIDERS:
                found[info["role"]] = info
        if len(found) == 2:
            break
    if not found:
        print("no matching DSH sessions found")
        return 1
    os.makedirs(args.outdir, exist_ok=True)
    manifest = {}
    for role, info in found.items():
        payload = info["payload"]
        data = json.dumps(payload, ensure_ascii=False)
        sha = hashlib.sha256(data.encode()).hexdigest()
        out = os.path.join(args.outdir, f"warm_{role}_payload.json")
        old_sha = None
        if os.path.exists(out):
            old_sha = hashlib.sha256(open(out, encoding="utf-8").read().encode()).hexdigest()
        if not args.dry_run:
            with open(out, "w", encoding="utf-8") as f:
                f.write(data)
        manifest[role] = {"payload_file": os.path.basename(out), "payload_sha256": sha, "changed": old_sha != sha,
                          "source_session": info["session"], "provider": info["provider"], "model": info["expected_model"],
                          "system_chars": info["system_chars"], "tools": info["tool_count"], "user_messages": info["user_messages"]}
        print(f"{role}: {'updated' if old_sha != sha else 'unchanged'} sha={sha[:12]} tools={info['tool_count']} system_chars={info['system_chars']} source={info['session'][:20]}")
    if not args.dry_run:
        with open(os.path.join(args.outdir, "warm_manifest.json"), "w", encoding="utf-8") as f:
            json.dump({"generated_at": time.strftime("%Y-%m-%d %H:%M:%S"), "sessions_dir": args.sessions, "payloads": manifest}, f, ensure_ascii=False, indent=2)
    return 0


if __name__ == "__main__":
    sys.exit(main())
