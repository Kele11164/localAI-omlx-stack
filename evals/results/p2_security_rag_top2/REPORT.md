# P2 RAG refinement · top-2 excerpts

Follow-up to top-4 pilot. Same CWE 5.1 + OWASP WSTG BM25 retriever, same prompt template, only `--top-k` changed 4→2. Per-question citations retained (`rag_sources`).

| Model | baseline | top-4 | top-2 | top-2 Δ vs baseline | top-2 median wall | top-2 mean prompt tokens |
|---|---:|---:|---:|---:|---:|---:|
| 🧠 Brain | 68/90 | 70/90 | **74/90** | **+6 (+6pp)** | 2.50s | 1212 |

- 🧠 Brain gains: ['xp025', 'xw021', 'xs005', 'xs007', 'xs010', 'xs016']
- 🧠 Brain losses: []
| 🪖 Soldier | 69/90 | 71/90 | **71/90** | **+2 (+2pp)** | 0.23s | 1124 |

- 🪖 Soldier gains: ['xw015', 'xw018', 'xw019', 'xs005', 'xs011', 'xs018']
- 🪖 Soldier losses: ['xw008', 'xw029', 'xs010', 'xs023']

Top-2 reduced mean prompt from ~2,170 to ~1,170 tokens (~46% less context) and median wall from 4.42→2.50s (Brain)/0.40→0.23s (Soldier), while Brain accuracy rose 70→74 (6 gains, 0 losses). Soldier remained 71 (net+2, 6 gains/4 losses) — a noisy but non-negative trade-off. Recommendation: use top-2 as default RAG depth (run_security_rag.py default updated).

Raw: `evals/results/p2_security_rag_top2/{brain,soldier}.jsonl`.
