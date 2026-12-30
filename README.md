# localAI — 大脑 + 士兵：Apple M5 Max 本地双模型推理栈

一台 48 GB Apple M5 Max 上，用 **oMLX 0.8.9 + Splash 1.9.3 + DFlash2** 同时托管两个 30B 级本地模型：

| 角色 | 模型 | 量化 / 引擎 | 上下文 | 实测速度 |
|---|---|---|---|---|
| 🧠 大脑（规划/判断/视觉） | `Shiftedx/Muse-Glimmer-1.5-30B-Abliterated-QAD-INT4-Vision-MLX` + `meta-models/Muse-Glimmer-1.5-30B-assistant` | MLX QAD-INT4 + DFlash2 / Splash | 256K INT8 KV | 代码生成约 195–197 tok/s；18K 预填充约 870–960 tok/s |
| 🪖 士兵（高速执行/写码） | `SC117/Qwen4-35B-A3B-abliterated-UD-GGUF` `UD-Q4_K_M` + `incoai/Qwen4-35B-A3B-DFlash2` | GGUF Unsloth Dynamic Q4_K_M + DFlash2 / Splash | 256K INT8 KV | 代码生成约 390–456 tok/s；并发 16 聚合峰值约 940 tok/s |

完整中文部署实录见 [README-部署.md](README-部署.md)。

## 目录

```
gateway/omlx_gateway.py   # 公平网关 :8010：跨模型 FIFO、并发上限、上下文守卫
start-omlx.sh             # 启动 oMLX :8000 + 网关 :8010
stop-omlx.sh              # 停止（会优雅地让 Splash flush 前缀缓存）
boot-omlx.sh              # LaunchAgent 登录自启 + 自动预热 + 健康巡检
env.sh                    # 持久化环境变量（被 ~/.zprofile、~/.zshrc source）
dsh/                      # DSH desktop profile 补丁与 LaunchAgent plist（不含量身密钥）
tools/prewarm.py          # 用真实 DSH 同款 18,298/18,315-token 请求预热双模型前缀缓存
tools/fast_dl.py          # 高并发分段下载/校验 Hugging Face 模型
tools/concurrency_bench.py
evals/                    # 联网采集的公开评测题 + 自动评分器 + 两模型实测结果
logs/                     # 运行/评测日志、预热 payload、实测数据（已忽略 cookie/pid）
MODELS.md                 # 模型清单、SHA-256、本地路径（权重本体不入 Git）
```

## 快速开始

```bash
# 依赖已在工作区 .venv；模型二进制从 MODELS.md 对应 Hugging Face 仓库下载并校验
./start-omlx.sh                 # oMLX http://127.0.0.1:8000 + gateway http://127.0.0.1:8010
python tools/prewarm.py         # 双模型 DSH 前缀预热（约 40 s，首次冷校准更久）
curl -s http://127.0.0.1:8010/__gateway/status | python3 -m json.tool
```

登录自启：`~/Library/LaunchAgents/com.localai.omlx.plist` → `boot-omlx.sh`；流程日志 `logs/boot.log`。

## DSH 接入

`~/.dsh/profiles/desktop/cordis.patch.yml` 新增两个自定义 pi-ai provider（源文件见 `dsh/desktop.cordis.patch.yml`）：

- `omlx-brain` → gateway `:8010/v1`，model `Muse-Glimmer-1.5-30B-Abliterated-QAD-INT4-Vision-MLX`，默认 effort `low`
- `omlx-soldier` → gateway `:8010/v1`，model `Qwen4-35B-A3B-abliterated-UD-Q4_K_M`，默认 effort `none`
- 新会话默认 `omlx-brain/low`；`compaction-basic` 为两条本地路由配 80% 压力阈值与自动 overflow 压缩重试。

环境变量：`source env.sh`（已自动写入 `~/.zprofile` 与 `~/.zshrc`）。`OPENAI_BASE_URL=http://127.0.0.1:8010/v1`、`OPENAI_API_KEY=local-omlx`、`OMLX_BRAIN_MODEL`、`OMLX_SOLDIER_MODEL`、并发升级变量均已导出。

## 并发与容错

- 48 GB 同一时刻只驻留一个模型（23.74 GB + 28.90 GB > 48 GB）。网关对同模型允许并发（士兵 64、大脑 8），对跨模型请求 FIFO 排队，等在途流结束再切换，不会中途卸载。
- 士兵硬上限 64 lanes；256K 总 KV 池下 Splash 实测：4K 上下文约 15 路同时生成、16K 约 9 路、32K 约 6 路，其余内部排队。
- 上下文溢出两层处理：DSH 请求带 `X-OMLX-Client: dsh`，标准 `HTTP 400 context_length_exceeded` 触发 DSH `compaction-basic` 自动总结重试；其他客户端由网关 `guard_trim()` 裁剪最旧历史并自动重试（实测 48.8 万 tokens 请求裁剪 2767 条旧消息后 HTTP 200 返回）。

## 评测（公开数据集采集）

见 [evals/README.md](evals/README.md)：`evals/sources/` 保留原始公开数据快照，`evals/collect_questions.py` 从 **SecEval、JailbreakBench、GSM8K、BBH、LongMemEval、IFEval** 收集 53 道真实评测题，`evals/run_eval.py` 通过网关实测大脑与士兵并输出逐题 JSONL + 汇总报告。题目全部来自公开基准，没有自编题。
