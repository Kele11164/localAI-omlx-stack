# P2 · Brain plans → Soldier executes (real orchestrated workflow)

Implementation: `evals/eval_team_batch.py` (reuses `evals/eval_team_humaneval.py` helpers). Pipeline:

1. **Plan phase:** Brain (`reasoning_effort=none`, `max_tokens=256`) receives each public HumanEval prompt and returns a concise algorithm/edge-case plan, no final code required. All 20 prompts are planned in one batch so Brain stays resident.
2. **Execute phase:** Soldier (`none`, `max_tokens=1024`) receives the original HumanEval prompt + Brain plan and writes the full Python implementation in one code block.
3. Extract code, run the official HumanEval `test` plus `check(entry_point)` in a fresh isolated Python subprocess (`-I -c`, 5 s timeout). 20 tasks selected by deterministic seed `20261230` from the 164 public tasks in `evals/sources/HumanEval.parquet` (Apache-2.0, OpenAI HumanEval).

## Result (same 20 official tasks)

| Arm | Pass@1 | Mean wall/task | Median wall/task |
|---|---:|---:|---:|
| Soldier direct | **19/20 (95.0%)** | **0.44 s** | **0.42 s** |
| Brain plan → Soldier execute (batched) | **19/20 (95.0%)** | 3.39 s | 2.82 s |

- Both arms fail the same task: `HumanEval/145`. Gains 0, losses 0. Plan phase total 46.5s; mean plan 2.33s/task, mean code 1.06s/task.
- 2/20 Brain plans were empty because the 256-token planning cap was fully consumed by reasoning tokens (253 each, HumanEval/110 & /142); Soldier still solved both because the original prompt was present. Add empty-plan retry/fallback for production robustness.
- **Readout:** the orchestration is real, end-to-end and correct, but on easy HumanEval tasks Soldier already saturates 95%; Brain planning adds ~7.7× compute with no score gain. Route routine code generation directly to Soldier; reserve the planner pipeline for tasks needing decomposition/ambiguity. Direct per-task alternating Brain↔Soldier costs ~20s model swap per task (observed early run), so the batched two-phase design is essential for throughput.
- An earlier low-effort planner run was aborted after 2 tasks at 27s/task due to cross-model swapping; records not used in the final score.

Raw: `logs/p2_team_humaneval_batch.log`, `evals/results/p2_team_humaneval/{soldier_direct,team_batched}.jsonl`. Re-run: `.venv/bin/python evals/eval_team_humaneval.py --n 20 --arms soldier_direct && .venv/bin/python evals/eval_team_batch.py`.
