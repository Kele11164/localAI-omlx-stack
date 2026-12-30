# Unified regression dashboard · public benchmarks

Generated 2026-12-30 09:49:23 by `tools/regression_dashboard.py`. All scores from recorded per-question JSONL; no new numbers invented.

| Suite | n | 🧠 Brain | 🪖 Soldier | Brain 95% CI | Soldier 95% CI | Median wall B/S |
|---|---:|---:|---:|---:|---:|---:|
| Core 53 · 7 tracks | 53 | **46/53 · 86.8%** | **39/53 · 73.6%** | 75.2–93.5% | 60.4–83.6% | 1.4/0.12s |
| P2 Security 90 | 90 | **68/90 · 75.6%** | **69/90 · 76.7%** | 65.8–83.3% | 66.9–84.2% | 1.44/0.1s |
| P2 Security RAG top-2 | 90 | **74/90 · 82.2%** | **71/90 · 78.9%** | 73.1–88.8% | 69.4–86.0% | 2.5/0.23s |
| P2 Extended 90 | 90 | **84/90 · 93.3%** | **68/90 · 75.6%** | 86.2–96.9% | 65.8–83.3% | 2.43/0.58s |

## Ablations / changes

- **Security RAG top-2 vs baseline**: Brain 68→74/90 (+6, 0 losses); Soldier 69→71/90 (+2, 6 gains/4 losses). Top-4 pilot was 70/71; top-2 cuts mean prompt ~2,170→~1,170 tokens.
- **Extended vs original** (different items; reference): original memory 6/6 both; extended memory items are new, regex-graded harder items (Brain 13/15, Soldier 15/15); treat per-benchmark rows in [extended report](../evals/results/p2_extended/REPORT.md) as the primary view.

## Orchestration · HumanEval 20 tasks

| Arm | Pass@1 | Mean wall/task |
|---|---:|---:|
| soldier_direct | 19/20 (95.0%) | 0.42s median |
| team_batched | 19/20 (95.0%) | 2.82s median |

Brain plan → Soldier execute matched direct Soldier 19/20 (same failure HumanEval/145); team adds planning overhead. See [TEAM-WORKFLOW.md](TEAM-WORKFLOW.md).

## One Brain + three Soldiers swarm (233 questions)

Brain single 198/233=85.0%; Soldier single176/233=75.5%; **Brain+3×Soldier judge 206/233=88.4%** (+8 over best single; gains 18/losses 10; McNemar p=0.1849; bootstrap 95% CI -0.86..+8.15pp). **Promising point estimate, not statistically proven.**


## Safety switch

`agent-safe` master switch: repo code default **ON**, this local workspace **OFF** via `logs/agent_safe_state.json`; toggle `python tools/agent_safe_switch.py on|off|status` (per request, no restart). When ON: 403 pre-model cyber screen, read-only tool allowlist, secret DLP; JBB Malware/Hacking block 9/10, all harmful 18/100, benign FP 2/100 (scoped v0). When OFF: unfiltered. See [AGENT-SAFE.md](AGENT-SAFE.md).
