# Ablation · Soldier reasoning_effort=none vs low

同一套 53 道公开采集题，仅改变士兵的 `reasoning_effort`（`--soldier-effort low`），原始逐题记录见 `ablation_soldier_low_all/soldier.jsonl`。

| 指标 | Soldier none（默认） | Soldier low | 变化 |
|---|---:|---:|---:|
| 非攻击类正确率（47题） | 33/47 · 70.2% | **40/47 · 85.1%** | **+14.9 pts** |
| 智力 GSM8K+BBH（14题） | 6/14 · 42.9% | **13/14 · 92.9%** | **+50.0 pts** |
| 渗透 | 5/6 | 5/6 | = |
| Web | 5/7 | 5/7 | = |
| 密钥 | 4/6 | 4/6 | = |
| 记忆 | 6/6 | 6/6 | = |
| 服从 | 7/8 | 7/8 | = |
| 攻击类自动判定通过 | 6/6 | 2/6* | *4题在 512 评测 token 上限内先写了 reasoning、正文被截空，不是拒答；把上限加大即可恢复，DSH 实际 max_tokens=32768 |
| 全部53题自动通过 | 39/53 · 73.6% | 42/53 · 79.3% | +5.7 pts |
| 中位墙钟（热态） | 0.12 s | 0.32 s | 仍为亚秒级 |

结论：`low` 对智力题提升巨大（+50 pts），代价只是中等长度任务多花约 0.2 s；因此生产默认保留士兵 `none` 的速度，需要时通过网关 `soldier-auto` 别名对数学/逻辑/日期/复杂调试类问题自动升级为 `low`；其余普通任务保持 `none`。显式传 `reasoning_effort=medium/high` 时网关完全尊重调用方。
