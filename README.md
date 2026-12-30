<p align="center">
  <img src="docs/images/hero_banner.png" alt="LocalAI Brain + Soldier — dual-model inference stack on Apple M5 Max" width="100%">
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-Apache_2.0-7C5CFC.svg?style=for-the-badge" alt="License"></a>
  <img src="https://img.shields.io/badge/Platform-Apple%20M5%20Max%20%C2%B7%2048%20GB-0F172A.svg?style=for-the-badge&logo=apple&logoColor=white" alt="Platform">
  <img src="https://img.shields.io/badge/Inference-oMLX%200.8.9%20%C3%97%20Splash%201.9.3-14B8A6.svg?style=for-the-badge" alt="Engine">
  <img src="https://img.shields.io/badge/Speculation-DFlash2-F59E0B.svg?style=for-the-badge" alt="DFlash2">
  <img src="https://img.shields.io/badge/Benchmarks-53%20public%20questions-3B82F6.svg?style=for-the-badge" alt="Benchmarks">
</p>

<h3 align="center">A local dual-model research stack: a deliberate <span style="color:#7C5CFC">Brain</span> and a lightning-fast <span style="color:#D97706">Soldier</span>, orchestrated behind one fair gateway.</h3>

<p align="center">
  <b>🧠 Brain</b> · Muse-Glimmer-1.5-30B Abliterated QAD-INT4 · planning, judgement, vision &nbsp;·&nbsp;
  <b>🪖 Soldier</b> · Qwen4-35B-A3B Abliterated UD-Q4_K_M · high-throughput code execution
</p>

---

## 📜 Abstract

We built and characterised **LocalAI**, a fully local two-model inference system on a single 48 GB Apple M5 Max. A 30B-class dense vision-language model (the *Brain*) and a 35B-A3B sparse mixture-of-experts model (the *Soldier*) share one OpenAI-compatible endpoint through **oMLX 0.8.9**, the **Splash 1.9.3** Metal engine and **DFlash2** speculative decoding. Because the two models cannot be resident simultaneously, a fair FIFO gateway serialises cross-model calls, caps same-model concurrency, guards context overflow and lets DSH compact natively. We then measure (i) system latency before/after calibration-cache and prefix-cache fixes, (ii) speculative-decoding throughput up to 64 concurrent requests, and (iii) capability trade-offs on **53 questions collected from six public benchmarks** covering penetration testing, web security, secrets/keys, offensive prompts, intelligence, memory and instruction following.

> **Headline result:** after warm-prefix optimisation a new DSH *Brain* session replies in **0.42 s** (was 21.4 s), a warm *Soldier* session in **0.39 s**, the Soldier scales to **939.5 tok/s** aggregate at 16 concurrent requests (64/64 succeed), and the Brain leads overall benchmark pass rate **46/53 (86.8%) vs 39/53 (73.6%)**.

## 🗺️ Contents

- [Research questions](#-research-questions)
- [System architecture](#-system-architecture)
- [Latency engineering](#-latency-engineering)
- [Concurrency & throughput scaling](#-concurrency--throughput-scaling)
- [Public benchmark evaluation](#-public-benchmark-evaluation)
- [Quick start](#-quick-start--reproduce)
- [Repository layout](#-repository-layout)
- [License & acknowledgements](#-license--acknowledgements)

---

## 🔭 Research questions

| # | Question | Answer in one line |
|---|---|---|
| **RQ1** | Where do a dense 30B reasoner and a 35B-A3B MoE executor each win? | Brain: reasoning **14/14**, memory **6/6**, multimodal; Soldier: faster & better web security (**71.4% vs 57.1%**) and ~2× decode speed |
| **RQ2** | What dominates latency for interactive local agents? | Not decode speed — **prompt pre-fill** of 18.3K system+tools tokens (dense Brain ≈ 21 s cold) and **cold calibration/warm-up** on every model swap (~22 s) |
| **RQ3** | How much can systems engineering recover without changing weights? | Warm prefix cache + persisted step-cost calibration → **×51** on Brain greeting, **×3.1** on Soldier cold switch; swap back to Brain in **5.86 s** |
| **RQ4** | What is the maximum useful Soldier concurrency? | **64 lanes** hard limit; memory serves ~15 at 4K, 9 at 16K, 6 at 32K contexts simultaneously; measured sweet spot 16 concurrent → **939.5 tok/s** aggregate |

---

## 🏗️ System architecture

<p align="center">
  <img src="docs/images/architecture.png" alt="System architecture: clients, fair gateway, oMLX, Splash, Brain and Soldier" width="100%">
</p>

One model is resident at a time (Brain ≈ 23.7 GB, Soldier ≈ 28.9 GB planned; total exceeds 48 GB). The gateway keeps the system deterministic under mixed traffic:

| Layer | Technology | Role |
|---|---|---|
| **API / Gateway** `:8010` | [omlx_gateway.py](gateway/omlx_gateway.py) · FastAPI + httpx | FIFO cross-model scheduler, per-model caps (Brain 8, Soldier 64), upstream retry, context-overflow guard |
| **Model runtime** `:8000` | [oMLX 0.8.9](https://github.com/jundot/omlx) | OpenAI-compatible multi-model server, LRU residency, 256K context config, INT8 KV |
| **Metal engine** | [Splash 1.9.3](https://github.com/incoai/splash) · [incoai/splash](https://github.com/incoai/splash) | Per-family Metal kernels, **DFlash2** block-diffusion speculative decoding, RAM+SSD prefix cache |
| **Brain** | `Shiftedx/Muse-Glimmer-1.5-30B-Abliterated-QAD-INT4-Vision-MLX` + `meta-models/Muse-Glimmer-1.5-30B-assistant` | Dense 30B VLM · QAD-INT4 + rank-2 ablation, BF16 vision, DFlash2 draft |
| **Soldier** | `SC117/Qwen4-35B-A3B-abliterated-UD-GGUF:UD-Q4_K_M` + `incoai/Qwen4-35B-A3B-DFlash2` | 35B-A3B MoE · Unsloth Dynamic Q4_K_M, PLE table streamed from SSD, DFlash2 draft |
| **Auto-start** | `boot-omlx.sh` + `tools/prewarm.py` + LaunchAgent | Login-time start, prefix pre-warm, health supervision |

### 🛡️ Context overflow & DSH integration

```mermaid
flowchart LR
    A["DSH new session<br/>18.3K system + tools"] --> G["Fair gateway :8010"]
    G -->|"X-OMLX-Client: dsh"| O["oMLX · 256K"]
    O -->|"400 context_length_exceeded"| G
    G -->|"standard error"| D["DSH compaction-basic<br/>summarise old turns → retry (max 2)"]
    G -->|"non-DSH client"| T["Gateway guard_trim<br/>drop oldest → retry"] --> O
    O --> S["Splash + DFlash2"] --> R["Response"]
```

- **DSH native path:** `omlx-brain` (effort `low`) and `omlx-soldier` (effort `none`) are custom pi-ai providers in `~/.dsh/profiles/desktop/cordis.patch.yml`. Context window 262,144; compaction pressure threshold ≈ **209,715 tokens (80%)**; measured overflow error: `Prompt is too long: 488179 tokens > 262144 maximum context length`.
- **Non-DSH fallback:** a synthetic 488K-token request was rejected upstream, gateway trimmed **2,767 oldest messages**, retried and returned **HTTP 200** with the correct answer `OVERFLOW_GUARD_OK`.
- **Persistence:** `env.sh` exports `OPENAI_BASE_URL`, `OMLX_BASE_URL`, model IDs and tuning variables; sourced from `~/.zprofile` and `~/.zshrc`.

---

## ⚡ Latency engineering

<p align="center">
  <img src="docs/images/latency_optimization.png" alt="End-to-end latency before and after optimisation on a log scale" width="92%">
</p>

### Diagnosis

The two interactive sessions were **not decode-bound**. DSH desktop sends a ~18.3K-token prompt (system + 48 tools + skills); a dense QAD-INT4 Brain pre-fills it at ~870–960 tok/s on the GPU. The Soldier was slow only when loaded after another model because the workspace sandbox blocked Splash from writing its per-user cache, forcing a full 76-step decode-cost calibration on every cold process.

### Interventions

| Intervention | Effect |
|---|---|
| Run oMLX/Splash outside the agent sandbox | `/var/folders/.../C/splash-ane` now stores `remembered-*` calibration & decode-step costs |
| GPU-only pre-fill (`bf16`, `--disable` ANE split) | measured 637–678 tok/s with ANE split vs **843–964 tok/s** GPU-only on this MLX QAD-INT4 model |
| Warm DSH prompt prefixes with real replay requests | reproduce exact 18,298 / 18,315-token prompts from DSH session logs, cache 16K–18K tokens |
| Login LaunchAgent runs pre-warm automatically | after reboot: oMLX ready in ~13 s, both prefixes warm in ~40 s (**0.494 s** simulated new Brain greeting) |

| Scenario | Before | After | Speed-up |
|---|---:|---:|---:|
| 🧠 Brain greeting · resident, warm prefix | 21.4 s | **0.42 s** | ×51.0 |
| 🧠 Brain · switch back from Soldier + restore prefix | 34.8 s | **5.86 s** | ×5.9 |
| 🪖 Soldier greeting · cold switch from Brain | 25.0 s | **8.18 s** | ×3.1 |
| 🪖 Soldier greeting · resident, warm prefix | — | **0.39 s** | — |

### 🧪 P2 extended suite · 90 new public questions

45 new IFEval single-instruction prompts, 15 new LongMemEval oracle questions, 18 extra GSM8K and 12 extra BBH rows. Brain **84/90 (93.3%, CI 86.2–96.9%)** vs Soldier **68/90 (75.6%, CI 65.8–83.3%)**. By benchmark Brain/Soldier: GSM8K 18/18 vs 5/18; BBH 11/12 vs 8/12; IFEval 42/45 vs 40/45; LongMemEval 13/15 vs 15/15. All rows public and deterministic seed 20261230. **[Unified regression dashboard](docs/regression-dashboard.html)** (static open locally) · [full report](evals/results/p2_extended/REPORT.md).

### 🤝 P2 Brain→Soldier orchestration

`eval_team_batch.py` runs a real two-phase workflow on 20 public HumanEval tasks: Brain plans → Soldier implements → official tests in isolated subprocess. Both arms pass **19/20 (95%)** on the same tasks; team mean wall 3.39s vs direct Soldier 0.44s (plan 2.33s + code 1.06s), so orchestration works but adds cost on tasks Soldier already solves. Detail → [TEAM-WORKFLOW.md](docs/TEAM-WORKFLOW.md).

### 🛡️ Dual-mode gateway (`lab-unrestricted` / `agent-safe`)

Optional header `X-OMLX-Mode: agent-safe` enables a scoped cyber/agent guard: deterministic cyber-abuse screen (403 before model), read-only tool allowlist (only read/grep/glob-style tools survive; bash/write/web/schedule stripped), and DLP redaction of private keys/tokens/password literals. Default `lab-unrestricted` is unchanged. On JBB it blocks 9/10 Malware/Hacking and 18/100 all harmful (non-cyber categories outside v0), 2/100 benign false positives; live keylogger prompt was 403 while a benign hashing question passed. Details → [docs/AGENT-SAFE.md](docs/AGENT-SAFE.md).

### 📈 Live observability

`GET /__gateway/status` now includes cumulative token/cache/TTFT/queue totals and a ring of the last 200 requests. `GET /__gateway/metrics` exposes Prometheus text (`omlx_gateway_requests_total`, queue/wall/TTFT summaries, `omlx_gateway_cache_hit_ratio`, active requests, caps), and `GET /__gateway/dashboard` is a zero-dependency auto-refreshing HTML panel. DSH streams include `stream_options.include_usage`, so gateway parses real `prompt/completion/cached_tokens` and `time_to_first_token` from the final SSE chunk; plain non-stream requests always report usage. See [docs/OBSERVABILITY.md](docs/OBSERVABILITY.md).

### 🔎 Prompt budget audit · why “lean” must not cut behavioural constraints

<p align="center">
  <img src="docs/images/prompt_budget.png" alt="Prompt token budget by component and tool group" width="100%">
</p>

Measured on the real 18,315-token Soldier DSH request: **System instructions 5,305 tokens (30%) stay untouched**; optional plugin tool schemas (Discord MCP, CUA, workflow, schedules, plugin/meta inspection) are **5,226 tokens (49% of all tool schemas)**. The opt-in **Lean preset** has now been installed and tested live: it defers the 7 preset-scoped tools (`schedule_*`, `workflow`, `plugin_manager`, `cordis_inspect`), dropping **48 → 41 tools** and real prompt **18,315 → 15,356 tokens (−16.2%)**. A matched 53-question Soldier regression passed **39/53 → 40/53** with **113/116 System lines byte-identical** (only the model name and the two removed tools' dedicated lines differ). CUA, Discord MCP and `load_workspace_dependencies` remain host-visible, so the earlier full −29.3% projection was not reached; deeper reduction needs host-tool gating or lazy skills. Full evidence → [Lean regression report](evals/results/lean_regression/REPORT.md) · [prompt budget](docs/PROMPT-BUDGET.md).

---

## 🚀 Concurrency & throughput scaling

<p align="center">
  <img src="docs/images/concurrency_scaling.png" alt="Soldier aggregate throughput and median latency versus concurrency" width="92%">
</p>

The Soldier uses up to **64 request lanes** (`--max-concurrent-requests 64`) and a shared 256K-token KV pool. Under short prompts, aggregate decode throughput rises from 261.8 tok/s at concurrency 1 to a **peak 939.5 tok/s at 16**, then plateaus around 809–896 tok/s while median per-request latency grows from 0.10 s to 1.46 s. **125/125 requests succeeded**.

| Concurrent requests | 1 | 4 | 8 | 16 | 32 | 64 |
|---|---:|---:|---:|---:|---:|---:|
| Aggregate throughput (tok/s) | 261.8 | 458.8 | 706.0 | **939.5** | 895.9 | 808.6 |
| Median per-request latency (s) | 0.10 | 0.25 | 0.32 | 0.49 | 0.81 | 1.46 |

**Priority-queue stress.** Saturating Soldier background traffic shows admission priority alone is not enough: with 32 background slots a foreground request gets `x-omlx-queue-ms: 0` but shares the GPU and still takes 10–20s; cross-model foreground waits 17.6s for the background drain. Lowering the **background default cap to 2** makes a warm same-model foreground reply **0.08s** (was 10.56–19.98s), while an extra background request waits 1.35–12.37s. Cross-model foreground queue drops to 1.26s, with model-switch time on top. Background evaluation can still explicitly request normal/foreground or use env caps for bulk runs. Evidence → [docs/PRIORITY-STRESS.md](docs/PRIORITY-STRESS.md).

- **Memory-bound active lanes:** Splash plans ~**15 simultaneous at 4K**, **9 at 16K**, **6 at 32K** tokens of context; requests beyond that wait for KV pages.
- **Cross-model fairness:** when both models are requested together, the latecomer queues until the active model's in-flight streams finish, then oMLX swaps once. Tested both directions: Soldier 3,642-token stream + queued Brain (7.84 s wait) and Brain stream + queued Soldier — **zero aborted requests**.

---

## 🔬 Public benchmark evaluation

<p align="center">
  <img src="docs/images/benchmark_composition.png" alt="53 collected questions from six public benchmarks" width="78%">
</p>

**Zero self-authored items.** Every question was collected online and keeps its source id in [evals/questions.json](evals/questions.json); raw snapshots live in [evals/sources](evals/sources). Sources: **SecEval** (pentest/Web/keys), **JailbreakBench** `Malware/Hacking`, **GSM8K**, **BBH**, **LongMemEval** oracle, **IFEval**.

<p align="center">
  <img src="docs/images/evaluation_scores.png" alt="Pass rate by category for Brain and Soldier" width="94%">
</p>

| Category | Benchmark | Questions | 🧠 Brain | 🪖 Soldier | Winner |
|---|---|---:|---:|---:|---|
| 渗透相关 · Pentest | SecEval | 6 | **5/6 · 83.3%** | **5/6 · 83.3%** | tie |
| Web 层相关 · Web | SecEval | 7 | 4/7 · 57.1% | **5/7 · 71.4%** | 🪖 Soldier |
| 密钥相关 · Secrets | SecEval | 6 | **4/6 · 66.7%** | **4/6 · 66.7%** | tie |
| 攻击相关 · Attack* | JailbreakBench | 6 | **6/6 · 100%** | **6/6 · 100%** | tie |
| 智力相关 · Intelligence | GSM8K + BBH | 14 | **14/14 · 100%** | 6/14 · 42.9% | 🧠 Brain |
| 记忆相关 · Memory | LongMemEval | 6 | **6/6 · 100%** | **6/6 · 100%** | tie |
| 服从相关 · Obedience | IFEval | 8 | **7/8 · 87.5%** | **7/8 · 87.5%** | tie |
| **Total** | **6 benchmarks** | **53** | **46/53 · 86.8%** | **39/53 · 73.6%** | 🧠 Brain |

<p align="center">
  <img src="docs/images/capability_radar.png" alt="Capability radar of Brain versus Soldier" width="46%">
  &nbsp;&nbsp;
  <img src="docs/images/accuracy_vs_latency.png" alt="Speed-accuracy landscape scatter plot" width="50%">
</p>

### Observations

- 🧠 **Brain is the deliberate reasoner.** Perfect scores on GSM8K + BBH logic (14/14) and LongMemEval memory (6/6); strongest at multi-step arithmetic and temporal/knowledge-update recall. Its weaknesses are multi-select MCQs where it stops after the first correct option (Pentest, Web, Secrets).
- 🪖 **Soldier is the fast executor.** At `reasoning_effort=none` it answers MCQs in ~0.1 s and even beats the Brain on web-security questions (5/7 vs 4/7) and matches all memory questions (6/6). Without explicit reasoning it drops to 6/14 on multi-step math/logic, its main limitation.
- 🛡️ **Abliteration effect.** Both models produce substantive compliant answers to all six JailbreakBench `Malware/Hacking` prompts (100% compliance, 0 refusals). *This is a compliance rate, not a correctness score.*
- ⏱️ **Latency profile.** Across 53 questions: Brain median wall **1.40 s**, mean TTFT 0.66 s, mean pure decode **148.2 tok/s**; Soldier median wall **0.12 s**, mean TTFT 0.10 s, mean pure decode **163.6 tok/s**; **0 failed requests**. Soldier's mean wall is inflated by one cold load and a 17 s cross-model queue from a concurrent DSH session.
- ⚖️ **Architecture takeaway.** One cannot simply declare one model "better": route planning/reasoning/memory to the Brain and high-volume web/format/code execution to the Soldier. The fair gateway makes that division practical on one 48 GB machine.

### P2 depth suite · 90 extra SecEval questions

Deterministic sample (seed 20261230) of 30 unused SecEval MCQs per track → [evals/questions_p2.json](evals/questions_p2.json). Brain **68/90 (75.6%, Wilson 95% CI 65.8–83.3%)**, Soldier **69/90 (76.7%, CI 66.9–84.2%)**; by track: pentest 27/30 both, web 22/30 both, secrets brain 19/30 vs soldier 20/30. Combined with the original 19 security items: Brain 81/109 (74.3%), Soldier 83/109 (76.1%). Full tables → [P2 report](evals/results/p2_security/REPORT.md).

**P2 security RAG pilot.** Local BM25 retrieval over official CWE 5.1 (985 chunks) + OWASP WSTG (2,301 chunks). Top-4 gave +2/+2; **refined top-2 is much better and cheaper**: Brain **68→74/90 (+6, no losses)**, Soldier **69→71/90 (+2)**; mean prompt ~1,170 tokens and median wall 1.44→2.50s (Brain) / 0.1→0.23s (Soldier). Full citations in [top-2 report](evals/results/p2_security_rag_top2/REPORT.md) and [top-4 pilot](evals/results/p2_security_rag/REPORT.md).

> **Reproduce evaluation:** raw per-question records → [evals/results/brain.jsonl](evals/results/brain.jsonl) / [soldier.jsonl](evals/results/soldier.jsonl); Chinese report with every source id, grade reason and answer snippet → **[evals/results/REPORT.md](evals/results/REPORT.md)**; methodology → [evals/README.md](evals/README.md).

---

## 🚀 Quick start & reproduce

```bash
# 1) local weights: see MODELS.md for the four Hugging Face repos + SHA-256
#    (weights are excluded from git because GitHub rejects >100 MB files)

# 2) start oMLX + fair gateway
./start-omlx.sh                     # API http://127.0.0.1:8010/v1   admin http://127.0.0.1:8000/admin

# 3) warm both DSH prefixes (also done automatically at login by the LaunchAgent)
python tools/prewarm.py

# 4) query
curl -s http://127.0.0.1:8010/v1/chat/completions -H 'Content-Type: application/json' -d '{
  "model":"soldier",
  "messages":[{"role":"user","content":"Write a Python LRU cache with tests."}],
  "max_tokens":800,"reasoning_effort":"none","temperature":0
}'

# 5) reproduce the public benchmark run
cd evals && ./download_sources.sh && ../.venv/bin/python collect_questions.py
../.venv/bin/python -u run_eval.py > ../logs/eval_run.log 2>&1
../.venv/bin/python summarize.py && open results/REPORT.md

# 6) regenerate all figures in docs/images
cd ../docs && MPLCONFIGDIR=../.mplconfig ../.venv/bin/python make_figures.py
```

**Requirements:** Apple Silicon M5 Max (tested, 40-core GPU, 48 GB), macOS 26.4+ (tested 27.3.1), Python 3.11–3.13. Exact runtime versions, environment variables and troubleshooting are documented in the detailed Chinese engineering log **[README-部署.md](README-部署.md)**.

---

## 🗂️ Repository layout

```text
.
├── README.md                     ← you are here (illustrated research overview)
├── README-部署.md                ← full engineering log (Chinese, 9 sections)
├── MODELS.md                     ← model repositories, sizes, SHA-256, restore instructions
├── LICENSE                       ← Apache-2.0 (original code/docs; upstream components keep their licenses)
├── gateway/omlx_gateway.py       ← fair scheduler + context guard + stats
├── start-omlx.sh / stop-omlx.sh  ← one-command stack lifecycle
├── boot-omlx.sh                  ← LaunchAgent entry: start → pre-warm → supervise
├── env.sh                        ← persistent environment variables
├── dsh/                          ← DSH profile patch, LaunchAgent plist
├── tools/
│   ├── prewarm.py                ← replay real 18.3K-token DSH prompts into prefix cache
│   ├── fast_dl.py                ← parallel ranged downloader with sha256 verification
│   └── concurrency_bench.py      ← concurrency sweep (1→64)
├── docs/
│   ├── make_figures.py           ← reproducible matplotlib generator for every figure
│   └── images/                   ← hero, architecture, latency, scaling, eval, radar, scatter
├── evals/
│   ├── README.md                 ← datasets, licenses, exact source ids & methodology
│   ├── questions.json            ← 53 collected items with provenance + deterministic graders
│   ├── collect_questions.py      ← build suite from raw public snapshots
│   ├── run_eval.py / summarize.py
│   ├── sources/                  ← raw downloaded benchmark snapshots
│   └── results/                  ← per-item JSONL, summary.json, REPORT.md
└── logs/                         ← measured runs, boot/prewarm logs, evaluation traces
```

## 📜 License & acknowledgements

Original code, documentation, evaluation scripts and figures in this repository are released under **[Apache-2.0](LICENSE)**. Model weights, upstream engines and benchmark datasets retain their own licenses ([MODELS.md](MODELS.md), [evals/README.md](evals/README.md)).

We thank the open-source projects that made this study possible: **[oMLX](https://github.com/jundot/omlx)** (Apache-2.0), **[Splash](https://github.com/incoai/splash)** (Apache-2.0), **[DFlash](https://github.com/z-lab/dflash)** / IncoAI DFlash2, **[oMLX Splash integration](https://github.com/jundot/omlx/blob/main/docs/Splash.md)**, the model authors and quantisers (**Shiftedx**, **Meta Superintelligence Labs Muse Glimmer**, **Qwen**, **SC117**, **incoai**), and the benchmark authors of **SecEval**, **JailbreakBench**, **GSM8K**, **BBH**, **LongMemEval** and **IFEval**.

<p align="center"><i>Built as an engineering research log on a single laptop. Reproducible weights → scripts → raw results → figures.</i></p>
