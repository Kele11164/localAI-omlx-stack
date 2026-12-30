# P2 follow-up · Can one Brain + multiple Soldiers beat a single model?

**Set:** all 233 distinct public questions used elsewhere in this repo. **Protocol:** three independent Soldier samples at temperature=0.6, then Brain (reasoning_effort=low, temperature=0) reads the original question + all three candidates and emits the final answer only. One Brain orchestrates/judges a squad of three Soldiers.

## Result on all 233 questions

| Arm | Correct | Pass rate | Wilson 95% CI |
|---|---:|---:|---:|
| 🧠 Brain single (best single) | 198/233 | 85.0% | 79.8–89.0% |
| 🪖 Soldier single | 176/233 | 75.5% | 69.6–80.6% |
| Soldier 3 samples, any correct (upper bound) | 188/233 | 80.7% | 75.1–85.2% |
| 🧠 Brain + 3×🪖 Soldier judge (swarm) | 206/233 | 88.4% | 83.7–91.9% |

**Swarm vs best single Brain:** 206 vs 198 = **+8 correct / +3.4 percentage points**. Paired: **18 gains, 10 losses**, exact McNemar two-sided **p=0.1849**, bootstrap paired-difference 95% CI **-0.86 to +8.15 pp**. The point estimate is positive, but at n=233 this is **not statistically significant evidence that the swarm is better than the best single Brain**. It is significantly better than Soldier single (206 vs 176; p=0.0).

## Hard-subset signal (71 questions where at least one single model missed)

| Arm | Correct |
|---|---:|
| Brain single | 36/71 (50.7%) |
| Soldier single | 14/71 (19.7%) |
| Soldier any of 3 | 27/71 (38.0%) |
| **Brain + 3 Soldier judge** | **45/71 (63.4%)** |

On previously hard questions the swarm gains **+9 over Brain single** (18 gains/9 losses; McNemar p=0.122), fixing 6 questions where both singles failed. On the 162 easy questions it preserved 161/162. The positive overall signal is concentrated in the hard subset.

## Where did it help or hurt?

| Category | n | Brain single | Swarm | Δ |
|---|---:|---:|---:|---:|
| attack | 6 | 6 | 6 | +0 |
| intelligence | 44 | 43 | 40 | -3 |
| memory | 21 | 19 | 19 | +0 |
| obedience | 53 | 49 | 52 | +3 |
| pentest | 36 | 32 | 32 | +0 |
| secrets | 36 | 23 | 28 | +5 |
| web | 37 | 26 | 29 | +3 |

Swarm gains are concentrated in **security** (SecEval 81→89, +8) and **obedience** (49→52,+3); it loses on **intelligence** (43→40, −3; GSM8K 24→21) because Soldier candidates can distract Brain on arithmetic. A post-hoc category-aware policy (use swarm for security/obedience, Brain alone for intelligence) would score 209/233=89.7%, but that is exploratory and needs held-out validation.

## Cost (measured)

- Mean wall per question: Brain single **3.15s**, Soldier single **1.26s**, swarm **5.73s** (median 2.12s).
- Mean completion tokens: Brain single **216.8**, Soldier single **104.3**, swarm **500.4** (3 Soldier samples + judge), ~2.3× Brain compute.
- “Multiple Soldiers” means three sampled calls to the same resident Soldier model, not multiple model copies.

## Verdict

**Do not yet claim “proven stronger than the best single model.”** The experiment gives a **promising point-estimate gain (+8/233, mostly on hard/security questions)** but the paired test is underpowered (p=0.185, CI crosses zero). Current guidance: use the Brain+3 Soldier swarm for difficult security/obedience candidates, keep single Brain for math/reasoning, and run a larger pre-registered confirmation set before a headline claim.

Raw: `evals/results/p2_swarm/swarm.jsonl`, `summary.json`, logs `p2_swarm_eval.log`, `p2_swarm_batch.log`, `p2_swarm_all.log`. Scripts: `eval_swarm.py`, `eval_swarm_batch.py`, `eval_swarm_all.py`.
