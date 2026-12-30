#!/usr/bin/env python3
"""Parallel ranged Hugging Face downloader using curl workers.

The local network throttles each connection heavily; many ranged connections
aggregate much more bandwidth. Chunks are verified by byte count, assembled in
order, and the whole file is checked against the LFS sha256 when available.
"""
import concurrent.futures
import hashlib
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
META = os.path.join(ROOT, "install", "meta")

# repo -> list of (remote path, local dir)
JOBS = [
    ("Shiftedx/Muse-Glimmer-1.5-30B-Abliterated-QAD-INT4-Vision-MLX",
     "models/Shiftedx/Muse-Glimmer-1.5-30B-Abliterated-QAD-INT4-Vision-MLX"),
    ("meta-models/Muse-Glimmer-1.5-30B-assistant",
     "models/meta-models/Muse-Glimmer-1.5-30B-assistant"),
    ("SC117/Qwen4-35B-A3B-abliterated-UD-GGUF",
     "models/SC117/Qwen4-35B-A3B-abliterated-UD-GGUF"),
]

# Only these files are wanted from SC117 (the repo holds hundreds of GB).
SC117_WANTED = (
    "UD-Q4_K_M/Qwen4-35B-A3B-abliterated-UD-Q4_K_M-00001-of-00002.gguf",
    "UD-Q4_K_M/Qwen4-35B-A3B-abliterated-UD-Q4_K_M-00002-of-00002.gguf",
)

CHUNK = 8 * 1024 * 1024
WORKERS = int(os.environ.get("FAST_DL_WORKERS", "32"))

lock = threading.Lock()
done_bytes = 0
started = time.time()


def log(msg):
    with lock:
        print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def human(n):
    return f"{n/1e9:.2f}GB"


def collect():
    files = []
    for repo, local in JOBS:
        meta = json.load(open(os.path.join(META, repo.replace("/", "__") + ".json")))
        for s in meta["siblings"]:
            name = s["rfilename"]
            if repo.startswith("SC117/") and name not in SC117_WANTED:
                continue
            lfs = s.get("lfs") or {}
            size = int(lfs.get("size") or s.get("size") or 0)
            if not size:
                continue
            dest = os.path.join(ROOT, local, name)
            sha = lfs.get("sha256")
            url = f"https://huggingface.co/{repo}/resolve/{meta['sha']}/{urllib.parse.quote(name)}"
            files.append(dict(idx=len(files), repo=repo, name=name, size=size, dest=dest, sha=sha, url=url))
    return files


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(16 * 1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def fetch_chunk(url, part, start, end, size):
    expected = end - start + 1
    tmp = part + ".tmp"
    for attempt in range(1, 7):
        if os.path.exists(tmp) and os.path.getsize(tmp) == expected:
            os.replace(tmp, part)
            return expected
        cmd = [
            "curl", "-sL", "--fail", "--connect-timeout", "20",
            "--max-time", "420", "-r", f"{start}-{end}", "-o", tmp, url,
        ]
        try:
            r = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=440)
            ok = r.returncode == 0 and os.path.exists(tmp) and os.path.getsize(tmp) == expected
        except subprocess.TimeoutExpired:
            ok = False
        if ok:
            os.replace(tmp, part)
            return expected
        time.sleep(min(2 * attempt, 8))
    raise RuntimeError(f"chunk failed {url} {start}-{end}")


def assemble(f, parts_dir, nchunks, total):
    dest = f["dest"]
    if not f["sha"]:
        # Keep non-LFS files as they are; they were fetched through hf.
        return
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    assembling = dest + ".assembling"
    with open(assembling, "wb") as out:
        for i in range(nchunks):
            p = os.path.join(parts_dir, f"{f['idx']}_{i * CHUNK}.part")
            with open(p, "rb") as inp:
                shutil.copyfileobj(inp, out, 16 * 1024 * 1024)
    got = sha256_of(assembling)
    if f["sha"] and got != f["sha"]:
        raise RuntimeError(f"sha256 mismatch for {dest}: {got} != {f['sha']}")
    os.replace(assembling, dest)
    shutil.rmtree(parts_dir, ignore_errors=True)
    log(f"COMPLETE {f['name']} ({human(total)}) sha256 ok")


def main():
    files = collect()
    work = []
    for f in files:
        dest = f["dest"]
        if os.path.exists(dest) and os.path.getsize(dest) == f["size"]:
            continue
        # Non-LFS small files: fetch directly inside the same pool as one chunk.
        if f["size"] <= CHUNK:
            work.append((f, 0, 0, 0, f["size"] - 1))
            continue
        os.makedirs(dest, exist_ok=True) if False else None
        parts = os.path.join(ROOT, "install", "parts", str(f["idx"]))
        os.makedirs(parts, exist_ok=True)
        n = (f["size"] + CHUNK - 1) // CHUNK
        for i in range(n):
            st = i * CHUNK
            en = min(f["size"] - 1, st + CHUNK - 1)
            part = os.path.join(parts, f"{f['idx']}_{st}.part")
            if os.path.exists(part) and os.path.getsize(part) == en - st + 1:
                continue
            work.append((f, i, n, st, en))
    log(f"{len(files)} files, {len(work)} chunks/work items queued, workers={WORKERS}")
    if not work:
        return
    by_file = {}
    for item in work:
        by_file.setdefault(item[0]["idx"], []).append(item)
    pending = {k: len(v) for k, v in by_file.items()}
    errors = []
    counter = {"bytes": 0, "done": 0}
    total_work = len(work)
    stop = threading.Event()

    def progress():
        last = 0
        while not stop.wait(15):
            with lock:
                b = counter["bytes"]
                d = counter["done"]
                rate = (b - last) / 15
                last = b
            log(f"progress {d}/{total_work} chunks, {human(b)} downloaded, {rate/1e6:.1f} MB/s, elapsed {int(time.time()-started)}s")

    pt = threading.Thread(target=progress, daemon=True)
    pt.start()

    def run(item):
        f, i, n, st, en = item
        try:
            if f["size"] <= CHUNK:
                # small non-LFS file: write straight to dest
                dest = f["dest"]
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                tmp = dest + ".tmp"
                for attempt in range(1, 6):
                    r = subprocess.run(["curl", "-sL", "--fail", "--connect-timeout", "20", "--max-time", "180", "-o", tmp, f["url"]], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    if r.returncode == 0 and os.path.exists(tmp) and os.path.getsize(tmp) == f["size"]:
                        os.replace(tmp, dest)
                        break
                    time.sleep(2 * attempt)
                else:
                    raise RuntimeError("small file failed " + f["name"])
                with lock:
                    counter["bytes"] += f["size"]
                    counter["done"] += 1
                return
            parts = os.path.join(ROOT, "install", "parts", str(f["idx"]))
            part = os.path.join(parts, f"{f['idx']}_{st}.part")
            got = fetch_chunk(f["url"], part, st, en, en - st + 1)
            with lock:
                counter["bytes"] += got
                counter["done"] += 1
            # Last chunk of this file done? try to assemble once.
            with lock:
                pending[f["idx"]] -= 1
                ready = pending[f["idx"]] == 0
            if ready and n > 0:
                assemble(f, parts, n, f["size"])
        except Exception as e:  # noqa
            errors.append(str(e))
            log("ERROR " + str(e))

    with concurrent.futures.ThreadPoolExecutor(max_workers=WORKERS) as ex:
        list(ex.map(run, work))
    stop.set()
    # Assemble any file whose chunks were all pre-existing (not run now).
    for f in files:
        dest = f["dest"]
        if f["sha"] and not (os.path.exists(dest) and os.path.getsize(dest) == f["size"]):
            parts = os.path.join(ROOT, "install", "parts", str(f["idx"]))
            n = (f["size"] + CHUNK - 1) // CHUNK
            if os.path.isdir(parts) and all(os.path.exists(os.path.join(parts, f"{f['idx']}_{i*CHUNK}.part")) for i in range(n)):
                assemble(f, parts, n, f["size"])
    log(f"ALL DONE in {int(time.time()-started)}s errors={len(errors)}")
    if errors:
        print("\n".join(errors[:10]))
        sys.exit(1)


if __name__ == "__main__":
    main()
