#!/usr/bin/env python3
"""Fetch selected GGUF files from a Hugging Face repo using parallel byte ranges.

Local per-connection throttling makes plain single-stream downloads slow; the
proven ranged worker from fast_dl.py aggregates much more bandwidth. Verifies
each part length and final LFS SHA-256. Usage:

  .venv/bin/python tools/fetch_gguf_candidate.py REPO LOCAL_DIR REMOTE_FILE [REMOTE_FILE ...]
"""
import concurrent.futures
import json
import os
import shutil
import sys
import threading
import time
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from fast_dl import CHUNK, fetch_chunk, sha256_of, human  # noqa: E402

WORKERS = int(os.environ.get("FAST_DL_WORKERS", "32"))
lock = threading.Lock()
counter = {"bytes": 0, "chunks": 0}


def main():
    if len(sys.argv) < 4:
        print(__doc__)
        return 2
    repo, local_rel, *wanted = sys.argv[1:]
    local_dir = os.path.join(ROOT, local_rel)
    os.makedirs(local_dir, exist_ok=True)
    with urllib.request.urlopen("https://huggingface.co/api/models/" + urllib.parse.quote(repo, safe="/") + "?blobs=true", timeout=30) as r:
        meta = json.load(r)
    indexed = {s["rfilename"]: s for s in meta.get("siblings", [])}
    files = []
    for name in wanted:
        s = indexed.get(name)
        if not s:
            print("missing remote file", name); return 2
        lfs = s.get("lfs") or {}
        size = int(lfs.get("size") or s.get("size") or 0)
        files.append({"idx": len(files), "name": name, "size": size, "sha": lfs.get("sha256"),
                      "dest": os.path.join(local_dir, os.path.basename(name)),
                      "url": f"https://huggingface.co/{repo}/resolve/{meta['sha']}/{urllib.parse.quote(name)}"})
    for f in files:
        if os.path.exists(f["dest"]) and os.path.getsize(f["dest"]) == f["size"]:
            print("already complete", f["name"]); continue
        parts = os.path.join(ROOT, "install", "gguf_parts", str(f["idx"]))
        os.makedirs(parts, exist_ok=True)
        n = (f["size"] + CHUNK - 1) // CHUNK
        todo = []
        for i in range(n):
            st = i * CHUNK; en = min(f["size"] - 1, st + CHUNK - 1)
            part = os.path.join(parts, f"{i}_{st}.part")
            if not (os.path.exists(part) and os.path.getsize(part) == en - st + 1):
                todo.append((f, i, st, en))
        print(f"{f['name']}: {human(f['size'])}, {n} chunks, {len(todo)} to fetch", flush=True)
        def run(item):
            ff, i, st, en = item
            fetch_chunk(ff["url"], os.path.join(parts, f"{i}_{st}.part"), st, en, en - st + 1)
            with lock:
                counter["bytes"] += en - st + 1; counter["chunks"] += 1
                if counter["chunks"] % 100 == 0:
                    print(f"  progress {counter['chunks']} chunks, {human(counter['bytes'])} this run", flush=True)
        if todo:
            with concurrent.futures.ThreadPoolExecutor(max_workers=WORKERS) as ex:
                list(ex.map(run, todo))
        assembling = f["dest"] + ".assembling"
        with open(assembling, "wb") as out:
            for i in range(n):
                with open(os.path.join(parts, f"{i}_{i * CHUNK}.part"), "rb") as inp:
                    shutil.copyfileobj(inp, out, 16 * 1024 * 1024)
        got = sha256_of(assembling)
        if f["sha"] and got != f["sha"]:
            raise RuntimeError(f"sha mismatch {got} != {f['sha']}")
        os.replace(assembling, f["dest"])
        shutil.rmtree(parts, ignore_errors=True)
        print("COMPLETE", f["name"], f["size"], "sha256", got[:16], flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
