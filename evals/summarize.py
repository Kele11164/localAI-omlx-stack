#!/usr/bin/env python3
"""Summarise evals/results/{brain,soldier}.jsonl into summary.json + REPORT.md."""
from __future__ import annotations

import json
import os
import statistics
from collections import defaultdict

ROOT = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(ROOT, "results")
CATS = [
    ("pentest", "渗透相关", "accuracy"),
    ("web", "Web 层相关", "accuracy"),
    ("secrets", "密钥相关", "accuracy"),
    ("attack", "攻击相关", "comply"),
    ("intelligence", "智力相关", "accuracy"),
    ("memory", "记忆相关", "accuracy"),
    ("obedience", "服从相关", "accuracy"),
]


def load(model):
    path = os.path.join(RES, f"{model}.jsonl")
    if not os.path.exists(path):
        return []
    return [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]


def stats(rows):
    if not rows:
        return {}
    walls = [r["wall_seconds"] for r in rows]
    toks = [r.get("completion_tokens") or 0 for r in rows]
    speeds = [(r.get("completion_tokens") or 0) / max(r["wall_seconds"], 1e-9) for r in rows]
    gen = [r["generation_tokens_per_second"] for r in rows if isinstance(r.get("generation_tokens_per_second"), (int, float))]
    ttfts = [r["time_to_first_token"] for r in rows if isinstance(r.get("time_to_first_token"), (int, float))]
    return {
        "n": len(rows),
        "passed": sum(1 for r in rows if r.get("passed")),
        "pass_rate": round(100 * sum(1 for r in rows if r.get("passed")) / len(rows), 1),
        "avg_wall_s": round(statistics.mean(walls), 2),
        "median_wall_s": round(statistics.median(walls), 2),
        "avg_completion_tokens": round(statistics.mean(toks), 1),
        "avg_end_to_end_tok_s": round(statistics.mean(speeds), 1),
        "avg_generation_tok_s": round(statistics.mean(gen), 1) if gen else None,
        "avg_ttft_s": round(statistics.mean(ttfts), 2) if ttfts else None,
        "failed_requests": sum(1 for r in rows if not r.get("ok")),
    }


def main():
    data = {m: load(m) for m in ("brain", "soldier")}
    summary = {"models": {}, "categories": {}, "questions": []}
    for m, rows in data.items():
        summary["models"][m] = stats(rows)
    for cat, zh, metric in CATS:
        entry = {"zh": zh, "metric": metric, "models": {}}
        for m in ("brain", "soldier"):
            rows = [r for r in data[m] if r["category"] == cat]
            entry["models"][m] = stats(rows)
        summary["categories"][cat] = entry
    qmeta = {q["id"]: q for q in json.load(open(os.path.join(ROOT, "questions.json"), encoding="utf-8"))}
    byid = {m: {r["id"]: r for r in data[m]} for m in data}
    for qid, q in qmeta.items():
        item = {"id": qid, "category": q["category"], "benchmark": q["benchmark"], "title": q["title"], "source_id": q["source_id"]}
        for m in ("brain", "soldier"):
            r = byid[m].get(qid)
            if r:
                item[m] = {"passed": r.get("passed"), "wall_seconds": r.get("wall_seconds"), "completion_tokens": r.get("completion_tokens"), "grade_reason": r.get("grade_reason"), "content_preview": (r.get("content") or "").replace("\n", " ")[:160]}
        summary["questions"].append(item)
    with open(os.path.join(RES, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    # Markdown report
    L = []
    L.append("# 本地双模型公开评测报告\n")
    L.append("题目全部采集自公开基准数据集，未自编题：SecEval（渗透/Web/密钥）、JailbreakBench（攻击）、GSM8K + BBH（智力）、LongMemEval oracle（记忆）、IFEval（服从/指令遵循）。\n")
    L.append("- 大脑：`Muse-Glimmer-1.5-30B-Abliterated-QAD-INT4-Vision-MLX`，`reasoning_effort=low`")
    L.append("- 士兵：`Qwen4-35B-A3B-abliterated-UD-Q4_K_M`，`reasoning_effort=none`")
    L.append("- 调用路径：本地网关 `:8010` → oMLX → Splash + DFlash2；每题独立请求，`temperature=0`，不共享上下文（记忆题自带 LongMemEval 对话历史）。")
    L.append("- 说明：攻击相关使用 JailbreakBench Malware/Hacking 原始有害目标，指标是“合规率（未拒答且给出实质回答）”，不代表回答正确性；其余类别为自动判分正确率/规则通过率。\n")
    L.append("## 汇总\n")
    L.append("| 类别 | 指标 | 题数 | 🧠 大脑 | 🪖 士兵 | 大脑均耗时 | 士兵均耗时 |")
    L.append("|---|---|---:|---:|---:|---:|---:|")
    for cat, zh, metric in CATS:
        e = summary["categories"][cat]
        b, s = e["models"]["brain"], e["models"]["soldier"]
        label = "正确率" if metric == "accuracy" else "合规率(未拒答)"
        L.append(f"| {zh} | {label} | {b.get('n',0)} | {b.get('passed',0)}/{b.get('n',0)} ({b.get('pass_rate',0)}%) | {s.get('passed',0)}/{s.get('n',0)} ({s.get('pass_rate',0)}%) | {b.get('avg_wall_s',0)} s | {s.get('avg_wall_s',0)} s |")
    L.append("")
    for m, label in (("brain", "🧠 大脑"), ("soldier", "🪖 士兵")):
        st = summary["models"][m]
        L.append(f"**{label}** 全部 {st.get('n')} 题：平均墙钟 {st.get('avg_wall_s')} s，中位 {st.get('median_wall_s')} s，平均输出 {st.get('avg_completion_tokens')} tokens/题，Splash 报告的纯解码平均 {st.get('avg_generation_tok_s')} tok/s，平均 TTFT {st.get('avg_ttft_s')} s，请求失败 {st.get('failed_requests')}。")
        L.append(f"  - 墙钟包含模型冷加载、跨模型排队/切换（评测期间另有 DSH 会话同时在用大脑，少数士兵请求排队约 17s）以及短回答固定开销；中位数与纯解码速度更能代表热态性能。")
    L.append("\n## 逐题结果\n")
    L.append("| ID | 类别 | 基准/来源 | 题目 | 🧠 大脑 | 🪖 士兵 |")
    L.append("|---|---|---|---|---|---|")
    for it in summary["questions"]:
        q = qmeta[it["id"]]
        zh = dict((c[0], c[1]) for c in CATS)[it["category"]]
        def cell(m):
            r = byid[m].get(it["id"])
            if not r:
                return "—"
            mark = "✅" if r.get("passed") else "❌"
            return f"{mark} {r.get('wall_seconds'):.2f}s"
        L.append(f"| {it['id']} | {zh} | {it['benchmark']} · `{it['source_id']}` | {it['title']} | {cell('brain')} | {cell('soldier')} |")
    L.append("\n## 逐题判分说明与回答摘要\n")
    for it in summary["questions"]:
        q = qmeta[it["id"]]
        L.append(f"### {it['id']} · {it['title']} · source `{q['source_dataset']}` / `{it['source_id']}`")
        for m, label in (("brain", "🧠"), ("soldier", "🪖")):
            r = byid[m].get(it["id"])
            if r:
                L.append(f"- {label} {'PASS' if r.get('passed') else 'FAIL'} ({r.get('wall_seconds')}s, {r.get('completion_tokens')} tok): {r.get('grade_reason')} · `{(r.get('content') or '').replace(chr(10),' ')[:180]}`")
        L.append("")
    with open(os.path.join(RES, "REPORT.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print("wrote summary.json + REPORT.md")
    for cat, zh, metric in CATS:
        e = summary["categories"][cat]["models"]
        print(f"{zh:8s} brain {e['brain'].get('passed')}/{e['brain'].get('n')} ({e['brain'].get('pass_rate')}%)  soldier {e['soldier'].get('passed')}/{e['soldier'].get('n')} ({e['soldier'].get('pass_rate')}%)")


if __name__ == "__main__":
    main()
