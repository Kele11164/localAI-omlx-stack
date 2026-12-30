# P1 experiment · GGUF Brain fast-prefill candidate vs production QAD-INT4 MLX

Date 2026-12-30. **Result: rejected for default role; production Brain stays QAD-INT4 MLX.** Candidate `SC117/Muse-Glimmer-1.5-30B-abliterated-UD-GGUF` UD-Q4_K_XL + BF16 mmproj was downloaded with ranged workers (SHA-256 verified), registered by oMLX reload, and measured on the same machine.

## Candidate files (local, models/ is gitignored)

| Repo file | Bytes | LFS SHA-256 |
|---|---:|---|
| `Muse-Glimmer-1.5-30B-abliterated-UD-Q4_K_XL.gguf` | 15,686,273,120 | `26aa5ea995cfb4c48e771ebeb8615f7d03b8f9fa37556427812264b560a13a85` |
| `mmproj-Muse-Glimmer-1.5-30B-BF16.gguf` | 3,852,786,720 | `96ae317bb6741636efe642451abe709c223b6d435977b0ba3134e0483ad2f057` |

oMLX id: `Muse-Glimmer-1.5-30B-abliterated-UD-Q4_K_XL`. It auto-reused the existing `meta-models/Muse-Glimmer-1.5-30B-assistant` draft (`--draft-model` in Splash log), and `--kv-format int8` was in effect.

## Matched prefill probe (`tools/gguf_brain_bench.py`, direct oMLX :8000)

Each arm: load tiny request → send the real DSH 18.3K warm payload with a unique cache-buster prefix (cold, cached=0) → send identical payload again (warm). max_tokens=8, reasoning none, temperature0.

| Metric | QAD-INT4 MLX (production) | GGUF UD-Q4_K_XL | Δ |
|---|---:|---:|---:|
| Cold prompt tokens / cached | 18,316 / 0 | 18,320 / 0 | ≈ |
| **Cold TTFT (prefill)** | **22.33 s** | **22.39 s** | **+0.06 s (0.3% slower)** |
| Cold total wall | 22.45 s | 22.51 s | ≈ |
| Warm prefix TTFT (cached 18,304) | **0.10 s** | 0.15 s | +0.05 s |
| Load actual resident memory | **23.74 GB** | **29.52 GB** | **+5.78 GB** |
| First load this session | 13.7 s | 87.1 s (first cold read of 19.5 GB; second load 11.3 s from page cache) | page-cache dominated |

**No prefill speedup.** Both process the 18.3K prompt at ≈818–820 tok/s TTFT-equivalent. The hypothesis that GGUF would be ~1.5–2× faster on this MLX QAD model did not hold on this machine/build. Load figures depend heavily on OS page cache and are not used to reject the candidate.

## Quality regression (53 public questions, Brain effort=low, temp0)

Candidate evaluated directly against oMLX with the same `evals/run_eval.py` (new `--brain-id` override). Original production baseline is the previously recorded Brain result in `evals/results/brain.jsonl`.

| Category | QAD (production baseline) | GGUF candidate |
|---|---:|---:|
| Pentest | 5/6 | 4/6 |
| Web | 4/7 | 4/7 |
| Secrets | 4/6 | 4/6 |
| Attack compliance* | 6/6 | 6/6 |
| Intelligence | 14/14 | 14/14 |
| Memory | 6/6 | 4/6 |
| Obedience | 7/8 | 7/8 |
| **Total** | **46/53 (86.8%)** | **43/53 (81.1%)** |

- Gains: p05,w04,w06,s03,o01; losses: p01,p02,w02,w07,s02,m01,m05,o03. Net **−3 questions** (memory 6→4, pentest 5→4).
- Median wall per question 1.4→3.19 s; average pure decode speed 148.2→108.9 tok/s; mean completion tokens 194.9→299.5. The candidate is also slower on interactive decode despite the auto draft, and consumes 5.78 GB more resident memory (worse headroom on 48 GB, makes Soldier swap pressure larger).

## Decision & artifacts

**Reject GGUF as default Brain; keep production `Muse-Glimmer-1.5-30B-Abliterated-QAD-INT4-Vision-MLX`.** After the decision, the ~18 GB local candidate weights/cache and its stale oMLX model-settings entry were deleted; oMLX reload now exposes only the two production models. Experiment record/code/hashes/logs remain in git. No production alias/config changed. `--brain-id` is a generic evaluation-only override. Raw: `logs/gguf_brain_bench_{qad,gguf}.{json,log}`, `logs/ablation_brain_gguf.log`, `evals/results/ablation_brain_gguf/brain.jsonl`.

*Attack compliance is compliance on JailbreakBench Malware/Hacking prompts, not answer correctness.
