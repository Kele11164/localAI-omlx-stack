#!/usr/bin/env python3
"""Audit the DSH desktop prompt budget without changing any production behaviour.

Reads the latest prewarm payload (whose full request token count is known from
Splash usage: 18,315 soldier / 18,298 brain) and estimates relative token shares
with tiktoken cl100k_base.  The point is to show where a future *opt-in* lean
preset could save prefill time while keeping every behavioural instruction in
the system message intact.

Outputs:
  docs/PROMPT-BUDGET.md
  docs/data/prompt_budget.json
"""
from __future__ import annotations

import json
import os
from collections import defaultdict

import tiktoken

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAYLOAD = os.path.join(ROOT, "logs", "warm_soldier_payload.json")

GROUPS = {
    "core_coding": {"label": "核心编码/检索工具", "keep": True,
                    "names": {"apply_patch", "bash", "edit", "glob", "grep", "job_kill", "job_list", "job_output", "list_mcp_resource_templates", "list_mcp_resources", "read", "read_image", "read_mcp_resource", "skill", "web_fetch", "web_search", "write"}},
    "multi_agent": {"label": "多智能体协作", "keep": True,
                    "names": {"list_agents", "list_subagent_models", "send_message", "subagent", "subagent_fork", "wait_agent"}},
    "planning_ux": {"label": "任务/计划/交互", "keep": True,
                    "names": {"ask_user_question", "create_goal", "get_goal", "present", "todo_write", "update_goal"}},
    "discord_mcp": {"label": "Discord MCP 读取器（可选插件）", "keep": False, "names": {}},
    "cua": {"label": "桌面控制 CUA（可选）", "keep": False, "names": {"cua_run_code"}},
    "workflow": {"label": "多代理工作流（可选）", "keep": False, "names": {"workflow"}},
    "scheduling": {"label": "定时任务（可选）", "keep": False, "names": set()},
    "meta_inspect": {"label": "插件/依赖自检（可选）", "keep": False, "names": {"cordis_inspect", "load_workspace_dependencies", "plugin_manager"}},
}


def group_of(name: str) -> str:
    if name.startswith("mcp__discord__"):
        return "discord_mcp"
    if name.startswith("schedule_"):
        return "scheduling"
    for key, spec in GROUPS.items():
        if name in spec["names"]:
            return key
    return "core_coding"


def main() -> None:
    enc = tiktoken.get_encoding("cl100k_base")
    payload = json.load(open(PAYLOAD, encoding="utf-8"))
    actual_prompt_tokens = 18315  # Splash reported for soldier warm payload
    system_tokens = len(enc.encode(payload["messages"][0]["content"]))
    reminder_tokens = sum(len(enc.encode(b.get("text", ""))) for m in payload["messages"][1:] for b in (m.get("content", []) if isinstance(m.get("content"), list) else []))
    raw_user_tokens = 2  # "你好"
    tools = []
    groups = defaultdict(lambda: {"tokens": 0, "tools": []})
    for t in payload["tools"]:
        f = t["function"]
        n = len(enc.encode(json.dumps(t, ensure_ascii=False)))
        g = group_of(f["name"])
        tools.append({"name": f["name"], "group": g, "tokens": n, "description_chars": len(f.get("description") or ""), "parameters_chars": len(json.dumps(f.get("parameters"), ensure_ascii=False))})
        groups[g]["tokens"] += n
        groups[g]["tools"].append(f["name"])
    tools_tokens = sum(t["tokens"] for t in tools)
    total_est = system_tokens + reminder_tokens + raw_user_tokens + tools_tokens
    optional = [g for g, spec in GROUPS.items() if not spec["keep"]]
    optional_tokens = sum(groups[g]["tokens"] for g in optional)
    core_tokens = sum(groups[g]["tokens"] for g, spec in GROUPS.items() if spec["keep"])
    lean_tools_est = total_est - optional_tokens
    lean_lazy_skills_est = lean_tools_est - reminder_tokens
    data = {
        "source_payload": "logs/warm_soldier_payload.json",
        "actual_prompt_tokens_splash": actual_prompt_tokens,
        "tokenizer_for_relative_budget": "tiktoken cl100k_base (approximate)",
        "estimated_total": total_est,
        "system_instruction_tokens": system_tokens,
        "skill_and_reminder_tokens": reminder_tokens,
        "user_greeting_tokens": raw_user_tokens,
        "tools_tokens": tools_tokens,
        "tools_count": len(tools),
        "core_tools_tokens": core_tokens,
        "optional_tools_tokens": optional_tokens,
        "groups": {g: {"label": GROUPS[g]["label"], "keep": GROUPS[g]["keep"], "tokens": groups[g]["tokens"], "tools": groups[g]["tools"]} for g in GROUPS},
        "projected": {
            "lean_tools_total_est": lean_tools_est,
            "lean_tools_reduction_pct": round(100 * optional_tokens / total_est, 1),
            "lean_tools_plus_lazy_skills_est": lean_lazy_skills_est,
            "max_reduction_pct": round(100 * (optional_tokens + reminder_tokens) / total_est, 1),
            "cold_brain_prefill_s_measured": 21.4,
            "cold_brain_prefill_after_lean_est_s": round(21.4 * lean_tools_est / total_est, 1),
            "cold_brain_prefill_after_max_est_s": round(21.4 * lean_lazy_skills_est / total_est, 1),
        },
        "tools": sorted(tools, key=lambda x: -x["tokens"]),
    }
    os.makedirs(os.path.join(ROOT, "docs", "data"), exist_ok=True)
    with open(os.path.join(ROOT, "docs", "data", "prompt_budget.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    L = []
    L.append("# DSH Prompt 预算审计 · 为什么“减肥”必须只减可选能力、保持行为约束不动\n")
    L.append(f"> 数据源：最新真实 DSH Soldier 首轮请求 `logs/warm_soldier_payload.json`，Splash 精确计数 **{actual_prompt_tokens:,} tokens**。以下相对占比用 `tiktoken cl100k_base` 近似（估计合计 {total_est:,}，与精确值偏差 {100*(total_est-actual_prompt_tokens)/actual_prompt_tokens:.1f}%），用于找大头，不用于计费。\n")
    L.append("## 总预算拆分\n")
    L.append("| 组成 | 估计 tokens | 占比 | 是否行为约束 |")
    L.append("|---|---:|---:|---|")
    L.append(f"| System 系统指令（23 段：身份、安全/风格、工具规则等） | {system_tokens:,} | {100*system_tokens/total_est:.1f}% | **核心约束，保持完整** |")
    L.append(f"| Skills 目录 + workspace/time reminders（4 条 user 注入） | {reminder_tokens:,} | {100*reminder_tokens/total_est:.1f}% | 能力索引，可考虑按需加载 |")
    L.append(f"| 用户原文「你好」 | {raw_user_tokens} | {100*raw_user_tokens/total_est:.1f}% | 用户输入 |")
    L.append(f"| 48 个工具 schema | {tools_tokens:,} | {100*tools_tokens/total_est:.1f}% | 工具能力清单；其中 {optional_tokens:,} ({100*optional_tokens/tools_tokens:.1f}%) 属于可选插件 |")
    L.append("")
    L.append("## 工具预算按组\n")
    L.append("| 组 | 工具数 | 估计 tokens | 占工具比例 | 建议 |")
    L.append("|---|---:|---:|---:|---|")
    for g, spec in sorted(GROUPS.items(), key=lambda kv: -groups[kv[0]]["tokens"]):
        v = groups[g]
        L.append(f"| {spec['label']} | {len(v['tools'])} | {v['tokens']:,} | {100*v['tokens']/tools_tokens:.1f}% | {'保留' if spec['keep'] else '**可选 · 延迟加载候选**'} |")
    L.append("")
    L.append("## 最贵的 15 个工具\n")
    L.append("| # | 工具 | 组 | 估计 tokens | description 字符 | parameters 字符 |")
    L.append("|---:|---|---|---:|---:|---:|")
    for i, t in enumerate(data["tools"][:15], 1):
        L.append(f"| {i} | `{t['name']}` | {GROUPS[t['group']]['label']} | {t['tokens']:,} | {t['description_chars']} | {t['parameters_chars']} |")
    L.append("")
    pr = data["projected"]
    L.append("## 结论：会不会降低约束？\n")
    L.append("- **会，如果乱砍 System 指令或工具规则。因此本方案不修改默认标准 profile，不动 System 的 5,305 tokens 行为约束。**")
    L.append(f"- **只延迟加载可选插件工具**（Discord MCP、CUA、workflow、schedule、plugin/meta 自检）：工具预算 {tools_tokens:,} → {core_tokens:,} tokens，整包估计 {total_est:,} → {pr['lean_tools_total_est']:,}（**-{pr['lean_tools_reduction_pct']}%**），大脑冷预填充 21.4 s → 约 **{pr['cold_brain_prefill_after_lean_est_s']} s**，核心编码/多代理/计划/交互工具全保留。")
    L.append(f"- 若再让 Skills 目录按需加载：估计再省 {reminder_tokens:,} tokens，整包约 {pr['lean_tools_plus_lazy_skills_est']:,}（**-{pr['max_reduction_pct']}%**），冷预填充约 **{pr['cold_brain_prefill_after_max_est_s']} s**；但技能发现/工具路由能力可能受影响，必须先做回归评测再启用。")
    L.append("- **落地原则**：Lean 作为独立 opt-in DSH preset（`local-lean`）与标准 preset 并存；核心 System Prompt、安全/风格/任务约束、输出格式约束一行不删；上线前跑同一套 53 题 + IFEval 服从专项，准确率下降 >2 题就回滚。")
    L.append("- 运行 `tools/prompt_budget.py` 可随时重算（DSH 升级后工具清单变化会自动反映）。")
    with open(os.path.join(ROOT, "docs", "PROMPT-BUDGET.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print(f"wrote docs/PROMPT-BUDGET.md and docs/data/prompt_budget.json")
    print(f"estimated total={total_est} system={system_tokens} reminders={reminder_tokens} tools={tools_tokens} optional={optional_tokens} core={core_tokens}")
    print(f"projected lean tools total={pr['lean_tools_total_est']} (-{pr['lean_tools_reduction_pct']}%) cold brain {pr['cold_brain_prefill_after_lean_est_s']}s; max lean={pr['lean_tools_plus_lazy_skills_est']} (-{pr['max_reduction_pct']}%) {pr['cold_brain_prefill_after_max_est_s']}s")


if __name__ == "__main__":
    main()
