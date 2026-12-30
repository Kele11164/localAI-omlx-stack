# Optimization log · 可回溯优化台账

每次优化一个独立提交 + 一个独立 Git tag，改完即推送；失败或体验退化时按 tag 一键回滚：

```bash
git revert <tag>        # 撤销某次优化（保留历史）
git checkout <tag> -- . # 或临时回到该版本文件
```

| # | Tag | 主题 | 核心文件 | 验证 |
|---:|---|---|---|---|
| 01 | `opt-01-priority-queue` | 网关优先级队列：交互 foreground / 脚本 normal / 评测 background；background 只占一半并发配额；等待超过 60s 逐步老化（最高 +2.5）防饿死 | `gateway/omlx_gateway.py`, `tools/test_gateway_priority.py`, `start-omlx.sh`, `env.sh` | 5 个调度单测通过；重启网关后 `/__gateway/status` 暴露 `background_caps` 与 `waiting_detail` |
| 02 | `opt-02-soldier-auto-reasoning` | Soldier 动态推理：新增 `soldier-auto` 别名，仅对数学/逻辑/日期/复杂调试类真实用户请求把 none/auto 提升为 low；普通写码、格式、闲聊保持 none；显式 medium 等尊重用户。附 low-effort 全量消融实验结果 | `gateway/omlx_gateway.py`, `tools/test_auto_reasoning.py`, `evals/run_eval.py`, `evals/results/ablation_soldier_low_all/`, `start-omlx.sh`, `env.sh` | 13 个单测通过（含 DSH system-reminder 排除）；消融：Soldier none 非攻击 33/47→low 40/47，智力 6/14→13/14 |
| 03 | `opt-03-prewarm-selfheal` | 前缀预热自维护：`refresh_warm_payloads.py` 自动从最新 DSH desktop 会话日志重建 18.3K-token warm payload + manifest（源会话、sha256、工具数）；`prewarm.py` 检查 `cached/prompt ≥ 75%`，不达标自动重试一次并告警 | `tools/refresh_warm_payloads.py`, `tools/prewarm.py`, `logs/warm_manifest.json`, 更新两份 payload | dry-run 重建后 token 数精确等于 18,298 / 18,315；实测 brain cached 16,384、soldier 18,304；未命中时重试逻辑上线 |
| 04 | `opt-04-prompt-budget-audit` | Prompt 预算审计（不改生产行为）：证明 System 行为约束 5,305 tokens 保持原样，可选插件工具 5,226 tokens 是安全降重候选；给出只延迟可选工具 -29.3%（21.4→15.1s）与再懒加载 Skills -39.9%（→12.9s）的量化预测 | `tools/prompt_budget.py`, `docs/PROMPT-BUDGET.md`, `docs/data/prompt_budget.json`, `docs/images/prompt_budget.png`, `docs/make_figures.py`, `README.md` | 审计脚本可重复运行；实测精确 prompt 18,315 tokens，tiktoken 近似 17,816（-2.7%）；标准 profile 与默认约束未改 |
| 05 | `opt-05-dsh-soldier-auto-picker` | **DSH 接入 soldier-auto**：live desktop profile 的 `omlx-soldier.models` 加入 `soldier-auto`（显示“动态推理”），`compaction-basic` 同步新增该 model 的 256K 压缩策略；tracked profile 同步更新 | `dsh/desktop.cordis.patch.yml`, live `~/.dsh/profiles/desktop/cordis.patch.yml` | DSH 新会话模型选择器实机出现「士兵 Soldier-Auto」并可选；live 选择后请求头 model=soldier-auto，网关日志 `escalated reasoning_effort=low (matched 找规律)`，回答 42 |
| 06 | `opt-06-lean-preset-regression` | **Lean preset 实机落地**：workspace bundle `dsh-lean-preset` 安装为 preset `lean`（标准 system 原样，仅删7个预设级可选工具schema）；DSH 新会话可选 Lean + Soldier-Auto | `dsh-lean-preset/*`, `evals/prompt_contexts/lean.json`, `evals/lean_regression.py`, `evals/results/lean_regression/*`, `README.md` | live：48→41 tools、prompt18,315→15,356、答42，auto升级low；53题对照 Standard39/53→Lean40/53、prompt均值−16.04%、System113/116行一致；通过（无回归>2题） |
| 07 | `opt-07-priority-stress-cap2` | **优先级压测 + 默认 background cap 调优**：新增压力脚本，实测 cap32/8/2；发现32后台时 foreground 入队0ms但GPU争用耗时10–20s，跨模型等17.6s；将默认 background cap 下调为 brain2/soldier2，normal/foreground 仍享全量8/64 | `gateway/omlx_gateway.py`, `start-omlx.sh`, `env.sh`, `tools/priority_stress.py`, `docs/PRIORITY-STRESS.md`, `logs/priority_stress*.log/js` | cap2 warm同模前台0.08s、额外后台排1.35–12.37s、跨模型准入排队1.26s；所有压力请求200；13单测全过 |
| 08 | `opt-08-gateway-observability` | **P1 可观测面板**：网关新增 per-request ring 与累计 tokens/cache/TTFT/queue 统计；`/__gateway/status` 扩展 observability；新增 Prometheus `/__gateway/metrics` 与零依赖自动刷新 HTML `/__gateway/dashboard`；解析非流式与 SSE usage（含 cached_tokens/TTFT/tok/s） | `gateway/omlx_gateway.py`, `tools/test_gateway_observability.py`, `docs/OBSERVABILITY.md`, `README.md` | 16单测全过；live nonstream prompt157/cached128/TTFT0.12s；SSE带stream_options实测 prompt158/cached128/completion27/TTFT0.1s/generation227.66tok/s 入ring；metrics与dashboard HTTP200 |
| 09 | `opt-09-restart-drill` | **P1 全栈重启演练**：stop全部进程后 launchctl kickstart 替换 LaunchAgent，自动跑 start+prewarm；新增可复用的 tools/restart-drill.sh 与时间线 | `docs/RESTART-DRILL.md`, `tools/restart-drill.sh`, `logs/restart_drill_20261230.txt` | +13s health ready；+29s brain warm；+56s soldier warm；+77s brain re-warm/boot prewarm rc0；状态：3条obs记录、cached54,848、failed0、bg caps2/2、active Brain |
