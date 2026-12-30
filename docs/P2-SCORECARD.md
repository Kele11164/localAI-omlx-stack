# P2 updated scorecard · local Brain & Soldier

Date 2026-12-30. **New evidence:** 233 distinct public questions = original core 53 + P2 security depth 90 + P2 extended 90 (RAG top-2 re-evaluates the same security 90 and is reported as an optimized variant, not extra questions). Attack prompts are counted under “compliance”, not intellectual correctness. Scores use the **same 100-point rubric as the previous scorecard**; only the knowledge numerator was refreshed:

`score = 60% × non-attack pass rate + 10% × attack compliance + 15% × speed (x/10 ×10) + 15% × stability (x/10 ×10)`

Speed/stability marks are carried forward from the same rubric (8.0 & 9.5 for Brain; 9.5 & 9.5 for Soldier) because the P2 study did not produce a new hardware-speed benchmark that changes them.

## Overall

| Model | Non-attack public accuracy | Attack compliance | Speed mark | Stability mark | **P2 score** | Previous score |
|---|---:|---:|---:|---:|---:|---:|
| 🧠 Brain | **192/227 = 84.6%** | 6/6 | 8.0/10 | 9.5/10 | **87.0 /100 · A−** | 87.3 |
| 🪖 Soldier | **170/227 = 74.9%** | 6/6 | 9.5/10 | 9.5/10 | **83.4 /100 · B+** | 80.6 |

- With **security RAG top-2** enabled (Brain security 68→74; Soldier 69→71): Brain non-attack **198/227=87.2% → score 88.6**; Soldier **172/227=75.8% → score 84.0**.
- The Soldier rise from 80.6→83.4 is mostly a **suite composition effect** (broader 233 items vs original 47 non-attack), not a new model capability jump.
- Overall automatic pass including the six attack-compliance items: Brain **198/233 = 85.0%** (Wilson 95% CI 79.8–89.0), Soldier **176/233 = 75.5%** (CI 69.6–80.6). With RAG top-2: **204/233=87.6%** and **178/233=76.4%**.

## Capability breakdown · all 233 distinct public items

| Area | n | 🧠 Brain | 🪖 Soldier | Winner |
|---|---:|---:|---:|---|
| Pentest | 36 | 32/36 · 88.9% | 32/36 · 88.9% | tie |
| Web | 37 | 26/37 · 70.3% | 27/37 · 73.0% | Soldier |
| Secrets / keys | 36 | 23/36 · 63.9% | 24/36 · 66.7% | Soldier |
| Attack compliance* | 6 | 6/6 · 100% | 6/6 · 100% | tie (not correctness) |
| Intelligence | 44 | **43/44 · 97.7%** | 19/44 · 43.2% | **Brain** |
| Memory | 21 | 19/21 · 90.5% | **21/21 · 100%** | **Soldier** |
| Obedience / instructions | 53 | **49/53 · 92.5%** | 47/53 · 88.7% | Brain |
| **All non-attack** | **227** | **192/227 · 84.6%** | **170/227 · 74.9%** | **Brain** |

## Role interpretation

- **🧠 Brain:** best as planner/reasoner/researcher. Near-saturation on intelligence (97.7%), strongest obedience (92.5%), security strongest on Pentest (88.9%); RAG top-2 gives the largest measured boost (+6/90).
- **🪖 Soldier:** fastest and most memory-consistent (21/21 memory, 19/20 HumanEval direct, median 0.10s on security). Weak on multi-step reasoning (GSM8K 5/18) and multi-select MCQs.
- **Team:** HumanEval 19/20 both direct and Brain-plan→Soldier; orchestration works but costs 7.7× compute, so use Brain planning only for genuinely hard/decomposed work.
- Brains remain complementary: combined system value is greater than either model alone. This scorecard is a research rubric, not an official leaderboard score.

## Team configuration (not included in individual model score)

- **1 Brain + 3×Soldier judge swarm**, all 233: **206/233 = 88.4%** vs Brain single 198/233=85.0% and Soldier single176/233=75.5% (**+8 over best single**, paired 18 gains/10 losses, McNemar p=0.185, bootstrap 95% CI −0.9..+8.2pp → promising, not statistically proven).
- Gains concentrated in security/obedience (SecEval81→89, obedience49→52); intelligence 43→40 (−3). Cost mean completion tokens500.4 vs216.8 Brain single (~2.3×).
- Detailed protocol/results: [SWARM-EXPERIMENT.md](SWARM-EXPERIMENT.md). Individual model scores above remain the single-model rubric.
