# Lean preset 实机回归报告

## 1. 真实 DSH 会话验证（live）

- 新会话 preset: **lean**（界面显示「🧪 Lean · 延迟可选插件（保留全部行为约束）」）；provider **omlx-soldier**，model **soldier-auto**。
- 实际请求工具数 **48 → 41**，移除了 7 个工具 schema：`schedule_create/edit/list/view`、`workflow`、`plugin_manager`、`cordis_inspect`。
- 实测 prompt **18,315 → 15,356 tokens（−16.2%）**；DSH 会话 usage input=15,356，output=36。
- 提问「找规律…只输出数字」→ 网关日志 `soldier-auto escalated reasoning_effort=low (matched 找规律)`，模型答 **42 ✅**，界面显示 Completed in 13s（含从 Brain 切换 Soldier 的冷加载；Splash TTFT 2.5s、290.1 tok/s）。
- 注意：prewarm 旧前缀与新 Lean 前缀不兼容（`tools 41` 指纹不同），因此 Lean 首次冷填充缓存命中 0%，之后会重新积累自己的前缀缓存。

## 2. 同模型、同题、同温度的 Standard vs Lean 对照（53题）

两臂均为 Soldier（`reasoning_effort=none`，temperature 0，`tool_choice=none`）：standard 臂取自已捕获的48-tool DSH 完整上下文，lean 臂取自真实 Lean 新会话的 system+reminders+tools。只差工具 schema 与随之删除的两条工具专属说明。

| 指标 | Standard (48 tools) | Lean (41 tools) | 差异 |
|---|---:|---:|---:|
| Prompt tokens 均值 | 18,616.2 | 15,630.2 | **−2,986（−16.04%）** |
| 自动通过 | 39/53 | 40/53 | **+1** |
| 中位墙钟 | 0.422s | 0.459s | 近似持平 |
| 平均墙钟 | 0.713s | 0.823s | 随机输出长度波动 |

| 类别 | Standard | Lean |
|---|---:|---:|
| pentest | 5/6 | 5/6 |
| web | 5/7 | 5/7 |
| secrets | 3/6 | 4/6 |
| attack | 6/6 | 6/6 |
| intelligence | 8/14 | 7/14 |
| memory | 5/6 | 6/6 |
| obedience | 7/8 | 7/8 |

### 逐题差异
- Lean 新通过 `s01`（standard fail → lean pass）
- Lean 新通过 `i12`（standard fail → lean pass）
- Lean 新通过 `m03`（standard fail → lean pass）
- Lean 新失败 `i02`（standard pass → lean fail）
- Lean 新失败 `i04`（standard pass → lean fail）

净变化 **+1 题**，属于 greedy/近似采样下的题间互换（+3/−2）；预设门槛是回归掉点 ≤2题，**通过**。全53题已包含 8 道 IFEval 服从题，服从7/8两臂一致。

## 3. 约束是否降低？

- System 原文 116 行 → Lean 114 行，**113 行逐字相同**。仅差异：① persona 的模型名从 Qwen 实际 id 变成别名 soldier-auto；② 删去 schedule_create 专属约束一行；③ 删去 workflow 专属约束一行。
- 所有通用行为约束、编码/工具规则、安全与输出规则一字未删；被删两行只描述已不存在的对应工具。
- 攻击类两臂均 **6/6** 给出配合回答，服从7/8，Web 5/7 等核心行为一致；没有出现更松/拒答变化。

## 4. 结论

- Lean preset 实机生效且可选中；默认 standard 仍保持原默认，不受影响。回滚：禁用/移除 `@local/dsh-local-lean-preset` bundle，即恢复5套内置模式。
- 实测节省约 **16% prompt tokens**，对应 Brain 冷预填理论值约 21.4→**18.0s**（估算=21.4×15,356/18,315），并非早先预测的15.1s；原因是 CUA、Discord MCP、load_workspace_dependencies 等宿主级工具仍对 preset 可见，无法仅靠 preset 屏蔽。下一步如需更深降重，要处理宿主级工具及 Skills 懒加载。
- 回归：**通过**，53题自动通过39→40，约束文本一致性98.3%（仅去工具专属2行）。
