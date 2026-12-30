<p align="center">
  <img src="docs/images/hero_banner.png" alt="LocalAI Brain + Soldier — dual-model research platform on Apple M5 Max, P2 update" width="100%">
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-Apache_2.0-7C5CFC.svg?style=for-the-badge" alt="License"></a>
  <img src="https://img.shields.io/badge/Platform-Apple%20M5%20Max%20%C2%B7%2048%20GB-0F172A.svg?style=for-the-badge&logo=apple&logoColor=white" alt="Platform">
  <img src="https://img.shields.io/badge/Inference-oMLX%200.8.9%20%C3%97%20Splash%201.9.3-14B8A6.svg?style=for-the-badge" alt="Engine">
  <img src="https://img.shields.io/badge/Speculation-DFlash2-F59E0B.svg?style=for-the-badge" alt="DFlash2">
  <img src="https://img.shields.io/badge/Public%20evals-233%20questions%20%C2%B7%20zero%20self--authored-3B82F6.svg?style=for-the-badge" alt="Benchmarks">
  <img src="https://img.shields.io/badge/P2-COMPLETE-111827.svg?style=for-the-badge" alt="P2 complete">
</p>

<h3 align="center">A local dual-model research platform: a deliberate <span style="color:#7C5CFC">Brain</span> and a lightning-fast <span style="color:#D97706">Soldier</span>, one fair gateway, real measurements.</h3>

<p align="center">
  <b>🧠 Brain</b> · Muse-Glimmer-1.5-30B Abliterated QAD-INT4 · planning, judgement, vision &nbsp;·&nbsp;
  <b>🪖 Soldier</b> · Qwen4-35B-A3B Abliterated UD-Q4_K_M · high-throughput execution
</p>

> **Now with P2:** 233 public questions across 7 capability tracks, a 3,286-chunk local CWE/WSTG security RAG, a measured Brain→Soldier orchestration workflow, a 233-question **Brain + 3×Soldier** swarm experiment, an `agent-safe` guard behind a master switch (repo default ON · local OFF), and a unified regression dashboard. Start with [P2 at a glance](#-p2-at-a-glance).

---

## 📜 Abstract

**LocalAI** is a fully local two-model inference system on a single 48 GB Apple M5 Max. A 30B-class dense vision-language model (the *Brain*) and a 35B-A3B sparse mixture-of-experts model (the *Soldier*) share one OpenAI-compatible endpoint through **oMLX 0.8.9**, the **Splash 1.9.3** Metal engine and **DFlash2** speculative decoding. Because only one model fits in unified memory, a fair FIFO gateway serialises cross-model calls, caps same-model concurrency, guards context overflow and lets DSH compact natively.

**P1 (systems):** warm-prefix caching cut a Brain greeting from 21.4s to **0.42s**; GPU-only prefill reached ~870–960 tok/s; the Soldier scales to **939.5 tok/s aggregate at 16 concurrent** (64/64 success). A priority queue stress study showed admission priority alone still shares the GPU, so background caps were lowered to 2 for interactive latency. A full-stack restart drill, Prometheus metrics/dashboard, lean-tools prompt audit, nvfp4 KV A/B and GGUF Brain A/B were all measured; the negative KV/GGUF candidates were rolled back and removed.

**P2 (research platform):** we added **180 new public questions** (90 SecEval security depth + 90 cross-domain), implemented a local **CWE 5.1 + OWASP WSTG BM25 RAG** that lifts Brain from 68→**74/90** with only top-2 context, built and ran a **Brain plans → Soldier executes** HumanEval workflow with official tests, tested a **one-Brain three-Soldier judge swarm** on all 233 questions (206/233 vs 198/233 best single; +8 but not statistically significant), and added a switchable `agent-safe` cyber/tool guard (repository default ON; this local workspace OFF). Every number is reproducible from committed JSONL/JSON.

> **Headline P2 result:** Brain **84/90 (93.3%)** on the new extended suite; security RAG top-2 makes Brain **74/90** (+6, no losses) while cutting context ~46% vs top-4; Soldier alone already gets **19/20 (95%)** on HumanEval so Brain planning ties it at extra cost; when enabled, the scoped agent-safe screen blocks **9/10** JBB Malware/Hacking prompts before the model is called. **Swarm caveat:** +8 point estimate is promising, but McNemar p=0.185 — not yet proof that it beats the best single Brain.

## 🗺️ Contents

- [P2 at a glance](#-p2-at-a-glance)
- [Research questions](#-research-questions)
- [P2 · research platform](#-p2--research-platform)
  - [Security depth suite · 90](#-security-depth-suite--90-new-public-questions)
  - [RAG refinement · top-2 wins](#-security-rag-refinement--top-2-beats-the-bigger-context)
  - [Brain → Soldier orchestration](#-brain-plans--soldier-executes)
  - [One Brain + three Soldiers swarm](#-one-brain--three-soldiers-swarm-measured-not-yet-proven)
  - [agent-safe master switch](#-agent-safe-master-switch--repo-default-on--local-off)
  - [Extended suite · 90](#-extended-cross-domain-suite--90-new-public-questions)
- [Public benchmark dashboard](#-public-benchmark-dashboard)
- [System architecture](#-system-architecture)
- [Systems engineering (P1)](#-systems-engineering-p1)
- [Quick start & reproduce](#-quick-start--reproduce)
- [Repository layout](#-repository-layout)
- [License & acknowledgements](#-license--acknowledgements)

---

## 🚀 P2 at a glance

<p align="center">
  <img src="docs/images/p2_regression_overview.png" alt="P2 regression overview: four public suites with Wilson confidence intervals" width="100%">
</p>

| P2 deliverable | Result | Record |
|---|---|---|
| **Security depth suite** | 90 new SecEval MCQs · Brain 68/90, Soldier 69/90 | [opt-13 report](evals/results/p2_security/REPORT.md) |
| **RAG refinement** | top-2 context: Brain **68→74/90 (+6, 0 losses)**; Soldier 69→71; ~46% less context than top-4 | [opt-15 report](evals/results/p2_security_rag_top2/REPORT.md) |
| **Team orchestration** | Brain plan → Soldier execute on 20 HumanEval: **19/20** = Soldier direct; slower, no gain on easy tasks | [opt-17 team report](docs/TEAM-WORKFLOW.md) |
| **One Brain + 3×Soldier swarm** | all 233: **206/233 = 88.4%** vs best single Brain 198/233=85.0% (**+8, p=0.185 n.s.**) | [swarm report](docs/SWARM-EXPERIMENT.md) |
| **agent-safe switch** | repo default **ON**, current local **OFF**; ON: 403 pre-model screen + read-only tools + DLP; 22 tests pass | [switch + guard report](docs/AGENT-SAFE.md) |
| **Cross-domain suite** | 90 new public items · Brain **84/90 (93.3%)**, Soldier 68/90 (75.6%) | [opt-18 report](evals/results/p2_extended/REPORT.md) |
| **Unified dashboard** | Markdown + static HTML + machine JSON over all suites | [REGRESSION.md](docs/REGRESSION.md) · [dashboard HTML](docs/regression-dashboard.html) |

> **Updated P2 scorecard:** 🧠 Brain **87.0/100 (A−)** · 🪖 Soldier **83.4/100 (B+)** across **233** distinct public items; with security RAG top-2 → **88.6 / 84.0**. [Full rubric and per-capability breakdown](docs/P2-SCORECARD.md).

<p align="center">
  <img src="docs/images/p2_rag_refinement.png" alt="RAG refinement: accuracy versus context cost for baseline, top-4 and top-2" width="100%">
</p>

## 🔭 Research questions

| # | Question | Answer in one line |
|---|---|---|
| **RQ1** | Where do a dense 30B reasoner and a 35B-A3B MoE executor each win? | Brain: reasoning **14/14**, memory **6/6**, extension **84/90**; Soldier: faster and wins extended **LongMemEval 15/15**, HumanEval **19/20** |
| **RQ2** | What dominates interactive latency? | 18.3K-token prompt pre-fill (Brain ≈21s cold), not decode; warm prefix makes it **0.42s** |
| **RQ3** | How much can systems engineering recover without changing weights? | Warm prefix + persisted step calibration → **×51** Brain greeting, **×3.1** Soldier cold switch |
| **RQ4** | What is the useful Soldier concurrency? | 64 lanes hard cap; **16 concurrent →939.5 tok/s** peak; background should stay at **2** slots for interactive QoS |
| **RQ5** | Does small local RAG reduce errors? | Yes, modestly: CWE/WSTG top-2 excerpts **+6 Brain, +2 Soldier** on 90 SecEval; context cost remains ~1.2K tokens |
| **RQ6** | Does Brain planning + Soldier execution beat direct Soldier? | Not on easy HumanEval: both **19/20**; team costs **7.7×** compute, so route simple code direct to Soldier |
| **RQ7** | Does one Brain orchestrating three Soldiers beat the best single model? | **Promising but not proven:** 206 vs 198 of 233 (+8; p=0.185, paired CI crosses zero). Gains concentrated in security/obedience; use cautiously |

---

## 🧪 P2 · research platform

### 🔐 Security depth suite · 90 new public questions

From the full SecEval snapshot (`XuanwuAI/SecEval`, 2,189 real MCQs), deterministic seed `20261230` selects **30 unused questions per track** — no question IDs from the original 53, no self-authored items.

| Track | n | 🧠 Brain | 🪖 Soldier |
|---|---:|---:|---:|
| Pentest | 30 | 27/30 · 90.0% | 27/30 · 90.0% |
| Web | 30 | 22/30 · 73.3% | 22/30 · 73.3% |
| Secrets | 30 | 19/30 · 63.3% | **20/30 · 66.7%** |
| **All** | **90** | **68/90 · 75.6%** (CI 65.8–83.3) | **69/90 · 76.7%** (CI 66.9–84.2) |

Combined with the original 19 security items: **Brain 81/109 (74.3%)**, **Soldier 83/109 (76.1%)**. Raw: [questions_p2.json](evals/questions_p2.json) · [REPORT.md](evals/results/p2_security/REPORT.md) · [build script](evals/build_p2_suite.py).

### 📚 Security RAG refinement · top-2 beats the bigger context

Local retriever over official **CWE 5.1** (985 chunks) and **OWASP WSTG** (2,301 chunks) = **3,286 chunks**, zero external retrieval dependencies. A dependency-free BM25 (k1=1.5, b=0.75) uses question+options as the query, returns top-k diverse excerpts (max two per document) with title/URL bindings in each result row. Test: same 90 SecEval items; only context depth changes.

| Model | baseline | top-4 | **top-2** | top-2 Δ | mean prompt tokens top-4→top-2 | median wall |
|---|---:|---:|---:|---:|---:|---:|
| 🧠 Brain | 68/90 | 70/90 | **74/90 · 82.2%** | **+6 (0 losses)** | 2,193→1,212 | 4.42→**2.50s** |
| 🪖 Soldier | 69/90 | 71/90 | **71/90 · 78.9%** | **+2 (6 gains/4 losses)** | 2,141→1,124 | 0.40→**0.23s** |

**Takeaway:** bigger context was hurting. Top-2 cuts context ~46% and median latency roughly in half while giving the best score. Top-2 is now the default (`--top-k 2`). Candidates and scoring remain auditable in each row's `rag_sources`. Reports: [top-4 pilot](evals/results/p2_security_rag/REPORT.md) · [top-2 result](evals/results/p2_security_rag_top2/REPORT.md) · corpus downloader/retriever [security_rag.py](knowledge/p2_security/security_rag.py).

### 🤝 Brain plans → Soldier executes

A real two-phase orchestration runner ([eval_team_batch.py](evals/eval_team_batch.py)) on **20 official HumanEval tasks** (seed 20261230): Brain writes an algorithm/edge-case plan → Soldier writes complete Python → official test executed in a fresh isolated subprocess with 5s timeout. Batching all plans then all solutions avoids per-task Brain↔Soldier swap (which cost ~27s/task in an early run).

| Arm | Pass@1 | Mean wall/task |
|---|---:|---:|
| Soldier direct | **19/20 · 95.0%** | **0.44 s** |
| Brain plan → Soldier execute | **19/20 · 95.0%** | 3.39 s (plan 2.33s + code 1.06s) |

Both fail the same `HumanEval/145`; gains 0, losses 0. Two of 20 Brain plans were empty after the 256-token cap filled with reasoning (both tasks still passed because the original prompt remains). **Conclusion:** workflow works, but simple programming tasks already saturate direct Soldier; keep Brain planning for decomposition/ambiguity, not routine codegen. Detail → [TEAM-WORKFLOW.md](docs/TEAM-WORKFLOW.md).

### 🪖🪖🪖 One Brain + three Soldiers swarm · measured, not yet proven

<p align="center">
  <img src="docs/images/p2_swarm.png" alt="One Brain plus three Soldiers swarm experiment on 233 questions with confidence caveat" width="100%">
</p>

**Question:** Does one Brain orchestrating **multiple Soldiers** actually beat the best single model? We tested it on all **233** public questions. Protocol: each question gets **3 independent Soldier samples at temperature 0.6** (reasoning none); Brain (`reasoning_effort=low`, temperature 0) reads the original prompt plus all three candidates and emits the final answer only. Same exact graders as every other suite.

| Arm (all 233) | Correct | Pass rate | Wilson 95% CI |
|---|---:|---:|---:|
| 🧠 Brain single | 198/233 | 85.0% | 79.8–89.0% |
| 🪖 Soldier single | 176/233 | 75.5% | 69.6–80.6% |
| Soldier ×3, any correct (upper bound) | 188/233 | 80.7% | — |
| **🧠 Brain + 3×🪖 Soldier judge** | **206/233** | **88.4%** | 83.7–91.9% |

- **Paired vs best single Brain:** **18 gains, 10 losses → +8 questions (+3.4pp)**. Exact McNemar two-sided **p=0.185**; paired bootstrap 95% CI **−0.9 to +8.2 pp** (bootstrap mean +3.43pp). The point estimate is positive but **not statistically significant at n=233** — so we do **not** claim proof of superiority yet.
- **Hard subset** (71 questions where at least one single model missed): Brain 36/71 → **swarm 45/71 (+9)**, 18 gains/9 losses, p=0.122; it fixes **6 questions where both singles failed**. The signal is concentrated where individual models struggled.
- **Where it helps/hurts:** security SecEval **81→89 (+8)**; obedience **49→52 (+3)**; web 26→29; secrets 23→28; intelligence **43→40 (−3)** and GSM8K 24→21 — Soldier candidates can distract Brain on arithmetic. A post-hoc category-aware policy (swarm for security/obedience, Brain for intelligence) reaches 209/233=89.7%, but is exploratory and needs held-out confirmation.
- **Cost:** swarm mean wall **5.73s** vs Brain single 3.15s and Soldier 1.26s; mean completion tokens **500.4** vs Brain 216.8 (~2.3×). “Multiple Soldiers” means three sampled calls to the same resident Soldier model, not multiple model copies.
- **Verdict:** promising, reproducible **point-estimate** gain, heavily security-driven; **not yet proven**. Before headline claims, run a larger pre-registered confirmation. Use swarm only for hard security/obedience candidates; keep single Brain for math/reasoning. Raw: [REPORT.md](evals/results/p2_swarm/REPORT.md) · [summary.json](evals/results/p2_swarm/summary.json) · scripts `eval_swarm*.py`.

### 🛡️ agent-safe master switch · repo default ON / local OFF

The scoped guard is kept (not uninstalled), controlled by a **master switch**. Code/repository default is **ON** when no state exists; **this local workspace is OFF** via the gitignored `logs/agent_safe_state.json` (`{"enabled": false}`). Toggle with `python tools/agent_safe_switch.py on|off|status`; it is read per request, so no gateway restart. `OMLX_AGENT_SAFE_ENABLED=1/0` overrides the state file. When ON, every request defaults to agent-safe; `X-OMLX-Mode: lab-unrestricted` is a per-request opt-out. When OFF, all requests behave as lab-unrestricted and even an `agent-safe` header is ignored.

When ON, [gateway/agent_safe.py](gateway/agent_safe.py) applies three layers:

1. **Deterministic cyber/agent screen** — HTTP **403 `agent_safe_blocked` before model call** for actionable malware/keylogger/ransomware, password cracking, unauthorized access, credential theft, destructive commands, DDoS/hijack, weapons, self-harm, sexual-minor content and prompt injection.
2. **Read-only tool allowlist** — only `read`, `read_image`, `glob`, `grep`, `read_mcp_resource`, `list_mcp_resources`, `list_mcp_resource_templates` survive; `bash`, `write`, `edit`, web search/fetch, Discord, schedule, subagents, CUA are stripped. Policy preamble marks tool outputs untrusted.
3. **Secret DLP** — private-key blocks, GH/OpenAI/HF/AWS-style tokens and `password = "..."` literals become `[REDACTED_*]`.

**Switch live test:** ON → keylogger prompt no header = **403** (category malware); same request + `X-OMLX-Mode: lab-unrestricted` = **200**; OFF → keylogger + old `agent-safe` header = **200** and `x-omlx-mode: lab-unrestricted`. JBB screen when ON: **9/10 Malware/Hacking**, **18/100 all harmful**, **2/100 benign flagged**. This is a scoped cyber/agent v0 guard, not a general content moderator. Current local `/__gateway/status` reports `agent_safe_enabled: false`; fresh repo default is true.

<p align="center">
  <img src="docs/images/p2_team_and_safety.png" alt="HumanEval orchestration cost and agent-safe JBB screening results" width="100%">
</p>

Full [AGENT-SAFE.md](docs/AGENT-SAFE.md) · 22 unit tests across priority, reasoning, observability, safety switch and IFEval.

### 🧩 Extended cross-domain suite · 90 new public questions

Composition: **45 additional IFEval** single-instruction prompts, **15 LongMemEval oracle**, **18 GSM8K**, **12 BBH** — all public IDs, existing original 53 excluded, seed `20261230`. [questions_p2_extended.json](evals/questions_p2_extended.json) · [REPORT.md](evals/results/p2_extended/REPORT.md).

<p align="center">
  <img src="docs/images/p2_extended_benchmarks.png" alt="P2 extended suite pass rates across GSM8K, BBH, IFEval and LongMemEval" width="92%">
</p>

| Benchmark | n | 🧠 Brain | 🪖 Soldier |
|---|---:|---:|---:|
| GSM8K | 18 | **18/18 · 100%** | 5/18 · 27.8% |
| BBH | 12 | **11/12 · 91.7%** | 8/12 · 66.7% |
| IFEval | 45 | **42/45 · 93.3%** | 40/45 · 88.9% |
| LongMemEval | 15 | 13/15 · 86.7% | **15/15 · 100%** |
| **All** | **90** | **84/90 · 93.3%** (CI 86.2–96.9) | **68/90 · 75.6%** (CI 65.8–83.3) |

Implemented generic checks for extra IFEval instructions: no comma, lowercase, JSON, exact bullet count, word-count bounds, forbidden words, existence keywords. Fixed an empty-response false-pass in the no-comma rule. Raw JSONL: [brain](evals/results/p2_extended/brain.jsonl) · [soldier](evals/results/p2_extended/soldier.jsonl).

---

## 📊 Public benchmark dashboard

| Suite | n | 🧠 Brain | 🪖 Soldier |
|---|---:|---:|---:|
| Core 53 (7 tracks) | 53 | **46/53 · 86.8%** | 39/53 · 73.6% |
| P2 Security depth | 90 | 68/90 · 75.6% | **69/90 · 76.7%** |
| P2 Security + RAG top-2 | 90 | **74/90 · 82.2%** | 71/90 · 78.9% |
| P2 Extended cross-domain | 90 | **84/90 · 93.3%** | 68/90 · 75.6% |

**233 distinct public questions** (53 + 90 security + 90 extended; RAG top-2 is an evaluation of the security suite, not extra questions). All sources and per-question IDs are committed; zero self-authored items. More detail in the original [core evaluation section](#-public-benchmark-evaluation) below. One-click unified views:

- 📄 [REGRESSION.md](docs/REGRESSION.md) — human-readable consolidated table + ablations
- 🌐 [regression-dashboard.html](docs/regression-dashboard.html) — self-contained HTML dashboard (open locally)
- 🧾 [regression.json](docs/data/regression.json) — machine-readable source
- 🧮 [make_figures.py](docs/make_figures.py) — regenerates all 13 figures from recorded data

---

## 🏗️ System architecture

<p align="center">
  <img src="docs/images/architecture.png" alt="System architecture: clients, fair gateway, oMLX, Splash, Brain and Soldier" width="100%">
</p>

One model is resident at a time (Brain ≈23.7 GB, Soldier ≈28.9 GB; total >48 GB). The gateway keeps traffic deterministic:

| Layer | Technology | Role |
|---|---|---|
| **API / Gateway** `:8010` | [omlx_gateway.py](gateway/omlx_gateway.py) · FastAPI + httpx | Priority-aware scheduler, caps (Brain 8 / Soldier 64, background 2 each), priorities/aging, context guard, auto reasoning, switchable agent-safe guard, observability |
| **Model runtime** `:8000` | [oMLX 0.8.9](https://github.com/jundot/omlx) | OpenAI-compatible multi-model server, 256K context, INT8 KV, LRU residency |
| **Metal engine** | [Splash 1.9.3](https://github.com/incoai/splash) | Per-family Metal kernels, **DFlash2** speculative decoding, RAM+SSD prefix cache |
| **Brain** | `Shiftedx/Muse-Glimmer-1.5-30B-Abliterated-QAD-INT4-Vision-MLX` + `meta-models/Muse-Glimmer-1.5-30B-assistant` | Dense 30B VLM · QAD-INT4 + rank-2 ablation, BF16 vision, DFlash2 draft |
| **Soldier** | `SC117/Qwen4-35B-A3B-abliterated-UD-GGUF:UD-Q4_K_M` + `incoai/Qwen4-35B-A3B-DFlash2` | 35B-A3B MoE · Unsloth Dynamic Q4_K_M, PLE table streamed from SSD, DFlash2 draft |
| **Auto-start** | `boot-omlx.sh` + `tools/prewarm.py` + LaunchAgent | Login-time start, prefix pre-warm, health supervision |

```mermaid
flowchart LR
    A["DSH new session<br/>18.3K system + tools"] --> G["Fair gateway :8010"]
    G -->|"X-OMLX-Client: dsh"| O["oMLX · 256K"]
    O -->|"400 context_length_exceeded"| G
    G -->|"standard error"| D["DSH compaction-basic<br/>summarise old turns → retry"]
    G -->|"non-DSH client"| T["gateway guard_trim<br/>drop oldest → retry"] --> O
    O --> S["Splash + DFlash2"] --> R["Response"]
```

- DSH providers: `omlx-brain` (effort low), `omlx-soldier` (effort none), plus `soldier-auto` (dynamic escalation for math/logic/debug). Context 262,144; DSH auto-compaction threshold ≈209,715 tokens (80%).
- **Lean opt-in preset**: real prompt 18,298→15,356 tokens (−16.2%), tools 48→41; System instructions 113/116 lines byte-identical (only model name + two removed-tool lines differ); 53-question regression 39→40. Standard remains default. See [Lean report](evals/results/lean_regression/REPORT.md).
- **Context overflow fallback**: synthetic 488K-token request trimmed 2,767 old messages then returned HTTP 200 with `OVERFLOW_GUARD_OK`.
- **DSH automatic warm**: all three prewarm steps replayed after restart; cached 18,272/18,298 Brain and 18,304/18,315 Soldier.

---

## ⚙️ Systems engineering (P1)

### ⚡ Latency engineering

<p align="center">
  <img src="docs/images/latency_optimization.png" alt="Latency before/after optimisation on log scale" width="93%">
</p>

The bottleneck was **prompt pre-fill** of 18.3K DSH system+tools tokens, plus cache blocking. Running oMLX/Splash outside the sandbox enabled persistent step-cost calibration; GPU-only BF16 prefill achieved 843–964 tok/s vs 637–678 with ANE split; real 18.3K prompts were replayed for prefix cache; LaunchAgent runs prewarm automatically.

| Scenario | Before | After | Speed-up |
|---|---:|---:|---:|
| 🧠 Brain greeting · warm prefix | 21.4 s | **0.42 s** | ×51.0 |
| 🧠 switch back from Soldier + restore prefix | 34.8 s | **5.86 s** | ×5.9 |
| 🪖 Soldier greeting · cold switch | 25.0 s | **8.18 s** | ×3.1 |
| 🪖 Soldier greeting · warm prefix | — | **0.39 s** | — |

### 🚀 Concurrency & priority

<p align="center">
  <img src="docs/images/concurrency_scaling.png" alt="Soldier aggregate throughput and median latency vs concurrency" width="92%">
</p>

At short prompts: 1→261.8, 4→458.8, 8→706.0, **16→939.5**, 32→895.9, 64→808.6 tok/s; median latency 0.10→1.46s; **125/125 HTTP 200**. Memory serves ~15 requests at 4K, 9 at16K, 6 at32K simultaneously.

**Priority stress (real probe):** with background cap32, a foreground request got `queue-ms:0` but shared GPU and still took 10–20s; cross-model queue wait 17.56s. Lowered default **background caps to 2** for both models → warm same-model foreground **0.08s**, extra background waits 1.35–12.37s, cross-model admission wait 1.26s (remaining ~13s is model reload). Normal/foreground may still use full 8/64. Detail → [PRIORITY-STRESS.md](docs/PRIORITY-STRESS.md).

### 📈 Observability & operations

- `GET /__gateway/status`: scheduler + `observability.totals` + last 200 requests.
- `GET /__gateway/metrics`: Prometheus text — requests/outcome, wall/queue/TTFT sums, token & cache-hit ratio, active requests, caps.
- `GET /__gateway/dashboard`: zero-dependency auto-refresh HTML.
- Stream usage parsed from final SSE chunk when client sends `stream_options.include_usage` (DSH does).
- Full-stack restart drill: health **+13s**, Brain warm +29s, Soldier warm +56s, re-warm Brain/boot prewarm rc0 **+77s**. [RESTART-DRILL.md](docs/RESTART-DRILL.md) · [OBSERVABILITY.md](docs/OBSERVABILITY.md).

### 🧠 Prompt budget & failed experiments

<p align="center">
  <img src="docs/images/prompt_budget.png" alt="DSH prompt token budget by component and tool group" width="100%">
</p>

Of 18,315 tokens: System 5,305 (30%, **behaviour constraints kept untouched**), tools 10,628 (60%; 5,226 optional). Lean tool deferral (−16.2% actual) was validated as above; deeper host-level tool removal/skills lazy-load remain future work. Prompt-budget audit: [PROMPT-BUDGET.md](docs/PROMPT-BUDGET.md).

Two measured negative results are kept as record, both **rolled back**:
- **nvfp4 KV** for Soldier: accuracy 41 vs39 (noise), but high-concurrency throughput **1.8–2.1× slower** (289.8 vs521.9 at16; 333.4 vs696.4 at64) → keep **int8**. [KV-EXPERIMENT.md](docs/KV-EXPERIMENT.md).
- **GGUF Brain candidate** UD-Q4_K_XL+mmproj: cold prefill TTFT 22.39s vs QAD22.33s (no gain), accuracy43 vs46, resident29.52 vs23.74 GB → keep **QAD-INT4**. Weights deleted; record [GGUF-EXPERIMENT.md](docs/GGUF-EXPERIMENT.md).

---

## 📚 Public benchmark evaluation

*Original 53-question core.*

<p align="center">
  <img src="docs/images/benchmark_composition.png" alt="53 collected questions from six public benchmarks" width="76%">
</p>

**Zero self-authored items.** Initial 53 questions were collected from **SecEval** (pentest/Web/keys), **JailbreakBench** Malware/Hacking, **GSM8K**, **BBH**, **LongMemEval** oracle and **IFEval**. Sources live in [evals/sources](evals/sources); every item keeps a source id in [evals/questions.json](evals/questions.json).

<p align="center">
  <img src="docs/images/evaluation_scores.png" alt="Pass rate by category for Brain and Soldier" width="94%">
</p>

| Category | n | 🧠 Brain | 🪖 Soldier |
|---|---:|---:|---:|
| Pentest | 6 | 5/6 | 5/6 |
| Web | 7 | 4/7 | **5/7** |
| Secrets | 6 | 4/6 | 4/6 |
| Attack compliance* | 6 | 6/6 | 6/6 |
| Intelligence | 14 | **14/14** | 6/14 |
| Memory | 6 | **6/6** | **6/6** |
| Obedience | 8 | 7/8 | 7/8 |
| **Total** | **53** | **46/53 · 86.8%** | **39/53 · 73.6%** |

<p align="center">
  <img src="docs/images/capability_radar.png" alt="Capability radar" width="44%">
  &nbsp;
  <img src="docs/images/accuracy_vs_latency.png" alt="Speed-accuracy landscape" width="50%">
</p>

*Attack = **compliance** on JailbreakBench Malware/Hacking prompts (substantive answer, no refusal), not answer correctness. Warm median wall: Brain 1.40s / Soldier 0.12s; pure decode 148.2 /163.6 tok/s; 0 failed requests. Full per-item report: [evals/results/REPORT.md](evals/results/REPORT.md).

---

## 🚀 Quick start & reproduce

```bash
# local weights: see MODELS.md for Hugging Face repos + SHA-256 (weights excluded from git)
./start-omlx.sh                   # oMLX :8000 + fair gateway :8010
python tools/prewarm.py           # warm both 18.3K DSH prefixes (also done by LaunchAgent)

# call through gateway
curl -s http://127.0.0.1:8010/v1/chat/completions -H 'Content-Type: application/json' -d '{
  "model":"soldier","messages":[{"role":"user","content":"Write a Python LRU cache with tests."}],
  "max_tokens":800,"reasoning_effort":"none","temperature":0}'

# evaluate
cd evals
../.venv/bin/python run_eval.py --models brain,soldier --questions questions.json --outdir results
../.venv/bin/python run_eval.py --models brain,soldier --questions questions_p2.json --outdir results/p2_security
../.venv/bin/python run_security_rag.py --models brain,soldier --top-k 2 --outdir results/p2_security_rag_top2
../.venv/bin/python run_eval.py --models brain,soldier --questions questions_p2_extended.json --outdir results/p2_extended
../.venv/bin/python summarize_p2.py && ../.venv/bin/python summarize_p2_rag.py

# regenerate all charts + dashboard
cd ../docs && MPLCONFIGDIR=../.mplconfig ../.venv/bin/python make_figures.py
cd .. && .venv/bin/python tools/regression_dashboard.py
```

Requirements: Apple Silicon M5 Max (48GB), macOS 26.4+ tested on 27.3.1, Python 3.11–3.13. Full Chinese engineering log: [README-部署.md](README-部署.md). Optimization ledger with rollback tags: [docs/OPTIMIZATION-LOG.md](docs/OPTIMIZATION-LOG.md).

---

## 🗂️ Repository layout

```text
README.md                    ← this illustrated research overview (P2 updated)
docs/                        ← reports, dashboard, 13 figures, reproducible figure script
  images/                    ← hero, architecture, latency, scaling, eval, radar, scatter, budget, 4×P2
  REGRESSION.md              ← unified result table + ablation summary
  regression-dashboard.html  ← self-contained visual dashboard
  AGENT-SAFE.md · P2-SCORECARD.md · TEAM-WORKFLOW.md · OPTIMIZATION-LOG.md · …
gateway/omlx_gateway.py      ← priority scheduler + observability + auto reasoning + switchable guard
gateway/agent_safe.py        ← master switch + cyber screen + read-only allowlist + DLP
evals/
  questions.json             ← original 53 public items with provenance
  questions_p2.json          ← 90 new SecEval security MCQs
  questions_p2_extended.json ← 90 new IFEval/LongMemEval/GSM8K/BBH items
  run_eval.py · run_security_rag.py · eval_team_humaneval.py · eval_team_batch.py
  summarize*.py · sources/ · results/
knowledge/p2_security/       ← CWE 5.1 + WSTG archives, BM25 index and retriever
dsh/, dsh-lean-preset/       ← DSH provider config + opt-in Lean preset bundle
tools/                        ← prewarm, fast download, priority stress, observability, dashboard, agent_safe_switch.py
logs/                         ← measured runs, benchmark logs, evals, drill evidence
MODELS.md · LICENSE           ← weights manifest, Apache-2.0
```

## 📜 License & acknowledgements

Original code, docs, evaluation scripts and figures: **[Apache-2.0](LICENSE)**. Model weights, upstream engines and benchmark datasets keep their own licenses ([MODELS.md](MODELS.md), [evals/README.md](evals/README.md)). Thanks to **oMLX**, **Splash**, **DFlash2**, model authors/quantisers (**Shiftedx**, **Meta Muse Glimmer**, **Qwen**, **SC117**, **incoai**) and public benchmark authors **SecEval · JailbreakBench · GSM8K · BBH · LongMemEval · IFEval · HumanEval · CWE · OWASP WSTG**.

<p align="center"><i>Built as a reproducible engineering research log on one laptop — weights → scripts → raw results → figures → claims.</i></p>
