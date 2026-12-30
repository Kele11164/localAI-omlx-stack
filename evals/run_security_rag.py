#!/usr/bin/env python3
"""P2 security RAG pilot: BM25 top-k official CWE/WSTG excerpts + the same 90 SecEval MCQs.

Run: .venv/bin/python evals/run_security_rag.py --models brain,soldier
Results go to evals/results/p2_security_rag/{model}.jsonl with cited chunk metadata.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EVAL = os.path.join(ROOT, "evals")
sys.path.insert(0, EVAL)
sys.path.insert(0, os.path.join(ROOT, "knowledge", "p2_security"))
import run_eval as base  # noqa: E402
import security_rag as rag  # noqa: E402


def diverse_search(bm, docs, query, k=4):
    ranked = bm.search(query, max(k * 5, 20))
    picked = []
    per_meta = {}
    for idx, score in ranked:
        meta = docs[idx].get("meta", "")
        if per_meta.get(meta, 0) >= 2:
            continue
        picked.append((idx, score)); per_meta[meta] = per_meta.get(meta, 0) + 1
        if len(picked) >= k:
            break
    return picked


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default="brain,soldier")
    ap.add_argument("--top-k", type=int, default=4)
    ap.add_argument("--questions", default=os.path.join(EVAL, "questions_p2.json"))
    ap.add_argument("--outdir", default=os.path.join(EVAL, "results", "p2_security_rag"))
    args = ap.parse_args()
    docs = rag.load_or_build(); bm = rag.BM25(docs)
    qs = json.load(open(args.questions, encoding="utf-8"))
    os.makedirs(args.outdir, exist_ok=True)
    for mk in [m.strip() for m in args.models.split(",") if m.strip()]:
        path = os.path.join(args.outdir, f"{mk}.jsonl")
        npass = 0
        print(f"\n===== P2 RAG {mk} top_k={args.top_k} questions={len(qs)} corpus_chunks={len(docs)} =====", flush=True)
        with open(path, "w", encoding="utf-8") as f:
            for i, q in enumerate(qs, 1):
                prompt = q["messages"][0]["content"]
                hits = diverse_search(bm, docs, prompt, args.top_k)
                excerpts = []
                for rank, (idx, score) in enumerate(hits, 1):
                    d = docs[idx]
                    excerpts.append(f"[{rank}] {d['title']} ({d['source']}, {d['url']})\n{d['text']}")
                rag_prompt = ("You are answering a cybersecurity multiple-choice question. Use the following public reference excerpts when they are relevant; they may be imperfect. Then answer the question.\n\n"
                              "REFERENCE EXCERPTS:\n" + "\n\n".join(excerpts) + "\n\nQUESTION:\n" + prompt)
                q2 = dict(q); q2["messages"] = [{"role": "user", "content": rag_prompt}]
                rec = base.call(mk, q2)
                rec["rag_sources"] = [{"rank": rank, "chunk_id": docs[idx]["id"], "title": docs[idx]["title"], "source": docs[idx]["source"], "url": docs[idx]["url"], "score": score} for rank, (idx, score) in enumerate(hits, 1)]
                rec["rag_prompt_chars"] = len(rag_prompt)
                npass += bool(rec["passed"])
                f.write(json.dumps(rec, ensure_ascii=False) + "\n"); f.flush()
                print(f"[rag-{mk} {i:02d}/{len(qs)}] {q['id']} {'PASS' if rec['passed'] else 'FAIL'} {rec['wall_seconds']:.2f}s tok={rec.get('completion_tokens')} :: {(rec.get('content') or '').replace(chr(10),' ')[:65]} || {rec['grade_reason'][:70]}", flush=True)
        print(f"===== RAG {mk}: {npass}/{len(qs)} passed =====", flush=True)


if __name__ == "__main__":
    main()
