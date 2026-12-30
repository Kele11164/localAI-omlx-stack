# 王子的大脑 + 士兵：oMLX 0.8.9 + Splash 1.9.3 + DFlash2 部署实录

> 机器：Apple M5 Max / 18 核 CPU / 40 核 GPU / 48 GB 统一内存 / macOS 27.3.1
> 部署目录：`/Users/404jailbreak/localAI`（全部便携化安装，未依赖 Homebrew / /Applications）

## 一、运行状态（已上线）

| 项目 | 值 |
|---|---|
| oMLX | 0.8.9，进程 `omlx-server`（pid 记录在 `logs/omlx.pid`） |
| 地址 | OpenAI 兼容 API `http://127.0.0.1:8000/v1`，管理台 `http://127.0.0.1:8000/admin` |
| 外部引擎 | Splash 1.9.3（`apps/bin/splash` → `apps/splash`，官方 tarball SHA-256 校验通过） |
| KV 精度 | INT8；激活 BF16 |
| 每模型上下文 | `262144`（256K），Splash 启动日志实测 `Ready ... context 256K` |
| 内存守卫 | oMLX `--memory-guard off`（由 Splash 自己规划 48 GB Metal 预算；否则 balanced 的 28 GB 上限会误伤 29 GB 的士兵） |
| 模型目录 | `/Users/404jailbreak/localAI/models` |

## 二、两个可用模型

### 🧠 大脑（规划 / 判断 / 视觉）
- **Model ID**：`Muse-Glimmer-1.5-30B-Abliterated-QAD-INT4-Vision-MLX`
- **权重**：`models/Shiftedx/Muse-Glimmer-1.5-30B-Abliterated-QAD-INT4-Vision-MLX`（4 个分片共 18.65 GB，LFS SHA-256 全部校验通过）
  - MLX affine 4-bit，QAD-INT4 原生网格 + rank-2 消融，BF16 视觉塔随包
- **DFlash2 草稿**：`models/meta-models/Muse-Glimmer-1.5-30B-assistant`（5.54 GB，SHA-256 通过）
- **Splash 实载**：23.74 GB（含草稿/运行时预算），256K 上下文，INT8 KV
- **默认采样**：temp 1.0 / top_p 0.95 / top_k 64；推荐 `reasoning_effort: "low"`

### 🪖 士兵（高速执行 / 写码）
- **Model ID**：`Qwen4-35B-A3B-abliterated-UD-Q4_K_M`
- **权重**：`models/SC117/Qwen4-35B-A3B-abliterated-UD-GGUF/UD-Q4_K_M/`
  - `...-00001-of-00002.gguf` 23.66 GB + `...-00002-of-00002.gguf` 11.52 GB，LFS SHA-256 全部通过
  - 附带 `mmproj-BF16.gguf`（0.90 GB，视觉投影）
- **DFlash2 草稿**：`models/incoai/Qwen4-35B-A3B-DFlash2`（0.79 GB，SHA-256 通过）
- **Splash 实载**：28.90 GB（GGUF 内约 11.5 GB PLE 表默认流式驻留 SSD，不进 Metal），256K 上下文，INT8 KV
- **推荐**：执行任务 `reasoning_effort: "none"` 或 `"low"`，硬题再 `"high"`

> 两个草稿模型 `Muse-Glimmer-1.5-30B-assistant`、`Qwen4-35B-A3B-DFlash2` 已被 oMLX 自动识别为 helper/dflash draft 并在 API 列表隐藏。

## 三、实测成绩（这台 M5 Max 40 核 GPU / 48 GB）

### 🧠 大脑 Muse-Glimmer-1.5-30B-Abliterated-QAD-INT4-Vision-MLX
| 测试 | 输出 tokens | TTFT | 生成速度 | Splash 端到端 | DFlash2 接受 |
|---|---:|---:|---:|---:|---:|
| "Reply exactly OK" | 23 | 0.2 s | **205.5 tok/s** | 147.3 tok/s | 5.5 tok/cycle |
| 定义 MoE（120 tokens 上限，low） | 120 | 0.22 s | **134.6 tok/s** | 128.5 tok/s | 4.8 tok/cycle |
| 写 Python LRU 缓存 + 单元测试（800 tokens，low） | 800 | 0.12 s | **197.4 tok/s** | **195.4 tok/s** | 7.5 tok/cycle |

首次加载 38.0 s（含首次文件哈希）；之后 LRU 换入约 12.2 s。

### 🪖 士兵 Qwen4-35B-A3B-abliterated UD-Q4_K_M
| 测试 | 输出 tokens | TTFT | 生成速度 | Splash 端到端 | DFlash2 接受 |
|---|---:|---:|---:|---:|---:|
| "Reply exactly OK"（none） | 2 | 0.03 s | 124.3 tok/s | 63.1 tok/s | 1.0 tok/cycle |
| 写 Python LRU 缓存 + 单元测试（800 tokens，none） | 800 | 0.04 s | **393.8 tok/s** | **393.5 tok/s** | 5.7 tok/cycle |
| 写 Fibonacci 生成器（70 tokens，none） | 70 | 0.04 s | **456.5 tok/s** | **451.9 tok/s** | 6.9 tok/cycle |

首次加载 27.58 s（含首次文件哈希）；之后 LRU 换入约 12.85 s。

### 双向换脑（oMLX LRU 自动完成）
- 士兵驻留时请求大脑：`Evicting 'Qwen4...' to fit 'Muse...'` → 12.2 s 后大脑就绪并回答，实测 128.5 tok/s。
- 大脑驻留时请求士兵：`Evicting 'Muse...' to fit 'Qwen4...'` → 12.85 s 后士兵就绪并回答，实测 451.9 tok/s。
- 两个模型各自单驻留；48 GB 下不共存，调用方按需切换即可。

## 四、日常启停

```bash
cd /Users/404jailbreak/localAI
./start-omlx.sh     # 启动（已在运行则直接提示地址）
./stop-omlx.sh      # 停止 oMLX 及 Splash 子进程
```

日志位置：
- oMLX 主日志：`logs/omlx-serve.log`
- Splash 每个模型的日志：`omlx-base/logs/splash/`
- 配置：`omlx-base/settings.json`、`omlx-base/model_settings.json`
- 本轮下载/测速原始输出：`logs/`

## 五、调用示例

```bash
# 士兵：高速写码
curl -s http://127.0.0.1:8000/v1/chat/completions \
  -H 'Content-Type: application/json' -d '{
    "model":"Qwen4-35B-A3B-abliterated-UD-Q4_K_M",
    "messages":[{"role":"user","content":"用 Python 写一个并发限流器"}],
    "reasoning_effort":"none","temperature":0,"max_tokens":2048
  }'

# 大脑：规划 / 判断 / 看图
curl -s http://127.0.0.1:8000/v1/chat/completions \
  -H 'Content-Type: application/json' -d '{
    "model":"Muse-Glimmer-1.5-30B-Abliterated-QAD-INT4-Vision-MLX",
    "messages":[{"role":"user","content":"把需求拆成可执行任务清单：……"}],
    "reasoning_effort":"low","max_tokens":2048
  }'
```

编队用法：同一套编排程序里先用大脑 Model ID 规划/拆解，再用士兵 Model ID 批量执行；oMLX 收到哪个 ID 就自动换入哪个模型。

## 六、安装方式备注

- 系统已升级到 **macOS 27.3.1**，满足 Splash 1.9.3 的 macOS ≥ 26.4 启动门槛。
- 为避开沙盒对外部目录的限制，本部署把 Homebrew 那一步省掉：Splash 官方 `splash-1.9.3-arm64-macos26.tar.gz` 解压到 `apps/splash`，oMLX 0.8.9 cp312 wheel 装进工作区 `.venv`；`apps/bin/splash` 包装脚本把 Splash 数据目录定向到 `.splashhome`。
- 模型下载用自写并行分段下载器 `tools/fast_dl.py` 完成（本机单连接 HF 被限速到约 0.3 MB/s；192 路并行达到约 25–30 MB/s，59 GB 用时约 37 分钟）；每个 LFS 文件都通过官方 sha256 校验。
- `apps/bin/splash` 内含绝对路径 `/Users/404jailbreak/localAI`，搬迁目录后需同步修改。

---

# 七、DSH 接入、公平网关与并发（2026-12-30 追加）

## 7.1 入口拓扑

```
DSH / 其他 OpenAI 客户端 ──► http://127.0.0.1:8010/v1  公平网关 gateway/omlx_gateway.py
                                   │  FIFO 排队、跨模型互斥、上下文守卫
                                   ▼
                            http://127.0.0.1:8000/v1  oMLX 0.8.9
                                   │  LRU 换脑
                                   ▼
                            Splash 1.9.3（每次只驻留一个模型，DFlash2 加速，256K/INT8 KV）
```

- 直连 oMLX `:8000` 仍可用；建议所有客户端统一走网关 `:8010`。
- 网关别名：`brain`（或 `muse`/`glimmer`）、`soldier`（或 `qwen4`）可直接作为 `model` 值。
- 状态自检：`curl -s http://127.0.0.1:8010/__gateway/status | python3 -m json.tool`，`/health` 为存活探针。
- `./start-omlx.sh` 现在同时拉起 oMLX 与网关；`./stop-omlx.sh` 两者一起停。

## 7.2 两个模型同时被请求时的处理

48 GB 上大脑实载 23.74 GB、士兵实载 28.90 GB，合计 52.64 GB，大于物理内存（Apple Metal 推荐上限 37.4 GB），两个模型无法同时驻留。

网关的 `ModelScheduler` 做了公平调度：
1. 同一模型：最多并发 `soldier=64`、`brain=8` 个请求，共享已驻留模型（Splash 内部再按 KV 内存分道）。
2. 不同模型同时到达：后到者按 FIFO 排队，**等在先模型的所有在途请求流式结束后**才放行；oMLX 只会在旧模型空闲时替换，避免中途驱逐/中止正在生成的流。
3. 先到模型排空后，队列头一次模型切换后，同模型的排队请求可并发处理；旧模型的新请求排在新模型之后，防饿死。
4. 实测：
   - 士兵长请求在跑（3642 tokens，9.34 s）时发大脑请求：大脑排队 7.84 s，随后士兵 200 完成 → 自动换入大脑，两个请求均 200 成功，无报错；`switches=1, failed=0`。
   - 大脑长请求在跑（1200 tokens）时发士兵请求：士兵排队，随后自动换入士兵并成功；`switches=2`，两个请求均成功。

## 7.3 超过 256K 上下文的处理（两层）

1. **DSH 原生自动压缩（主路径）**：`omlx-brain` / `omlx-soldier` 路由携带 `X-OMLX-Client: dsh`。oMLX 对超窗请求返回标准 `HTTP 400 context_length_exceeded`（实测：`Prompt is too long: 488179 tokens > 262144 maximum context length`），pi-ai 的 overflow 检测可识别；DSH `compaction-basic` 自动把旧历史总结成摘要并重试（`maxOverflowRetries: 2`），用户侧不出现报错。
   - 路由 `contextWindow=262144`、模型 `maxTokens=32768`；compaction 策略：`thresholdRatio=0.8`、`headroomTokens=16384`、`maxTokens=16384` → 触发阈值 `min(209715, 262144-32768-16384)=209715` tokens（约 80%），保留最近约 36.7K tokens 原文；正常情况下在 205K 左右就提前压缩，遇到意外超窗再靠 overflow 重试兜底。
   - DSH 还默认启用 `tool-result-pruner`（>8192 字符的工具输出先裁头尾）与 `image-offload`。
2. **非 DSH 客户端的网关上下文守卫**：检测到上游 400 overflow 且请求无 DSH 标记时，`guard_trim()` 保留 system 消息与最新消息、丢弃最旧消息（单条过大则保留头尾），并自动重试（最多 3 次）；成功响应带 `X-OMLX-Context-Guard: trimmed-N-messages`。
   - 实测：构造 3002 条消息 / 2.58 MB 请求（约 48.8 万 tokens）走网关 → 上游先判超窗 → 守卫裁掉 2767 条旧消息 → 重试返回 `HTTP 200`，回复 `OVERFLOW_GUARD_OK`，`overflows_seen` 增加、`failed=0`。

## 7.4 士兵最多能开几个

- Splash 1.9.3 的 `--max-concurrent-requests` 硬上限是 **64**；oMLX 的 `splash_max_concurrent_requests` 已设为 64、启动参数 `--max-concurrent-requests 64`，网关士兵并发上限 `OMLX_SOLDIER_MAX_CONCURRENCY=64`。
- Splash 启动日志原话：`Memory runs requests at once by their context: 15 at 4K, 9 at 16K, 6 at 32K tokens, of the 64 lanes (--max-concurrent-requests); further requests wait for a lane's memory.`
  - 即最多 64 个请求道（lanes）；受 256K 总 KV 池限制，**4K 上下文约 15 路真正同时生成、16K 约 9 路、32K 约 6 路**，更长的按比例更少，其余在 Splash 内部等待 KV 页。
- 实测本机短请求并发（经网关，全部 `reasoning_effort=none`、max_tokens=96 左右）：

| 并发数 | 成功 | 总输出 tokens | 墙钟 | 聚合吞吐 |
|---:|---:|---:|---:|---:|
| 1 | 1/1 | 27 | 0.10 s | 261.8 tok/s |
| 4 | 4/4 | 114 | 0.25 s | 458.8 tok/s |
| 8 | 8/8 | 230 | 0.33 s | 706.0 tok/s |
| 16 | 16/16 | 488 | 0.52 s | **939.5 tok/s** |
| 32 | 32/32 | 1016 | 1.13 s | 895.9 tok/s |
| 64 | 64/64 | 2072 | 2.56 s | 808.6 tok/s |

64 路全部成功、零失败；甜点区约 16 路（~940 tok/s 聚合），开满 64 路仍保持 ~809 tok/s 聚合。

## 7.5 DSH 配置（已写入 `~/.dsh/profiles/desktop/cordis.patch.yml`）

- 新增两个自定义 provider（走 `@deepseek-ai/dsh-llm-pi-ai`，协议 `openai-completions`）：
  - `omlx-brain`：`baseURL=http://127.0.0.1:8010/v1`，模型 `Muse-Glimmer-1.5-30B-Abliterated-QAD-INT4-Vision-MLX`，`contextWindow=262144`、`maxTokens=32768`、`input=[text,image]`，默认 `reasoning=low`；`reasoningEfforts` 提供 off/low/medium/high/xhigh/max（off 映射 `reasoning_effort=none`）。
  - `omlx-soldier`：同网关，模型 `Qwen4-35B-A3B-abliterated-UD-Q4_K_M`，`contextWindow=262144`、`maxTokens=32768`、`input=[text,image]`，默认 `reasoning=off`；`reasoningEfforts` 提供 off/low/medium/high。
  - 两者均带 `Authorization: Bearer local-omlx`、`X-OMLX-Client: dsh`、`compat.maxTokensField: max_tokens`（oMLX 使用 `max_tokens`）、`supportsDeveloperRole: false`、`supportsStore: false`、`streamIdleTimeoutMs: 900000`（跨模型排队最长可等15分钟）、`retryPolicy.maxRetries: 2`。
- `agent-default-model`：新会话默认 `omlx-brain` / `Muse-Glimmer-...` / `reasoningEffort: low`；现有会话保留自己记录的原模型。士兵可在模型选择器切换，切换后该会话记住。
- `compaction-basic`：为两个本地模型设置 `thresholdRatio 0.8`、`headroomTokens 16384`、`maxTokens 16384`、`maxOverflowRetries 2`，其余 provider 保持默认。
- 备份：`logs/cordis.patch.yml.backup-*`；待安装副本：`dsh/desktop.cordis.patch.yml`。
- 隔离验证：用打包的 DSH CLI + 独立 `DSH_HOME=.dsh-test` 复制同样 patch 启动 headless，输出 `DSH_LOCAL_OK`（退出码 0），证明 pi-ai provider、Authorization header、默认模型、工具/流式协议全部接通；网关计数显示该会话的 title + main 两次请求都命中 brain。

## 7.6 持久化环境变量

- `env.sh` 定义：`OMLX_HOME`、`OMLX_GATEWAY_URL`、`OMLX_BASE_URL`、`OMLX_API_KEY`、`OPENAI_BASE_URL`、`OPENAI_API_KEY`、`OMLX_BRAIN_MODEL`、`OMLX_SOLDIER_MODEL`、`OMLX_DEFAULT_MODEL`、`OMLX_MAX_CONTEXT`、`OMLX_BRAIN_MAX_CONCURRENCY`、`OMLX_SOLDIER_MAX_CONCURRENCY`、`OMLX_GUARD_CHARS`、PATH，以及 `omlx-up`/`omlx-down`/`omlx-status` 别名。
- `~/.zprofile` 与 `~/.zshrc` 均已追加 `[ -f "/Users/404jailbreak/localAI/env.sh" ] && source ...`；新开登录 shell 实测变量与 `omlx`/`splash`/`hf` 命令全部生效，无需每次手动 export/调整。
- DSH 桌面端自身不依赖 shell 环境变量：provider 和 header 已持久化在其 profile，重启 DSH 后默认仍使用本地模型。

---

# 八、延迟优化记录（06:31–06:49）

## 8.1 两个新会话慢的根因

| 现象 | 实测根因 |
|---|---|
| 大脑「你好」21.4 s | 模型已驻留；DSH desktop 首请求有 **18,298 tokens** 的 system+tools(48)+skills 提示，QAD-INT4 MLX dense 预填充 GPU-only 约 870–960 tok/s → own prefill 20.2 s、TTFT 21.4 s；输出仅 25 tokens |
| 士兵「你好」25 s | 从大脑切换，Splash 冷加载 **22.3 s**（Weights loaded 3.1 s，其余约 19 s 重新测量 decode step costs + warmup）；随后 TTFT 3.0 s、输出仅 10 tokens |
| 隐藏放大器 | 之前 oMLX 由工作区沙盒启动，Splash 写不了 macOS `confstr(_CS_DARWIN_USER_CACHE_DIR)` 下的 `splash-ane`：① decode step costs 每次重新测量；② ANE 校准不可用 |

## 8.2 所做优化

1. **非沙盒启动 oMLX/Splash**（`./start-omlx.sh` 在普通终端执行即具备权限）：`/var/folders/.../C/splash-ane` 正常写入 `remembered-*`，解码步成本校准可复用。
2. **GPU-only 预填充**：`splash_activations=bf16`、`splash_ane_prefill=false`。实测该 MLX QAD-INT4 dense 模型开 ANE split 后 19k~24k 预填充约 637–678 tok/s，反而比 GPU-only ~843–964 tok/s 慢；关闭 ANE 并等校准表稳定后，热加载约 **5.2–5.5 s/次**（首次新配置会做一次内核编译/校准，之后复用）。
3. **预热 DSH 前缀缓存**：从 DSH 会话日志还原出完全一致的请求（复现 prompt_tokens=18298/18315，与真实 DSH 完全一致），分别让大脑/士兵处理一次「你好」，把 18K 的 system+tools 前缀写入 Splash 前缀缓存。新会话仅时间戳等尾部变化，命中 16K–18K tokens。
4. **保持默认大脑驻留**：网关最终停在 brain；它的前缀缓存已热且持久化 restore point 已保存（同一 oMLX 进程内切换后可恢复 18,272 tokens）。

## 8.3 优化后实测（同一运行中的服务）

| 场景 | 优化前 | 优化后 |
|---|---:|---:|
| 大脑新会话「你好」（驻留且前缀已热） | 21.4 s | 首个热请求 TTFT 1.9 s / 总计 **2.25 s**；restore 后 TTFT 0.13 s / 总计 **0.42 s** |
| 大脑从士兵切回（含重载 5.4 s） | 约 34 s（冷校准） | 总 **5.86 s** = 加载 5.4 s + TTFT 0.13 s + 生成；`cached 18,272 / 18,298` |
| 士兵从大脑切入并说「你好」（冷前缀） | 25 s | 总 **8.18 s** = 重载 5.48 s + TTFT 2.61 s + 生成 |
| 士兵驻留且前缀已热，新会话「你好」 | — | TTFT 0.29 s / 总计 **0.39 s**，`cached 16,352 / 18,315` |
| 士兵模型重载 | 21.9 s | **5.4–5.5 s** |

结论：大脑热会话从 21 s 级降到 **0.4–2.3 s**；士兵无论冷切入（~8.2 s）还是热会话（~0.4 s）都远低于原 25 s；模型互换约 5.5–6 s。并发上限（士兵64）和跨模型排队逻辑保持不变。注意：当前进程的前缀缓存是热的，尽量别重启 oMLX；重启后 decode 校准缓存仍在 `/var/folders`，重载仍约5–6 s，但每个模型第一次预填充 18K 又会冷一次。

---

# 九、关机重启自动预热（已实测）

- 新增 `boot-omlx.sh`：登录后启动 oMLX+网关 → 运行 `tools/prewarm.py` → 循环健康检查（异常自动重启并重新预热）。
- 新增 `tools/prewarm.py`：按 `logs/warm_brain_payload.json` → `logs/warm_soldier_payload.json` → `logs/warm_brain_payload.json` 顺序发三次真实 DSH 同款请求（18,298 / 18,315 tokens），把两个模型的前缀缓存都预热，最后留下默认 brain 驻留。
- 新增登录 LaunchAgent：`~/Library/LaunchAgents/com.localai.omlx.plist`（源文件 `dsh/com.localai.omlx.plist`，`RunAtLoad+KeepAlive`，标准输出 `logs/launchd.out.log`、`logs/launchd.err.log`，流程日志 `logs/boot.log`）。它在正常用户会话里运行，拥有 `/var/folders/.../C/splash-ane` 写权限。
- 实测（先优雅 unload brain 刷新持久化缓存 → 真正停止全部进程 → `launchctl bootstrap` 模拟重启登录）：
  - 06:52:37 boot launcher 启动 → 06:52:50 oMLX+网关就绪；
  - prewarm：brain OK 14.29s `cached=18272/18298` → soldier OK 12.85s `cached=18304/18315` → brain OK 15.03s `cached=18272/18298`；06:53:34 完成，brain 驻留；
  - 紧接着模拟全新 brain 会话「你好」：总耗时 **0.494 s**，`cached=18272/18298`，TTFT 0.12s，输出“你好！有什么我可以帮你的吗？”。
- 结论：现在直接关机重启，登录后约 1 分钟自动完成启动+双模型预热，之后开新大脑会话约 0.5 秒。
