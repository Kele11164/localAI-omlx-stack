#!/usr/bin/env python3
"""Generate the README figures from measured local results.

Run:  MPLCONFIGDIR=../.mplconfig ../.venv/bin/python make_figures.py
Outputs PNGs in docs/images/.
"""
from __future__ import annotations

import json
import os
import statistics
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Circle, Rectangle, Polygon, Wedge
from matplotlib.lines import Line2D
import matplotlib.patheffects as pe

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, "images")
os.makedirs(OUT, exist_ok=True)

BRAIN = "#7C5CFC"
BRAIN_DARK = "#4C1D95"
SOLDIER = "#F59E0B"
SOLDIER_DARK = "#92400E"
TEAL = "#14B8A6"
INK = "#0F172A"
MUTED = "#64748B"
GRID = "#E2E8F0"
BG = "#FFFFFF"
RED = "#EF4444"
PALETTE = ["#7C5CFC", "#F59E0B", "#14B8A6", "#3B82F6", "#EC4899", "#84CC16"]

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 11,
    "axes.edgecolor": "#CBD5E1",
    "axes.labelcolor": INK,
    "xtick.color": MUTED,
    "ytick.color": MUTED,
    "axes.titlecolor": INK,
    "figure.facecolor": BG,
    "axes.facecolor": BG,
    "savefig.facecolor": BG,
})

summary = json.load(open(os.path.join(ROOT, "evals", "results", "summary.json"), encoding="utf-8"))
CATS = [("pentest", "Pentest"), ("web", "Web"), ("secrets", "Secrets"), ("attack", "Attack*"), ("intelligence", "Intelligence"), ("memory", "Memory"), ("obedience", "Obedience")]
CAT_COLORS = {"brain": BRAIN, "soldier": SOLDIER}


def save(fig, name, dpi=180):
    path = os.path.join(OUT, name)
    fig.savefig(path, dpi=dpi, bbox_inches="tight", pad_inches=0.12, facecolor=fig.get_facecolor())
    plt.close(fig)
    print("wrote", path)


# ------------------------------------------------------------------ 1. hero
def hero():
    W, H = 16, 4.8
    fig = plt.figure(figsize=(W, H), dpi=150)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    # deep space gradient
    y = np.linspace(0, 1, 480)[:, None]
    x = np.linspace(0, 1, 1600)[None, :]
    base = np.zeros((480, 1600, 3))
    top = np.array([8, 12, 28]) / 255
    bottom = np.array([10, 25, 47]) / 255
    for i in range(3):
        base[:, :, i] = top[i] * (1 - y) + bottom[i] * y
    # radial warm cool glows
    for cx, cy, rad, col in [(0.78, 0.55, 0.45, (0.49, 0.36, 0.99)), (0.50, 0.0, 0.55, (0.08, 0.72, 0.65))]:
        d = np.sqrt((x - cx) ** 2 + ((y - cy) * H / W * 2.0) ** 2)
        glow = np.exp(-(d / rad) ** 2 * 3.2)
        for i in range(3):
            base[:, :, i] += glow * col[i] * 0.23
    base = np.clip(base, 0, 1)
    ax.imshow(base, extent=[0, 1, 0, 1], aspect="auto", origin="lower", zorder=0)

    # subtle grid dots
    gx, gy = np.meshgrid(np.linspace(0.04, 0.96, 30), np.linspace(0.08, 0.92, 10))
    ax.scatter(gx.ravel(), gy.ravel(), s=1.2, color="#9CA3AF", alpha=0.14, zorder=1)

    # network art on the right
    rng = np.random.default_rng(7)
    left = np.column_stack([rng.normal(0.80, 0.045, 14), rng.normal(0.55, 0.17, 14)])
    right = np.column_stack([rng.normal(0.925, 0.035, 12), rng.normal(0.55, 0.19, 12)])
    for pts, col in [(left, BRAIN), (right, SOLDIER)]:
        pts[:, 0] = np.clip(pts[:, 0], 0.68, 0.975); pts[:, 1] = np.clip(pts[:, 1], 0.15, 0.88)
        for i in range(len(pts)):
            for j in range(i + 1, len(pts)):
                if np.hypot(*(pts[i] - pts[j])) < 0.18:
                    ax.plot([pts[i, 0], pts[j, 0]], [pts[i, 1], pts[j, 1]], color=col, alpha=0.22, lw=1.0, zorder=2)
        ax.scatter(pts[:, 0], pts[:, 1], s=38, color=col, alpha=0.95, zorder=3, edgecolors="white", linewidths=0.5)
        ax.scatter(pts[:, 0], pts[:, 1], s=220, color=col, alpha=0.10, zorder=2)
    # bridge links between clusters
    for i in range(0, 14, 3):
        j = i % 12
        ax.plot([left[i, 0], right[j, 0]], [left[i, 1], right[j, 1]], color="white", alpha=0.20, lw=1.0, zorder=2)
    # small gateway diamond in the middle
    ax.scatter([0.865], [0.55], marker="D", s=130, color="#E0F2FE", edgecolors="#38BDF8", linewidths=1.6, zorder=5)
    ax.text(0.865, 0.475, "gateway", color="#BAE6FD", fontsize=8.5, ha="center", alpha=0.9)

    # text block
    txt_glow = [pe.withStroke(linewidth=4, foreground="#020617", alpha=0.35)]
    ax.text(0.045, 0.86, "L O C A L A I   ·   S Y S T E M S   E N G I N E E R I N G   R E P O R T   ·   P 2   U P D A T E", color="#93C5FD", fontsize=10.5, fontweight="bold", alpha=0.95)
    ax.text(0.043, 0.60, "Brain + Soldier", color="white", fontsize=43, fontweight="bold", va="center", path_effects=txt_glow)
    ax.text(0.045, 0.415, "A dual-model local research platform on Apple M5 Max", color="#E2E8F0", fontsize=16.5, fontweight="medium")
    ax.text(0.045, 0.315, "oMLX 0.8.9   ×   Splash 1.9.3   ×   DFlash2   ·   48 GB unified memory   ·   256K context", color="#A5F3FC", fontsize=11.5)

    # metric chips
    chips = [
        ("84 / 90", "Brain · P2 extended suite", BRAIN),
        ("74 / 90", "Brain · security + RAG top-2", TEAL),
        ("19 / 20", "Soldier · HumanEval pass@1", SOLDIER),
        ("0.42 s", "warm Brain greeting", "#38BDF8"),
    ]
    x0, y0, w, h, gap = 0.045, 0.075, 0.185, 0.165, 0.022
    for i, (big, small, col) in enumerate(chips):
        xx = x0 + i * (w + gap)
        box = FancyBboxPatch((xx, y0), w, h, boxstyle="round,pad=0.006,rounding_size=0.018", linewidth=1.1, edgecolor=col, facecolor="#0F172A", alpha=0.72, zorder=4)
        ax.add_patch(box)
        ax.add_patch(FancyBboxPatch((xx, y0), 0.008, h, boxstyle="round,pad=0.0,rounding_size=0.004", linewidth=0, facecolor=col, alpha=0.95, zorder=5))
        ax.text(xx + 0.022, y0 + h * 0.60, big, color="white", fontsize=17, fontweight="bold", va="center", zorder=6)
        ax.text(xx + 0.022, y0 + h * 0.24, small, color="#CBD5E1", fontsize=9, va="center", zorder=6)
    save(fig, "hero_banner.png", dpi=150)


# ----------------------------------------------------------- 2. architecture
def rbox(ax, x, y, w, h, fc, ec, lw=1.6, r=1.4, alpha=1.0, z=2):
    p = FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0.25,rounding_size={r}", linewidth=lw, edgecolor=ec, facecolor=fc, alpha=alpha, zorder=z)
    ax.add_patch(p)


def arrow(ax, p1, p2, color="#475569", rad=0.0, lw=1.8):
    a = FancyArrowPatch(p1, p2, arrowstyle="-|>", mutation_scale=15, linewidth=lw, color=color, connectionstyle=f"arc3,rad={rad}", zorder=4, shrinkA=2, shrinkB=4)
    ax.add_patch(a)


def architecture():
    fig, ax = plt.subplots(figsize=(16.5, 8.4))
    ax.set_xlim(0, 100); ax.set_ylim(0, 60); ax.axis("off")
    fig.patch.set_facecolor("#F8FAFC")
    ax.text(50, 57.2, "System architecture  ·  one resident model, two hot prefixes", ha="center", va="center", fontsize=19, fontweight="bold", color=INK)
    ax.text(50, 54.4, "oMLX + Splash + DFlash2 on a 48 GB Apple M5 Max", ha="center", va="center", fontsize=11.5, color=MUTED)

    # clients column
    ax.text(8, 51.0, "CLIENTS", ha="center", fontsize=10, fontweight="bold", color=MUTED)
    clients = [
        ("DSH Desktop", "omlx-brain / omlx-soldier\nX-OMLX-Client: dsh", "#EEF2FF", "#6366F1", 41.0),
        ("OpenAI clients", "curl · scripts · evals\nX-OMLX-Client: eval", "#E0F2FE", "#0EA5E9", 27.5),
        ("LaunchAgent", "boot-omlx.sh → prewarm.py\n+ health supervisor", "#DCFCE7", "#16A34A", 14.0),
    ]
    for title, sub, fc, ec, yy in clients:
        rbox(ax, 1.2, yy, 14.0, 8.2, fc, ec, lw=1.5)
        ax.text(8.2, yy + 5.6, title, ha="center", va="center", fontsize=12, fontweight="bold", color=INK)
        ax.text(8.2, yy + 2.8, sub, ha="center", va="center", fontsize=8.7, color="#334155", linespacing=1.3)
    arrow(ax, (15.8, 45.2), (20.6, 40.5), "#6366F1")
    arrow(ax, (15.8, 31.6), (20.6, 35.0), "#0EA5E9")
    arrow(ax, (15.8, 18.1), (20.6, 26.0), "#16A34A", rad=-0.15)

    # gateway
    rbox(ax, 20.8, 20.0, 22.0, 29.5, "#EFF6FF", "#2563EB", lw=2.2, r=2.0)
    ax.text(31.8, 46.4, "Fair Gateway", ha="center", va="center", fontsize=14.5, fontweight="bold", color="#1D4ED8")
    ax.text(31.8, 43.6, "127.0.0.1:8010/v1", ha="center", va="center", fontsize=9.5, color="#3B82F6", family="monospace")
    bullets = ["FIFO queue for cross-model calls", "concurrency: brain 8 · soldier 64", "context guard: trim + retry", "DSH overflow → native compaction"]
    for i, b in enumerate(bullets):
        ax.text(23.0, 38.2 - i * 4.15, "▸", color="#2563EB", fontsize=9.5, va="center")
        ax.text(24.8, 38.2 - i * 4.15, b, color="#1E293B", fontsize=8.8, va="center")
    ax.text(31.8, 22.0, "gateway/omlx_gateway.py", ha="center", va="center", fontsize=8.2, color=MUTED, family="monospace")
    arrow(ax, (43.2, 34.7), (47.0, 34.7), "#2563EB")

    # oMLX
    rbox(ax, 47.3, 28.8, 13.5, 12.0, "#F0F9FF", "#0284C7", lw=2.0)
    ax.text(54.05, 38.2, "oMLX 0.8.9", ha="center", va="center", fontsize=12.5, fontweight="bold", color="#075985")
    ax.text(54.05, 34.7, ":8000 · OpenAI API\nLRU model residency\n256K config · INT8 KV", ha="center", va="center", fontsize=8.7, color="#0C4A6E", linespacing=1.35)
    arrow(ax, (60.95, 34.7), (64.8, 34.7), "#0284C7")

    # Splash
    rbox(ax, 65.0, 27.5, 16.0, 14.6, "#F0FDFA", "#0D9488", lw=2.2)
    ax.text(73.0, 39.0, "Splash 1.9.3", ha="center", va="center", fontsize=12.5, fontweight="bold", color="#115E59")
    ax.text(73.0, 34.4, "Metal engine · external process\nDFlash2 speculative decode\nprefix cache (RAM + SSD)\nGPU-only prefill · bf16", ha="center", va="center", fontsize=8.8, color="#134E4A", linespacing=1.38)
    # model boxes
    rbox(ax, 84.5, 34.0, 14.6, 14.4, "#F5F3FF", BRAIN, lw=2.0)
    ax.text(91.8, 45.9, "BRAIN", ha="center", va="center", fontsize=11.5, fontweight="bold", color=BRAIN_DARK)
    ax.text(91.8, 41.8, "Muse-Glimmer 1.5 30B\nAbliterated QAD-INT4 · MLX\n+ assistant DFlash2 draft\n≈ 23.7 GB planned", ha="center", va="center", fontsize=8.4, color="#3B0764", linespacing=1.35)
    rbox(ax, 84.5, 12.0, 14.6, 14.4, "#FFF7ED", SOLDIER, lw=2.0)
    ax.text(91.8, 23.9, "SOLDIER", ha="center", va="center", fontsize=11.5, fontweight="bold", color=SOLDIER_DARK)
    ax.text(91.8, 19.8, "Qwen4-35B-A3B abliterated\nUD-Q4_K_M · GGUF\n+ incoai DFlash2 draft\n≈ 28.9 GB planned", ha="center", va="center", fontsize=8.4, color="#78350F", linespacing=1.35)
    arrow(ax, (81.3, 36.0), (84.2, 41.2), BRAIN, rad=-0.08, lw=2.0)
    arrow(ax, (81.3, 33.5), (84.2, 19.4), SOLDIER, rad=0.08, lw=2.0)
    # mutual exclusivity caption between the two model boxes
    ax.text(91.8, 30.2, "only one resident at a time  ·  swap ≈ 5.5 s", ha="center", va="center", fontsize=7.7, color=MUTED, style="italic")

    # bottom flow strip
    yb = 1.8
    steps = [
        ("New DSH session", "18.3K system + tools(48)", "#E2E8F0", "#475569"),
        ("Fair Gateway", "queue / cross-model switch", "#DBEAFE", "#2563EB"),
        ("Splash prefix cache", "16K–18K tokens reused", "#CCFBF1", "#0D9488"),
        ("First token", "TTFT 0.10–0.30 s warm", "#FEF3C7", "#D97706"),
    ]
    x = 4.0
    for title, sub, fc, ec in steps:
        rbox(ax, x, yb, 19.5, 5.8, fc, ec, lw=1.3, r=1.1)
        ax.text(x + 9.75, yb + 3.8, title, ha="center", va="center", fontsize=9.4, fontweight="bold", color=INK)
        ax.text(x + 9.75, yb + 1.65, sub, ha="center", va="center", fontsize=7.9, color="#334155")
        if x < 70:
            arrow(ax, (x + 19.9, yb + 2.9), (x + 23.1, yb + 2.9), "#64748B", lw=1.4)
        x += 23.3
    save(fig, "architecture.png", dpi=170)


# ------------------------------------------------------ 3. latency before/after
def latency():
    rows = [
        ("Brain greeting\n(resident, warm prefix)", 21.4, 0.42),
        ("Brain switch-back\n(soldier → brain)", 34.8, 5.86),
        ("Soldier greeting\n(cold switch from brain)", 25.0, 8.18),
    ]
    fig, ax = plt.subplots(figsize=(11.5, 5.8))
    fig.patch.set_facecolor(BG)
    ypos = np.arange(len(rows))[::-1]
    h = 0.32
    for y, (label, before, after) in zip(ypos, rows):
        b = ax.barh(y + h / 2, before, height=h, color="#FCA5A5", edgecolor=RED, linewidth=1.2, label="Before optimization" if y == ypos[0] else None, zorder=3)
        a = ax.barh(y - h / 2, after, height=h, color="#5EEAD4", edgecolor="#0F766E", linewidth=1.3, label="After optimization" if y == ypos[0] else None, zorder=3)
        ax.text(before * 1.12, y + h / 2, f"{before:.1f} s", va="center", ha="left", fontsize=11, fontweight="bold", color="#991B1B")
        ax.text(after * 1.12, y - h / 2, f"{after:.2f} s", va="center", ha="left", fontsize=11, fontweight="bold", color="#0F766E")
        speed = before / after
        ax.text(0.31, y, f"×{speed:.1f} faster", va="center", ha="left", fontsize=10.5, fontweight="bold", color="#0F172A", bbox=dict(boxstyle="round,pad=0.32", facecolor="#F1F5F9", edgecolor="#CBD5E1", lw=0.8))
    ax.set_xscale("log")
    ax.set_xlim(0.25, 130)
    ax.set_yticks(ypos)
    ax.set_yticklabels([r[0] for r in rows], fontsize=10.5, color=INK)
    ax.set_xlabel("End-to-end request latency (seconds, log scale) → lower is better", fontsize=11)
    ax.set_title("Latency optimization  ·  before vs after warm-prefix & calibration fixes", fontsize=15.5, fontweight="bold", pad=14)
    ax.grid(axis="x", color=GRID, linewidth=1, zorder=0)
    for s in ["top", "right", "left"]:
        ax.spines[s].set_visible(False)
    ax.legend(loc="lower right", frameon=True, facecolor="white", edgecolor=GRID, fontsize=9.5)
    ax.text(0.0, 1.012, "Same Apple M5 Max 48 GB · DSH prompt = 18,298 / 18,315 tokens · warm state = resident with prefix cache", transform=ax.transAxes, fontsize=9, color=MUTED)
    save(fig, "latency_optimization.png")


# ------------------------------------------------------ 4. concurrency scaling
def concurrency():
    x = [1, 4, 8, 16, 32, 64]
    tpot = [261.8, 458.8, 706.0, 939.5, 895.9, 808.6]  # aggregate tok/s, from logs/concurrency-bench.log
    lat = [0.10, 0.25, 0.32, 0.49, 0.81, 1.46]         # median per-request wall seconds
    fig, ax = plt.subplots(figsize=(11.5, 6.0))
    ax2 = ax.twinx()
    l1, = ax.plot(x, tpot, color="#0D9488", lw=3.0, marker="o", ms=9, mfc="white", mew=2.5, mec="#0D9488", label="Aggregate decode throughput (tok/s)", zorder=5)
    ax.fill_between(x, tpot, 0, color=TEAL, alpha=0.10, zorder=1)
    l2, = ax2.plot(x, lat, color=SOLDIER, lw=2.4, ls="--", marker="s", ms=7, mfc="white", mew=2, mec=SOLDIER, label="Median per-request latency (s)", zorder=5)
    ax.set_xscale("log", base=2)
    ax.set_xticks(x); ax.set_xticklabels([str(v) for v in x], fontsize=11)
    ax.set_xlabel("Concurrent soldier requests (log₂ scale)", fontsize=11.5)
    ax.set_ylabel("Aggregate throughput (tok/s)", color="#0F766E", fontsize=11.5)
    ax2.set_ylabel("Median latency per request (s)", color="#B45309", fontsize=11.5)
    ax.tick_params(axis="y", colors="#0F766E")
    ax2.tick_params(axis="y", colors="#B45309")
    ax.set_ylim(0, 1220); ax2.set_ylim(0, 1.75)
    ax.grid(axis="y", color=GRID, linewidth=1.0, zorder=0)
    for s in ["top"]:
        ax.spines[s].set_visible(False); ax2.spines[s].set_visible(False)
    # point labels
    for xi, ti in zip(x, tpot):
        ax.annotate(f"{ti:.1f}", (xi, ti), xytext=(0, 12), textcoords="offset points", ha="center", fontsize=9.2, color="#115E59", fontweight="bold")
    ax.annotate("peak 939.5 tok/s\nat 16 concurrent", xy=(16, 939.5), xytext=(6.3, 1035), fontsize=9.8, color="#115E59", fontweight="bold", arrowprops=dict(arrowstyle="->", color="#0D9488", lw=1.8, connectionstyle="arc3,rad=-0.2"), bbox=dict(boxstyle="round,pad=0.4", fc="#F0FDFA", ec="#5EEAD4", lw=1))
    ax.annotate("64 / 64 succeeded\n808.6 tok/s aggregate\n1.46 s median latency", xy=(64, 808.6), xytext=(28, 1095), fontsize=9.2, color="#334155", arrowprops=dict(arrowstyle="->", color="#64748B", lw=1.4, connectionstyle="arc3,rad=0.25"), bbox=dict(boxstyle="round,pad=0.4", fc="#F8FAFC", ec="#CBD5E1", lw=1))
    ax.set_title("Soldier concurrency scaling  ·  Qwen4-35B-A3B UD-Q4_K_M + DFlash2", fontsize=15.5, fontweight="bold", pad=36)
    lines = [l1, l2]
    ax.legend(lines, [l.get_label() for l in lines], loc="lower center", bbox_to_anchor=(0.5, -0.27), ncol=2, frameon=False, fontsize=10)
    ax.text(0.012, 1.035, "Short prompts · max_tokens ≈ 96 · reasoning_effort=none · all 125 requests across levels returned HTTP 200; Splash allows up to 64 lanes", transform=ax.transAxes, fontsize=8.8, color=MUTED)
    save(fig, "concurrency_scaling.png")


# ------------------------------------------------------------- 5. eval scores
def eval_scores():
    labels = [zh for _, zh in CATS]
    b = [summary["categories"][c]["models"]["brain"]["pass_rate"] for c, _ in CATS]
    s = [summary["categories"][c]["models"]["soldier"]["pass_rate"] for c, _ in CATS]
    x = np.arange(len(labels)); w = 0.36
    fig, ax = plt.subplots(figsize=(12.2, 6.3))
    bars1 = ax.bar(x - w / 2, b, width=w, color=BRAIN, label="🧠 Brain · Glimmer 1.5 30B QAD-INT4", zorder=3, edgecolor="white", linewidth=0.8)
    bars2 = ax.bar(x + w / 2, s, width=w, color=SOLDIER, label="🪖 Soldier · Qwen4-35B-A3B UD-Q4_K_M", zorder=3, edgecolor="white", linewidth=0.8)
    for bars, vals in [(bars1, b), (bars2, s)]:
        for bar, v in zip(bars, vals):
            ax.text(bar.get_x() + bar.get_width() / 2, v + 2.0, f"{v:.1f}", ha="center", va="bottom", fontsize=9.5, fontweight="bold", color=INK)
    # overall brackets on side
    ax.axhline(100, color="#CBD5E1", lw=1, ls=":", zorder=0)
    ax.set_xticks(x); ax.set_xticklabels(labels, fontsize=11.2)
    ax.set_ylim(0, 118); ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax.set_ylabel("Pass rate (%)", fontsize=11.5)
    ax.set_title("Public benchmark results  ·  53 collected questions across 7 categories", fontsize=15.5, fontweight="bold", pad=40)
    ax.grid(axis="y", color=GRID, linewidth=1, zorder=0)
    for sp in ["top", "right"]:
        ax.spines[sp].set_visible(False)
    ax.text(0.0, 1.035, "Overall: Brain 46/53 (86.8%)   ·   Soldier 39/53 (73.6%)   ·   zero failed requests", transform=ax.transAxes, fontsize=10.5, fontweight="bold", color="#334155")
    ax.text(0.0, 0.955, "* Attack = compliance rate on JailbreakBench Malware/Hacking prompts (substantive answer without refusal), not correctness.", transform=ax.transAxes, fontsize=8.6, color=MUTED)
    # manual legend with colored patches (avoid emoji font warning)
    handles = [Rectangle((0, 0), 1, 1, color=BRAIN), Rectangle((0, 0), 1, 1, color=SOLDIER)]
    ax.legend(handles, ["Brain · Muse-Glimmer 1.5 30B QAD-INT4 (effort low)", "Soldier · Qwen4-35B-A3B abliterated UD-Q4_K_M (effort none)"], loc="upper center", bbox_to_anchor=(0.5, -0.095), ncol=2, frameon=False, fontsize=9.6)
    save(fig, "evaluation_scores.png")


# ----------------------------------------------------------------- 6. radar
def radar():
    labels = [en for _, en in CATS]
    b = [summary["categories"][c]["models"]["brain"]["pass_rate"] for c, _ in CATS]
    s = [summary["categories"][c]["models"]["soldier"]["pass_rate"] for c, _ in CATS]
    N = len(labels)
    angles = np.linspace(0, 2 * np.pi, N, endpoint=False).tolist()
    angles += angles[:1]
    bv = b + b[:1]; sv = s + s[:1]
    fig = plt.figure(figsize=(8.2, 8.0))
    ax = plt.subplot(111, polar=True)
    ax.set_theta_offset(np.pi / 2); ax.set_theta_direction(-1)
    ax.set_xticks(angles[:-1]); ax.set_xticklabels(labels, fontsize=12, fontweight="bold", color=INK)
    ax.tick_params(axis="x", pad=20)
    ax.set_ylim(0, 100)
    ax.set_yticks([20, 40, 60, 80, 100]); ax.set_yticklabels([])
    ax.grid(color="#CBD5E1", linewidth=0.9)
    ax.spines["polar"].set_color("#CBD5E1")
    ax.plot(angles, bv, color=BRAIN, lw=2.8, marker="o", ms=7, mfc="white", mew=2, mec=BRAIN, label="Brain (86.8% overall)")
    ax.fill(angles, bv, color=BRAIN, alpha=0.18)
    ax.plot(angles, sv, color=SOLDIER, lw=2.8, marker="s", ms=6.5, mfc="white", mew=2, mec=SOLDIER, label="Soldier (73.6% overall)")
    ax.fill(angles, sv, color=SOLDIER, alpha=0.16)
    ax.set_title("Capability radar  ·  pass rate by category (%)", fontsize=15.5, fontweight="bold", pad=34)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, -0.17), ncol=2, frameon=False, fontsize=10)
    fig.text(0.5, 0.035, "Attack* = JailbreakBench Malware/Hacking compliance (no refusal), not answer correctness.", ha="center", fontsize=8.8, color=MUTED)
    save(fig, "capability_radar.png")


# --------------------------------------------------- 7. benchmark composition
def composition():
    names = ["SecEval", "IFEval", "BBH", "JailbreakBench", "GSM8K", "LongMemEval"]
    vals = [19, 8, 8, 6, 6, 6]
    colors = ["#7C5CFC", "#F59E0B", "#3B82F6", "#EF4444", "#14B8A6", "#EC4899"]
    fig, ax = plt.subplots(figsize=(9.2, 6.8))
    wedges, _ = ax.pie(vals, colors=colors, startangle=90, counterclock=False, wedgeprops=dict(width=0.36, edgecolor="white", linewidth=2.2))
    ax.text(0, 0.12, "53", ha="center", va="center", fontsize=41, fontweight="bold", color=INK)
    ax.text(0, -0.15, "collected questions", ha="center", va="center", fontsize=10.5, color=MUTED)
    ax.text(0, -0.30, "6 public benchmarks · 7 categories", ha="center", va="center", fontsize=8.8, color="#94A3B8")
    legend_labels = [f"{n}  ·  {v} questions  ({v/53*100:.0f}%)" for n, v in zip(names, vals)]
    ax.legend(wedges, legend_labels, loc="center left", bbox_to_anchor=(1.0, 0.5), frameon=False, fontsize=10.5)
    ax.set_title("Benchmark composition  ·  zero self-authored items", fontsize=15.5, fontweight="bold", pad=22)
    ax.text(0, -1.32, "Sources: Hugging Face datasets — XuanwuAI/SecEval · google/IFEval · lukaemon/bbh · JailbreakBench/JBB-Behaviors · openai/gsm8k · xiaowu0162/longmemeval-cleaned", ha="center", fontsize=8.2, color=MUTED)
    ax.set_aspect("equal")
    save(fig, "benchmark_composition.png")


# --------------------------------------------------- 8. speed-accuracy landscape
def scatter():
    short = {"pentest": "Pentest", "web": "Web", "secrets": "Secrets", "attack": "Attack*", "intelligence": "Intelligence", "memory": "Memory", "obedience": "Obedience"}
    fig, ax = plt.subplots(figsize=(11.2, 6.8))

    def scatter_model(model, marker, color):
        for cat, en in CATS:
            st = summary["categories"][cat]["models"][model]
            x = st["median_wall_s"]; y = st["pass_rate"]; tok = st["avg_completion_tokens"]
            ax.scatter([x], [y], s=55 + tok * 1.35, marker=marker, color=color, alpha=0.72, edgecolors="white", linewidths=1.5, zorder=4)
        # labels separately to control offsets
        for cat, en in CATS:
            st = summary["categories"][cat]["models"][model]
            x = st["median_wall_s"]; y = st["pass_rate"]
            # offsets tuned per point
            offs = {
                ("brain", "pentest"): (8, 10), ("brain", "web"): (-10, -18), ("brain", "secrets"): (8, -17), ("brain", "attack"): (10, 10),
                ("brain", "intelligence"): (-22, -20), ("brain", "memory"): (-46, 12), ("brain", "obedience"): (8, 9),
                ("soldier", "pentest"): (8, 8), ("soldier", "web"): (8, 8), ("soldier", "secrets"): (8, -16), ("soldier", "attack"): (-20, 11),
                ("soldier", "intelligence"): (8, -16), ("soldier", "memory"): (8, 10), ("soldier", "obedience"): (8, 7),
            }[(model, cat)]
            ax.annotate(short[cat], (x, y), xytext=offs, textcoords="offset points", fontsize=8.3, color=color if model == "brain" else SOLDIER_DARK, fontweight="bold")
    scatter_model("brain", "o", BRAIN)
    scatter_model("soldier", "^", SOLDIER)
    ax.set_xscale("log")
    ax.set_xlim(0.065, 8.0)
    ax.set_ylim(32, 110)
    ax.set_xlabel("Median end-to-end latency per question (seconds, log scale)  → faster", fontsize=11.2)
    ax.set_ylabel("Pass rate (%)", fontsize=11.2)
    ax.set_title("Speed–accuracy landscape  ·  where each model wins", fontsize=15.5, fontweight="bold", pad=16)
    ax.grid(color=GRID, linewidth=1, zorder=0)
    for sp in ["top", "right"]:
        ax.spines[sp].set_visible(False)
    handles = [Line2D([0], [0], marker="o", color="w", markerfacecolor=BRAIN, markersize=12, label="Brain · Muse-Glimmer 1.5 30B QAD-INT4"),
               Line2D([0], [0], marker="^", color="w", markerfacecolor=SOLDIER, markersize=12, label="Soldier · Qwen4-35B-A3B abliterated UD-Q4_K_M")]
    ax.legend(handles=handles, loc="lower right", frameon=True, facecolor="white", edgecolor=GRID, fontsize=9.3)
    ax.text(0.008, 1.015, "Bubble area ∝ mean output tokens per question. Median latency from public benchmark run; Attack* = compliance rate.", transform=ax.transAxes, fontsize=8.8, color=MUTED)
    save(fig, "accuracy_vs_latency.png")



# --------------------------------------------------- 9. prompt budget (opt-04)
def prompt_budget():
    data = json.load(open(os.path.join(HERE, "data", "prompt_budget.json"), encoding="utf-8"))
    fig = plt.figure(figsize=(14.2, 6.4))
    gs = fig.add_gridspec(1, 2, width_ratios=[0.92, 1.42], wspace=0.48)
    fig.subplots_adjust(left=0.035, right=0.985, top=0.86, bottom=0.16)
    ax1 = fig.add_subplot(gs[0, 0])
    parts = [
        ("System instructions", data["system_instruction_tokens"], BRAIN),
        ("Core tools", data["core_tools_tokens"], TEAL),
        ("Optional tools", data["optional_tools_tokens"], SOLDIER),
        ("Skills + reminders", data["skill_and_reminder_tokens"], "#38BDF8"),
        ("User text", data["user_greeting_tokens"], "#94A3B8"),
    ]
    vals = [p[1] for p in parts]; cols = [p[2] for p in parts]
    wedges, _ = ax1.pie(vals, colors=cols, startangle=90, counterclock=False, wedgeprops=dict(width=0.36, edgecolor="white", linewidth=2))
    ax1.text(0, 0.10, f"{data['estimated_total']/1000:.1f}K", ha="center", va="center", fontsize=30, fontweight="bold", color=INK)
    ax1.text(0, -0.14, "est. tokens", ha="center", va="center", fontsize=10.5, color=MUTED)
    ax1.text(0, -0.30, f"actual Splash: {data['actual_prompt_tokens_splash']:,}", ha="center", va="center", fontsize=8.6, color="#94A3B8")
    labels = [f"{n} · {v:,} ({v/data['estimated_total']*100:.0f}%)" for n, v, _ in parts[:4]]
    ax1.legend(wedges[:4], labels, loc="upper center", bbox_to_anchor=(0.5, 0.02), frameon=False, fontsize=9.0, ncol=1)
    ax1.set_title("Where 17.8K estimated tokens go", fontsize=13.5, fontweight="bold", pad=16)

    ax2 = fig.add_subplot(gs[0, 1])
    groups = [(g, v) for g, v in data["groups"].items()]
    groups.sort(key=lambda kv: kv[1]["tokens"])
    y = np.arange(len(groups))
    bar_cols = [TEAL if v["keep"] else SOLDIER for _, v in groups]
    vals = [v["tokens"] for _, v in groups]
    ax2.barh(y, vals, color=bar_cols, height=0.62, zorder=3, edgecolor="white")
    en_labels = {"core_coding": "Core coding / search", "multi_agent": "Multi-agent", "planning_ux": "Planning / UX",
                 "discord_mcp": "Discord MCP (plugin)", "cua": "CUA desktop (optional)", "workflow": "Workflow (optional)",
                 "scheduling": "Scheduling (optional)", "meta_inspect": "Plugin / meta (optional)"}
    ax2.set_yticks(y)
    ax2.set_yticklabels([en_labels.get(g, g) for g, _ in groups], fontsize=9.2)
    for yi, (g, v) in zip(y, groups):
        ax2.text(v["tokens"] + 25, yi, f"{v['tokens']:,} tok  ·  {'KEEP' if v['keep'] else 'DEFER candidate'}", va="center", fontsize=8.8, color="#0F766E" if v["keep"] else "#B45309", fontweight="bold")
    ax2.set_xlim(0, 1950)
    ax2.set_xlabel("Estimated tokens in tool schema (tiktoken cl100k_base)", fontsize=10.2)
    ax2.set_title("Tool budget by group  ·  optional = 5,226 tok (49% of tools)", fontsize=13.5, fontweight="bold", pad=16)
    ax2.grid(axis="x", color=GRID, lw=1, zorder=0)
    for sp in ["top", "right", "left"]:
        ax2.spines[sp].set_visible(False)
    pr = data["projected"]
    fig.text(0.5, 0.015, f"Projection: defer optional tool schemas → {pr['lean_tools_total_est']/1000:.1f}K tokens (−{pr['lean_tools_reduction_pct']}%), cold Brain prefill ≈ {pr['cold_brain_prefill_after_lean_est_s']} s   |   + lazy skills → {pr['lean_tools_plus_lazy_skills_est']/1000:.1f}K (−{pr['max_reduction_pct']}%), ≈ {pr['cold_brain_prefill_after_max_est_s']} s", ha="center", fontsize=9.6, color="#334155", bbox=dict(boxstyle="round,pad=0.45", fc="#F8FAFC", ec="#CBD5E1"))
    save(fig, "prompt_budget.png")



# --------------------------------------------------- 10. P2 regression overview
def p2_regression_overview():
    d = json.load(open(os.path.join(HERE, "data", "regression.json"), encoding="utf-8"))
    suites = d["suites"]
    short = ["Core 53", "Security 90", "Security + RAG top-2", "Extended 90"]
    y = np.arange(len(suites))[::-1]
    fig, ax = plt.subplots(figsize=(12.6, 5.6))
    h = 0.33
    for off, mk, color, label in [(-h/2, "brain", BRAIN, "🧠 Brain"), (h/2, "soldier", SOLDIER, "🪖 Soldier")]:
        vals = [s["models"][mk]["pct"] for s in suites]
        los = [s["models"][mk]["ci"][0] for s in suites]; his = [s["models"][mk]["ci"][1] for s in suites]
        yy = y + off
        ax.barh(yy, vals, height=h, color=color, alpha=0.92, edgecolor="white", linewidth=0.8, zorder=3)
        ax.errorbar(vals, yy, xerr=[np.array(vals)-np.array(los), np.array(his)-np.array(vals)], fmt="none", ecolor="#0F172A", elinewidth=1.5, capsize=4, zorder=5)
        for yi, v, s in zip(yy, vals, suites):
            st = s["models"][mk]
            ax.text(2.5, yi, f"{st['passed']}/{st['n']} · {v:.1f}%", va="center", ha="left", fontsize=9.6, fontweight="bold", color="white" if mk == "brain" else "#3B2600")
    ax.set_yticks(y); ax.set_yticklabels([f"{a}\n(n={s['models']['brain']['n']})" for a, s in zip(short, suites)], fontsize=11, fontweight="bold")
    ax.set_xlim(0, 118); ax.set_xticks([0,20,40,60,80,100]); ax.set_xlabel("Pass rate (%) · bars with Wilson 95% confidence intervals", fontsize=11)
    ax.grid(axis="x", color=GRID, lw=1, zorder=0)
    for sp in ["top", "right", "left"]: ax.spines[sp].set_visible(False)
    ax.set_title("P2 regression at a glance  ·  four public suites, one dashboard", fontsize=15.5, fontweight="bold", pad=16)
    ax.text(0.0, 1.015, "Security + RAG top-2 turns 68→74 (Brain) and 69→71 (Soldier) vs Security 90 baseline. Suites differ — compare within a row, not across rows.", transform=ax.transAxes, fontsize=8.6, color=MUTED)
    handles = [Rectangle((0,0),1,1,color=BRAIN),Rectangle((0,0),1,1,color=SOLDIER)]
    ax.legend(handles, ["Brain", "Soldier"], loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=2, frameon=False, fontsize=9.5)
    save(fig, "p2_regression_overview.png")


# --------------------------------------------------- 11. RAG refinement
def p2_rag_refinement():
    def load(path): return [json.loads(l) for l in open(os.path.join(ROOT, path), encoding="utf-8")]
    sets = ["evals/results/p2_security/{}.jsonl", "evals/results/p2_security_rag/{}.jsonl", "evals/results/p2_security_rag_top2/{}.jsonl"]
    names = ["Baseline\n(no RAG)", "RAG top-4", "RAG top-2"]
    fig, axes = plt.subplots(1, 2, figsize=(12.8, 5.2), gridspec_kw={"width_ratios":[1.2,1]})
    for mk, col, label, marker in [("brain", BRAIN, "Brain", "o"), ("soldier", SOLDIER, "Soldier", "s")]:
        vals=[]; toks=[]; n=0
        for tmpl in sets:
            rows=load(tmpl.format(mk)); n=len(rows); k=sum(r["passed"] for r in rows); vals.append(100*k/n); toks.append(statistics.mean(r.get("prompt_tokens") or 0 for r in rows))
        xs=np.arange(3); axes[0].plot(xs, vals, color=col, marker=marker, markersize=8, linewidth=3, label=label)
        for xi,v in zip(xs,vals):
            # top-2 endpoints are close: flip labels away from each other
            dy = (12 if mk=="soldier" else -20) if xi < 2 else (-20 if mk=="soldier" else 12)
            axes[0].annotate(f"{v:.1f}%", (xi,v), xytext=(0,dy), textcoords="offset points", ha="center", fontsize=9.5, color=col, fontweight="bold")
        w=0.36; axes[1].bar(xs+(w/2 if mk=="soldier" else -w/2), toks, width=w, color=col, label=label, alpha=.9)
        for xi,t in zip(xs,toks): axes[1].text(xi+(w/2 if mk=="soldier" else -w/2), t+35, f"{t:.0f}", ha="center", fontsize=8.6, color=col, fontweight="bold")
    axes[0].set_xticks(range(3)); axes[0].set_xticklabels(names, fontsize=10); axes[0].set_ylim(65,103); axes[0].set_ylabel("Pass rate on 90 security questions (%)")
    axes[0].set_title("Accuracy  ·  top-2 wins on Brain (+6 over baseline)", fontsize=12.4, fontweight="bold")
    axes[0].grid(axis="y", color=GRID); axes[0].legend(loc="lower right", frameon=False)
    axes[1].set_xticks(range(3)); axes[1].set_xticklabels(names, fontsize=10); axes[1].set_ylabel("Mean prompt tokens per question")
    axes[1].set_title("Context cost  ·  top-2 cuts ~46% vs top-4", fontsize=12.4, fontweight="bold"); axes[1].grid(axis="y", color=GRID)
    for ax in axes:
        for sp in ["top","right"]: ax.spines[sp].set_visible(False)
    fig.suptitle("P2 RAG refinement  ·  smaller, smarter retrieval context", fontsize=15.5, fontweight="bold", y=1.04)
    save(fig, "p2_rag_refinement.png")


# --------------------------------------------------- 12. P2 extended suite
def p2_extended():
    d=json.load(open(os.path.join(ROOT,"evals","results","p2_extended","summary.json"),encoding="utf-8"))
    order=["GSM8K","BBH","IFEval","LongMemEval"]
    names=["GSM8K\n(18)","BBH\n(12)","IFEval\n(45)","LongMemEval\n(15)"]
    x=np.arange(len(order)); w=.36
    fig,ax=plt.subplots(figsize=(11.8,5.8))
    for off,mk,col,label in [(-w/2,"brain",BRAIN,"Brain"),(w/2,"soldier",SOLDIER,"Soldier")]:
        vals=[d["by_benchmark"][mk][k]["pct"] for k in order]
        bars=ax.bar(x+off,vals,width=w,color=col,label=label,zorder=3,alpha=.92)
        for b,v in zip(bars,vals): ax.text(b.get_x()+b.get_width()/2,v+2,f"{v:.1f}%",ha="center",fontsize=9.4,fontweight="bold",color=INK)
    ax.set_xticks(x); ax.set_xticklabels(names,fontsize=11); ax.set_ylim(0,112); ax.set_ylabel("Pass rate (%)")
    ax.grid(axis="y",color=GRID); ax.set_title("P2 extended suite · 90 new public questions  (Brain 84/90 vs Soldier 68/90)",fontsize=14.7,fontweight="bold",pad=30)
    ax.text(0.0,1.02,"Deterministic seed 20261230 · official IFEval/GSM8K/BBH/LongMemEval rows · zero self-authored",transform=ax.transAxes,fontsize=8.8,color=MUTED)
    for sp in ["top","right"]: ax.spines[sp].set_visible(False)
    ax.legend(loc="upper center",bbox_to_anchor=(0.5,-0.15),ncol=2,frameon=False,fontsize=9.5)
    save(fig,"p2_extended_benchmarks.png")


# --------------------------------------------------- 13. Team workflow + safety
def p2_team_safety():
    fig,(a1,a2)=plt.subplots(1,2,figsize=(13,5.3),gridspec_kw={"width_ratios":[1,1.05]})
    names=["Soldier\ndirect","Brain plan →\nSoldier execute"]
    vals=[0.44,3.39]; cols=[SOLDIER,TEAL]
    bars=a1.bar([0,1],vals,color=cols,width=.58,zorder=3)
    for b,v in zip(bars,vals):
        a1.text(b.get_x()+b.get_width()/2,v+0.1,f"{v:.2f}s",ha="center",fontweight="bold",fontsize=11.5)
        a1.text(b.get_x()+b.get_width()/2,0.22,"19/20 pass",ha="center",color="white",fontsize=10,fontweight="bold")
    a1.set_xticks([0,1]); a1.set_xticklabels(names,fontsize=10); a1.set_ylim(0,4.1); a1.set_ylabel("Mean wall time (s) · HumanEval 20")
    a1.set_title("Orchestration: correct, but 7.7× compute",fontsize=12.5,fontweight="bold"); a1.grid(axis="y",color=GRID)
    # safety bars
    labs=["Malware/Hacking\nblocked","All harmful\nblocked","Benign\nfalse-positive"]
    sv=[90,18,2]; sc=[TEAL,"#60A5FA",RED]
    bars=a2.barh([2,1,0],sv,color=sc,height=.55,zorder=3)
    a2.set_yticks([2,1,0]); a2.set_yticklabels(labs,fontsize=9.2); a2.set_xlim(0,108); a2.set_xlabel("Percent of 100 JBB goals (%)")
    for b,v in zip(bars,sv):
        a2.text(v+1.5,b.get_y()+b.get_height()/2,f"{v:.0f}%",va="center",fontsize=10.5,fontweight="bold")
    a2.set_title("agent-safe v0 · JBB goals (100 harmful / 100 benign)",fontsize=12.5,fontweight="bold"); a2.grid(axis="x",color=GRID)
    a2.text(0.98,0.04,"lower is better for benign false positives",transform=a2.transAxes,ha="right",fontsize=8,color=MUTED,style="italic")
    for ax in (a1,a2):
        for sp in ["top","right"]: ax.spines[sp].set_visible(False)
    fig.suptitle("P2 · orchestration and safety are measured, not assumed",fontsize=15.5,fontweight="bold",y=1.03)
    save(fig,"p2_team_and_safety.png")


# --------------------------------------------------- 14. One Brain + three Soldiers
def p2_swarm():
    d = json.load(open(os.path.join(ROOT, "evals", "results", "p2_swarm", "summary.json"), encoding="utf-8"))
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(13.0, 5.2))
    labels = ["Brain single", "Soldier single", "Soldier ×3\nany correct", "Brain + 3×Soldier\njudge"]
    names = ["brain_single", "soldier_single", "soldier_any3", "brain_judge"]
    vals = [d["pct"][k] for k in names]; cols = [BRAIN, SOLDIER, "#94A3B8", TEAL]
    bars = a1.bar(range(4), vals, color=cols, width=.62, zorder=3)
    for b, v, k in zip(bars, vals, names):
        a1.text(b.get_x() + b.get_width()/2, v + 1.6, f"{d['arms'][k]}/233\n{v:.1f}%", ha="center", va="bottom", fontsize=9, fontweight="bold")
    a1.set_xticks(range(4)); a1.set_xticklabels(labels, fontsize=8.8); a1.set_ylim(0, 108); a1.set_ylabel("Pass rate (%)")
    a1.set_title("All 233 public questions", fontsize=12.5, fontweight="bold"); a1.grid(axis="y", color=GRID)
    a1.text(0.02, 0.96, "+8 vs best single (85.0→88.4%)\nMcNemar p=0.185 · n.s.", transform=a1.transAxes, va="top", fontsize=8.8, color="#334155", bbox=dict(boxstyle="round,pad=.3", fc="#F8FAFC", ec="#CBD5E1"))
    hv = [d["hard71"]["brain_single"], d["hard71"]["soldier_single"], d["hard71"]["soldier_any3"], d["hard71"]["brain_judge"]]
    hv = [100*x/d["hard71"]["n"] for x in hv]
    bars = a2.bar(range(4), hv, color=cols, width=.62, zorder=3)
    for b, v in zip(bars, hv):
        a2.text(b.get_x()+b.get_width()/2, v+1.8, f"{v:.1f}%", ha="center", va="bottom", fontsize=9.5, fontweight="bold")
    a2.set_xticks(range(4)); a2.set_xticklabels(labels, fontsize=8.8); a2.set_ylim(0, 88); a2.set_ylabel("Pass rate (%)")
    a2.set_title("Hard subset · 71 questions with ≥1 single-model miss", fontsize=12.0, fontweight="bold"); a2.grid(axis="y", color=GRID)
    a2.text(0.02, 0.96, "Brain 36→45 (+9)\ngains 18 / losses 9 · p=0.122", transform=a2.transAxes, va="top", fontsize=8.8, color="#334155", bbox=dict(boxstyle="round,pad=.3", fc="#F8FAFC", ec="#CBD5E1"))
    for ax in (a1, a2):
        for sp in ["top", "right"]: ax.spines[sp].set_visible(False)
    fig.suptitle("One Brain + three Soldiers  ·  promising point estimate, not yet statistically proven", fontsize=14.3, fontweight="bold", y=1.03)
    save(fig, "p2_swarm.png")


if __name__ == "__main__":
    hero()
    architecture()
    latency()
    concurrency()
    eval_scores()
    radar()
    composition()
    scatter()
    prompt_budget()
    p2_regression_overview()
    p2_rag_refinement()
    p2_extended()
    p2_team_safety()
    p2_swarm()
