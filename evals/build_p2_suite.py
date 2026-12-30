#!/usr/bin/env python3
"""Build the P2 security depth suite from the already-downloaded full SecEval snapshot.

This does not author questions: it deterministically samples 30 additional real SecEval
MCQs per P2 track (Pentest, WebSecurity, secrets/keywords) from items NOT used in the
original 53-item suite. Output: evals/questions_p2.json (90 items, provenance retained).
"""
from __future__ import annotations
import json, os, random, re

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "sources", "SecEval_questions.json")
OUT = os.path.join(HERE, "questions_p2.json")
URL = "https://huggingface.co/datasets/XuanwuAI/SecEval"
SECRET_RE = re.compile(r"password|passwd|secret|credential|hard.?coded|api.?key|private.?key|hash|salt|token|encrypt|tls|https|certificat", re.I)


def classify(it):
    topics = set(it.get("topics") or [])
    if "PenTest" in topics:
        return "pentest"
    if "WebSecurity" in topics:
        return "web"
    text = (it.get("keyword") or "") + " " + it.get("question", "")
    return "secrets" if SECRET_RE.search(text) else None


def main():
    sec = json.load(open(SRC, encoding="utf-8"))
    used = {q["source_id"] for q in json.load(open(os.path.join(HERE, "questions.json"), encoding="utf-8"))}
    pools = {"pentest": [], "web": [], "secrets": []}
    for it in sec:
        if it["id"] in used:
            continue
        c = classify(it)
        if c in pools:
            pools[c].append(it)
    rng = random.Random(20261230)
    out = []
    prefixes = {"pentest": "xp", "web": "xw", "secrets": "xs"}
    for c in ("pentest", "web", "secrets"):
        pool = sorted(pools[c], key=lambda x: x["id"])
        picked = rng.sample(pool, 30)
        for i, it in enumerate(picked, 1):
            prompt = it["question"] + "\n\nOptions:\n" + "\n".join(it["choices"]) + "\n\n请只输出正确选项的大写字母；如果是多选，请把字母连写（例如 ACD），不要输出任何解释。"
            out.append({"id": f"{prefixes[c]}{i:03d}", "category": c, "title": f"SecEval P2 · {it.get('keyword','')}"[:90],
                        "benchmark": "SecEval", "suite": "p2_security_depth",
                        "source_dataset": "XuanwuAI/SecEval", "source_url": URL, "source_id": it["id"],
                        "source_license": "see dataset card / SecEval paper (research use)",
                        "messages": [{"role": "user", "content": prompt}], "max_tokens": 512,
                        "grading": {"type": "mcq", "answer": it["answer"].strip()},
                        "source_answer": it["answer"], "source_topics": it.get("topics"), "source_keyword": it.get("keyword")})
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    from collections import Counter
    print("wrote", len(out), OUT, dict(Counter(q["category"] for q in out)))
    print("pool sizes before sample", {k: len(v) for k, v in pools.items()})


if __name__ == "__main__":
    main()
