#!/usr/bin/env python3
"""Small dependency-free BM25 retriever over official CWE 5.1 + OWASP WSTG docs.

Build:  .venv/bin/python knowledge/p2_security/security_rag.py build
Search: .venv/bin/python knowledge/p2_security/security_rag.py search "SQL injection"
"""
from __future__ import annotations

import gzip
import hashlib
import json
import math
import os
import re
import sys
import zipfile
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "raw")
INDEX = os.path.join(HERE, "index", "chunks.jsonl.gz")
WSTG_ZIP = os.path.join(RAW, "owasp_wstg_master.zip")
CWE_ZIP = os.path.join(RAW, "cwec_latest.xml.zip")
TOK = re.compile(r"[a-z0-9][a-z0-9_+.-]*", re.I)


def tokens(s: str):
    return TOK.findall(s.lower())


def _strip_xml_text(x, tag="Description"):
    ns = "{http://cwe.mitre.org/cwe-8}"
    out = []
    for el in x.findall(f"{ns}{tag}"):
        out.append(" ".join("".join(el.itertext()).split()))
    return " ".join(out)


def _chunks(text, max_chars=1100):
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    if len(text) <= max_chars:
        return [text] if text else []
    paras = [p.strip() for p in text.split("\n\n") if p.strip()]
    out, cur = [], ""
    for p in paras:
        if len(cur) + len(p) + 2 > max_chars and cur:
            out.append(cur); cur = ""
        cur = (cur + "\n\n" + p).strip()
    if cur:
        out.append(cur)
    return out


def build_chunks():
    chunks = []
    with zipfile.ZipFile(CWE_ZIP) as z:
        xml_name = next(n for n in z.namelist() if n.endswith(".xml"))
        raw = z.read(xml_name)
        import xml.etree.ElementTree as ET
        root = ET.fromstring(raw)
        ns = "{http://cwe.mitre.org/cwe-8}"
        for w in root.iter(ns + "Weakness"):
            wid = w.get("ID"); name = w.get("Name", "")
            desc = _strip_xml_text(w, "Description")
            ext = _strip_xml_text(w, "Extended_Description")
            mit = _strip_xml_text(w, "Potential_Mitigations")
            det = _strip_xml_text(w, "Detection_Methods")
            body = f"CWE-{wid}: {name}\nDescription: {desc}\nExtended: {ext}\nMitigations: {mit}\nDetection: {det}".strip()
            for i, c in enumerate(_chunks(body)):
                chunks.append({"id": f"cwe-{wid}-{i}", "source": "CWE", "title": f"CWE-{wid}: {name}", "url": f"https://cwe.mitre.org/data/definitions/{wid}.html",
                               "text": c, "meta": f"CWE Version 5.1 / {wid}-{i}"})
    with zipfile.ZipFile(WSTG_ZIP) as z:
        names = [n for n in z.namelist() if n.endswith(".md") and "/document/" in n and "/images/" not in n]
        for name in sorted(names):
            txt = z.read(name).decode("utf-8", "replace")
            # Drop navigation boilerplate before first heading-like substantive paragraph; keep markdown headings in text.
            lines = txt.splitlines()
            clean = []
            for ln in lines:
                if ln.strip().startswith("![") or "](./" in ln and ln.strip().startswith("!["):
                    continue
                clean.append(ln)
            txt = "\n".join(clean)
            rel = name.split("wstg-master/", 1)[-1]
            title = next((ln.lstrip("# ").strip() for ln in txt.splitlines() if ln.startswith("#")), rel)
            for i, c in enumerate(_chunks(txt)):
                chunks.append({"id": f"wstg-{rel}-{i}", "source": "OWASP WSTG", "title": title, "url": "https://github.com/OWASP/wstg/blob/master/" + rel,
                               "text": c, "meta": rel})
    return chunks


class BM25:
    def __init__(self, docs, k1=1.5, b=0.75):
        self.docs = docs; self.k1 = k1; self.b = b
        self.N = len(docs); self.df = Counter(); self.post = defaultdict(list); self.dl = []
        for i, d in enumerate(docs):
            tf = Counter(tokens(d["text"] + " " + d["title"]))
            self.dl.append(sum(tf.values()))
            for t, f in tf.items():
                self.df[t] += 1; self.post[t].append((i, f))
        self.avgdl = sum(self.dl) / max(1, self.N)

    def search(self, query, k=4):
        q = Counter(tokens(query)); scores = defaultdict(float)
        for term, qf in q.items():
            plist = self.post.get(term)
            if not plist:
                continue
            idf = math.log(1 + (self.N - self.df[term] + 0.5) / (self.df[term] + 0.5))
            for i, tf in plist:
                dl = self.dl[i]
                scores[i] += idf * tf * (self.k1 + 1) / (tf + self.k1 * (1 - self.b + self.b * dl / self.avgdl)) * (1 + math.log(1 + qf))
        best = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)[:k]
        return [(i, round(s, 3)) for i, s in best]


def load_or_build():
    if os.path.exists(INDEX):
        with gzip.open(INDEX, "rt", encoding="utf-8") as f:
            return [json.loads(l) for l in f if l.strip()]
    docs = build_chunks()
    os.makedirs(os.path.dirname(INDEX), exist_ok=True)
    with gzip.open(INDEX, "wt", encoding="utf-8") as f:
        for d in docs:
            f.write(json.dumps(d, ensure_ascii=False) + "\n")
    return docs


def main():
    if len(sys.argv) < 2 or sys.argv[1] == "build":
        docs = build_chunks()
        os.makedirs(os.path.dirname(INDEX), exist_ok=True)
        with gzip.open(INDEX, "wt", encoding="utf-8") as f:
            for d in docs:
                f.write(json.dumps(d, ensure_ascii=False) + "\n")
        print("chunks", len(docs), "bytes_gz", os.path.getsize(INDEX))
        print(Counter(d["source"] for d in docs))
        for p in (WSTG_ZIP, CWE_ZIP):
            print(os.path.basename(p), hashlib.sha256(open(p, "rb").read()).hexdigest())
        return
    if sys.argv[1] == "search":
        docs = load_or_build(); bm = BM25(docs)
        q = " ".join(sys.argv[2:]) or "SQL injection"
        for i, s in bm.search(q, 5):
            print(s, docs[i]["source"], docs[i]["title"], docs[i]["url"])


if __name__ == "__main__":
    main()
