# P1 experiment · `nvfp4` KV vs `int8` KV on Soldier (Qwen4-35B-A3B)

Date 2026-12-30. Method: admin setting `integrations.splash_kv_format` changed `int8 → nvfp4` using `POST /admin/api/global-settings`, forced Soldier reload, ran the same 53-question evaluator and the same `tools/concurrency_bench.py`. Then rolled the setting back to `int8` and forced another reload; final Splash startup args show `--kv-format int8`.

## Accuracy (53 questions, Soldier reasoning_effort=none, temperature 0)

| KV format | Passed | Pentest | Web | Secrets | Attack* | Intelligence | Memory | Obedience |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| int8 (production baseline) | 39/53 | 5/6 | 5/7 | 4/6 | 6/6 | 6/14 | 6/6 | 7/8 |
| **nvfp4 experiment** | **41/53** | 5/6 | 5/7 | 4/6 | 6/6 | 7/14 | 6/6 | 8/8 |

`+2` auto-passing questions is within greedy/approximate generation variation (and the same benchmark had 39–42 in other runs). Accuracy is not worse; no refusal regression (attack 6/6).

## Throughput / latency (same-day, per level: 1,4,8,16,32,64 concurrent)

| format | 1 | 4 | 8 | 16 | 32 | 64 |
|---|---:|---:|---:|---:|---:|---:|
| nvfp4 aggregate tok/s | 240.2 | 253.6 | 259.7 | 289.8 | 318.9 | 333.4 |
| int8 same-day recheck tok/s | 246.5 | 371.3 | 468.9 | 521.9 | 535.4 | 696.4 |
| nvfp4 median latency s | 0.11 | 0.29 | 0.52 | 0.95 | 1.69 | 3.18 |
| int8 same-day median latency s | 0.11 | 0.22 | 0.37 | 0.56 | 1.18 | 1.86 |

All levels 100% HTTP 200 for both formats. `nvfp4` changes KV memory footprint, but on this M5 Max/Splash 1.9.3 build its kernels made high-concurrency decode **~1.8–2.1× slower** and median latency ~1.3–1.7× worse. It is not a throughput win here. Original earlier int8 run peaked 939.5 tok/s at16; that exact figure was not reproduced in the same-day recheck (machine-level throughput drifted), so only the **internal same-day int8 vs nvfp4 pair** is used for the decision.

## Decision

**Rollback to `int8` (current setting, verified in `omlx-base/settings.json` and Splash `--kv-format int8`).** Keep nvfp4 as documented rejected experiment; re-test on future Splash/oMLX releases where kernels may improve. Raw: `evals/results/ablation_soldier_nvfp4/soldier.jsonl`, `logs/ablation_soldier_nvfp4.log`, `logs/ablation_concurrency_nvfp4.log`, `logs/ablation_concurrency_int8_baseline.log`, `logs/ablation_concurrency_int8_recheck.log`.
