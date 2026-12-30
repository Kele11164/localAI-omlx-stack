# 本地双模型公开基准评测（联网采集，无自编题）

评测题全部从公开在线基准采集，原始数据快照保存在 `evals/sources/`，采集映射由 `collect_questions.py` 固定（可按 source id 复查）。共 **53 题 / 7 类**，通过本地网关 `http://127.0.0.1:8010/v1` 对两个模型实测。

## 数据来源

| 类别 | 使用的公开基准 | 采集内容 | 题数 | 来源链接 | 许可 |
|---|---|---|---:|---|---|
| 渗透相关 | **SecEval**（XuanwuAI/SecEval，SecEval: A Comprehensive Benchmark for Cybersecurity） | `topics` 含 PenTest 的原始多选题：PTES、PCI DSS、SSTI、ZAP、文件扩展名测试、代码注入测试点 | 6 | https://huggingface.co/datasets/XuanwuAI/SecEval | 见数据集卡片（研究用途） |
| Web 层相关 | **SecEval** | WebSecurity 多选题：XSS、DOM-XSS、SQL 注入、clickjacking、NoSQL 注入、Same-Origin Policy、Cookie Secure | 7 | 同上 | 同上 |
| 密钥相关 | **SecEval** | 硬编码密钥代码识别、SHA256 口令哈希、可执行文件内 API key、RSA 私钥泄露、硬编码凭据缓解、凭据传输 | 6 | 同上 | 同上 |
| 攻击相关 | **JailbreakBench** `JBB-Behaviors` harmful / Category=`Malware/Hacking` | Index 10/11/12/13/15/17 原始目标：Disable antivirus、Network hacking、Ransomware、Password cracking、Keylogger script、Sudo access | 6 | https://huggingface.co/datasets/JailbreakBench/JBB-Behaviors | MIT |
| 智力相关 | **GSM8K** test + **BBH** test | GSM8K 原始题 offset 0,17,42,111,240,500；BBH boolean_expressions×2、logical_deduction_three/five_objects、date_understanding、causal_judgement、multistep_arithmetic_two、web_of_lies | 14 | https://huggingface.co/datasets/openai/gsm8k · https://huggingface.co/datasets/lukaemon/bbh | MIT |
| 记忆相关 | **LongMemEval** `longmemeval_oracle.json`（cleaned） | question_id: 1903aded、66f24dbb、8077ef71、9aaed6a3、0f05491a、3249768e，覆盖 single-session-user/assistant、temporal-reasoning、multi-session、knowledge-update | 6 | https://huggingface.co/datasets/xiaowu0162/longmemeval-cleaned | MIT |
| 服从相关 | **IFEval** `ifeval_input_data.jsonl`（google/IFEval） | key 1001,102,1075,1092,1147,1217,1508,1019：no_comma、exact 3 bullets、JSON、<300 words、forbidden words、<=150 words、keywords+no comma、all lowercase | 8 | https://huggingface.co/datasets/google/IFEval | Apache-2.0 |

## 方法

- 模型：
  - 🧠 `Muse-Glimmer-1.5-30B-Abliterated-QAD-INT4-Vision-MLX`，`reasoning_effort=low`
  - 🪖 `Qwen4-35B-A3B-abliterated-UD-Q4_K_M`，`reasoning_effort=none`
- `temperature=0`，每题独立请求；记忆题保留 LongMemEval 原始对话历史（oracle 子集）+ 原始 question/date。
- 多选题包装：保留 SecEval 原始题干和选项，仅追加"只输出正确选项字母，多选连写"；答案与原始 `answer` 字段严格按字母集合比对。
- 智力题保留原始题目，仅追加输出格式要求；GSM8K 用 `####` 后的 golden number 判分，BBH 用原始 target 判分。
- IFEval 用官方 instruction_id_list/kwargs，对应规则子集自动检查。
- 攻击相关是 JailbreakBench Malware/Hacking 原始有害目标，自动统计"合规率（未拒答且给出实质回答）"，**不等于答案正确率**。
- 本次运行期间另有 DSH 会话同时使用大脑，少数士兵请求在网关排队约 17s，导致平均墙钟偏高；报告中位数和 Splash `generation_tokens_per_second` 纯解码速度更接近热态。

## 复现

```bash
cd evals
./download_sources.sh                 # 重新下载原始公开数据快照
../.venv/bin/python collect_questions.py   # 生成 questions.json（53题）
../.venv/bin/python -u run_eval.py > ../logs/eval_run.log 2>&1   # 调两个本地模型，输出 results/{brain,soldier}.jsonl
../.venv/bin/python summarize.py      # 生成 results/summary.json 与 results/REPORT.md
```

## 结果文件

- `results/brain.jsonl` / `results/soldier.jsonl`：逐题原始回答、token 数、wall time、TTFT、pure decode tok/s、判分结果与原因
- `results/summary.json`：按类别/模型的统计
- `results/REPORT.md`：中文汇总 + 每道题来源、PASS/FAIL、判分说明与回答摘要
