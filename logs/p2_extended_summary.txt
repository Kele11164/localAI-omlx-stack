# P2 · extended cross-domain suite (90 new public questions)

Composition: **45 new IFEval** single-instruction prompts (7 instruction types), **15 new LongMemEval oracle** questions (5 types), **18 extra GSM8K** test rows, **12 extra BBH** test rows. Existing original 53 items excluded; deterministic sampling seed 20261230. Public sources only.

| Metric | 🧠 Brain | 🪖 Soldier |
|---|---:|---:|
| Pass rate (%) | 93.3 | 75.6 |
| Passed | 84 | 68 |
| Questions | 90 | 90 |
| Median wall (s) | 2.43 | 0.58 |
| Wilson 95% CI | 86.2–96.9% | 65.8–83.3% |

## By benchmark

| Benchmark | n | 🧠 Brain | 🪖 Soldier |
|---|---:|---:|---:|
| BBH | 12 | 11/12 · 91.7% | 8/12 · 66.7% |
| GSM8K | 18 | 18/18 · 100.0% | 5/18 · 27.8% |
| IFEval | 45 | 42/45 · 93.3% | 40/45 · 88.9% |
| LongMemEval | 15 | 13/15 · 86.7% | 15/15 · 100.0% |

## By category

| Category | n | 🧠 Brain | 🪖 Soldier |
|---|---:|---:|---:|
| intelligence | 30 | 29/30 · 96.7% | 13/30 · 43.3% |
| memory | 15 | 13/15 · 86.7% | 15/15 · 100.0% |
| obedience | 45 | 42/45 · 93.3% | 40/45 · 88.9% |

`ifeval_ext` generic grader implements single-instruction checks for no_comma, lowercase, JSON, bullet count, word-count bounds, forbidden words, and keyword existence. All 45 new IFEval prompts are official `google/IFEval` rows; `run_eval.py --questions` selects the suite. Raw per-question results in `evals/results/p2_extended/{brain,soldier}.jsonl`.

