# P2 · Security RAG pilot (CWE 5.1 + OWASP WSTG BM25)

Corpus: official CWE 5.1 XML catalog (985 chunks) + OWASP WSTG master Markdown (2,301 chunks) = **3,286 chunks**. Dependency-free BM25 (k1=1.5,b=0.75), question+options as query, top-4 diverse excerpts (max2 per source document), each excerpt includes title/URL; prompt asks the model to use references when relevant. Same 90 SecEval questions, temperature0, default effort; only retrieval context changed.

| Model | Baseline | RAG | Δ | Baseline median wall | RAG median wall | Prompt tokens base→RAG |
|---|---:|---:|---:|---:|---:|---:|
| 🧠 Brain | 68/90 | 70/90 | +2 | 1.44s | 4.42s | 308→2193 |
| 🪖 Soldier | 69/90 | 71/90 | +2 | 0.1s | 0.4s | 185→2141 |

| Category | Baseline Brain | RAG Brain | Baseline Soldier | RAG Soldier |
|---|---:|---:|---:|---:|
| pentest | 27/30 | 27/30 | 27/30 | 27/30 |
| web | 22/30 | 23/30 | 22/30 | 22/30 |
| secrets | 19/30 | 20/30 | 20/30 | 22/30 |

## Gains / losses
- **🧠 Brain**: +3 gains ['xw021', 'xs007', 'xs009']; -1 losses ['xs017']
- **🪖 Soldier**: +5 gains ['xw015', 'xw019', 'xs005', 'xs011', 'xs018']; -3 losses ['xw008', 'xw029', 'xs023']

## Readout

RAG is scored by the same exact-MCQ grader as baseline. A positive Δ means the referenced excerpts helped on this sample; noisy single-question swaps are expected. Full per-question retrieval citations are stored in each RAG JSONL row under `rag_sources`. No questions were authored; queries are the original SecEval question/choices and references are public CWE/WSTG docs.

