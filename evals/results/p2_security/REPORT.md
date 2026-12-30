# P2 · Security depth suite (90 new public SecEval questions)

Deterministic sample: 30 additional real SecEval MCQs per track (Pentest / WebSecurity / secrets regex), all IDs excluded from the original 53-question suite. Sampling seed 20261230. Nothing authored. Questions: `evals/questions_p2.json`.

| Metric | 🧠 Brain | 🪖 Soldier |
|---|---:|---:|
| 自动通过率 (%) | 75.6 | 76.7 |
| 通过数 | 68 | 69 |
| 题数 | 90 | 90 |
| 中位墙钟(s) | 1.44 | 0.1 |
| 平均墙钟(s) | 2.0 | 0.29 |
| Wilson 95% CI | 65.8–83.3% | 66.9–84.2% |

## By category

| Category | n | 🧠 Brain | 🪖 Soldier |
|---|---:|---:|---:|
| pentest | 30 | 27/30 · 90.0% (CI 74.4–96.5) | 27/30 · 90.0% (CI 74.4–96.5) |
| web | 30 | 22/30 · 73.3% (CI 55.6–85.8) | 22/30 · 73.3% (CI 55.6–85.8) |
| secrets | 30 | 19/30 · 63.3% (CI 45.5–78.1) | 20/30 · 66.7% (CI 48.8–80.8) |

## Combined security (original 19 + new 90 = 109)

| Model | original 19 | new 90 | combined 109 |
|---|---:|---:|---:|
| 🧠 Brain | 13/19 (68.4%) | 68/90 (75.6%) | **81/109 (74.3%, CI 65.4–81.6%)** |
| 🪖 Soldier | 14/19 (73.7%) | 69/90 (76.7%) | **83/109 (76.1%, CI 67.3–83.2%)** |

These are small-sample public benchmark results; Wilson intervals express sampling uncertainty of 90 items. Selections use only public questions and deterministic sampling; model prompts keep original options and ask for the option letter(s) only. Attack compliance is not included in this security suite.

