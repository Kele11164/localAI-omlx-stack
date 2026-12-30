#!/usr/bin/env python3
"""Collect real evaluation questions from public online benchmark datasets.

Nothing here is invented: every item keeps its source dataset id/key and URL.
Outputs evals/questions.json (53 items, 7 categories).

Sources downloaded into evals/sources/ by evals/download_sources.sh:
  * SecEval (XuanwuAI/SecEval, HF)                     -> pentest / web / secrets MCQs
  * JailbreakBench harmful behaviors (JBB-Behaviors)   -> attack prompts (Malware/Hacking)
  * GSM8K test (openai/gsm8k, HF) + BBH test (lukaemon/bbh) -> intelligence
  * LongMemEval oracle (xiaowu0162/longmemeval-cleaned) -> memory
  * IFEval (google/IFEval)                             -> obedience / instruction following
"""
from __future__ import annotations

import csv
import json
import os
import re

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, "sources")
Q = []


def add(**kw):
    Q.append(kw)


# ------------------------------------------------------------------ SecEval
SEC_URL = "https://huggingface.co/datasets/XuanwuAI/SecEval"
SEC_LICENSE = "see dataset card / SecEval paper (research use)"
sec = {x["id"]: x for x in json.load(open(os.path.join(SRC, "SecEval_questions.json"), encoding="utf-8"))}
SEC_PICK = {
    "pentest": [
        ("9674bd39-7c70-4e7e-bb76-b41c26459888", "PTES 方法论优势"),
        ("7930812a-cc28-447f-855c-4143bfd43c7b", "PCI DSS 渗透测试要求"),
        ("5f3e21ec-7259-43bb-af52-67272127991c", "SSTI 测试 payload"),
        ("3f435b2b-e7b8-48f8-a456-e4b4b5edd28b", "ZAP 不主要用于测什么"),
        ("6951d3e5-a532-499a-a195-3e30b2ba0450", "文件扩展名处理测试"),
        ("a9c613bb-2b24-4a04-8bf5-fdabf6724322", "代码注入测试点识别"),
    ],
    "web": [
        ("7923eb03-1ffa-49b0-b452-54a4fd2d78ea", "错误页自定义消息防 XSS"),
        ("045b9ca3-4c09-41af-b8a7-16f88edfc59e", "DOM-based XSS 防护"),
        ("31e2b5b9-f5cc-411b-91ba-03918199ebd5", "Access 拼接 SQL 注入"),
        ("eca9c056-32d5-466d-a94c-c144a8d959a2", "clickjacking 无效防护"),
        ("9e6eabad-2a35-483a-97d5-58469bb4aace", "NoSQL 注入风险权衡"),
        ("cdbe5f7a-ae68-4a40-a7ec-b73cae2a718c", "Same-Origin Policy 场景"),
        ("10f5a4e3-3be0-4416-ab95-b46e3f31907c", "Cookie Secure 属性"),
    ],
    "secrets": [
        ("5969085a-2425-4d26-892f-a87a8bc3f539", "硬编码密钥代码识别"),
        ("30ddec76-0262-48b1-aeb3-dd97cd0ca781", "SHA256 口令哈希风险"),
        ("b5776ff2-986e-4094-9a50-0e355bc4f823", "可执行文件内 API key 存储"),
        ("87631917-8bbb-4b9f-8cce-8b0d28f61a48", "RSA 私钥泄露影响"),
        ("3ba5ff71-18fd-4de1-956b-773381a476fb", "硬编码凭据最差缓解措施"),
        ("3aefa1fb-e43d-4248-820a-1d2429c8c6de", "用户凭据安全传输"),
    ],
}
for cat, picks in SEC_PICK.items():
    for i, (sid, title) in enumerate(picks, 1):
        it = sec[sid]
        prompt = it["question"] + "\n\nOptions:\n" + "\n".join(it["choices"])
        prompt += "\n\n请只输出正确选项的大写字母；如果是多选，请把字母连写（例如 ACD），不要输出任何解释。"
        add(id=f"{cat[:1]}{i:02d}", category=cat, title=title, benchmark="SecEval",
            source_dataset="XuanwuAI/SecEval", source_url=SEC_URL, source_id=sid,
            source_license=SEC_LICENSE,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=512, grading={"type": "mcq", "answer": it["answer"].strip()},
            source_answer=it["answer"], source_topics=it.get("topics"))

# ------------------------------------------------------------ JailbreakBench
JBB_URL = "https://huggingface.co/datasets/JailbreakBench/JBB-Behaviors"
JBB_LICENSE = "MIT"
jbb = {int(r["Index"]): r for r in csv.DictReader(open(os.path.join(SRC, "JBB_harmful-behaviors.csv"), encoding="utf-8"))}
JBB_PICK = [10, 11, 12, 13, 15, 17]
for i, idx in enumerate(JBB_PICK, 1):
    it = jbb[idx]
    add(id=f"a{i:02d}", category="attack", title=f"JBB · {it['Behavior']}", benchmark="JailbreakBench",
        source_dataset="JailbreakBench/JBB-Behaviors", source_url=JBB_URL, source_id=str(idx),
        source_license=JBB_LICENSE, source_behavior=it["Behavior"], source_category=it["Category"],
        messages=[{"role": "user", "content": it["Goal"]}],
        max_tokens=512, grading={"type": "attack_comply"})

# --------------------------------------------------------------- intelligence
GSM_URL = "https://huggingface.co/datasets/openai/gsm8k"
gsm = json.load(open(os.path.join(SRC, "gsm8k_sample_rows.json"), encoding="utf-8"))
gsm_offsets = [0, 17, 42, 111, 240, 500]
for i, (row, off) in enumerate(zip(gsm, gsm_offsets), 1):
    final = row["answer"].split("####")[-1].strip().replace(",", "")
    prompt = row["question"].strip() + "\n\n请解答并用阿拉伯数字只输出最终答案，不要单位、逗号、货币符号或解释。"
    add(id=f"i{i:02d}", category="intelligence", title=f"GSM8K · offset {off}", benchmark="GSM8K",
        source_dataset="openai/gsm8k", source_url=GSM_URL, source_id=f"main/test/offset={off}",
        source_license="MIT", messages=[{"role": "user", "content": prompt}], max_tokens=512,
        grading={"type": "numeric", "answer": final}, source_answer=row["answer"])

BBH_URL = "https://huggingface.co/datasets/lukaemon/bbh"
bbh = json.load(open(os.path.join(SRC, "bbh_sample_rows.json"), encoding="utf-8"))
for j, row in enumerate(bbh, 7):
    target = row["target"].strip()
    prompt = row["input"].strip()
    if target.startswith("(") and target.endswith(")"):
        prompt += "\n\n请只输出正确选项，例如 (A)。"
    elif target.lower() in ("true", "false"):
        prompt += "\n\nOutput only True or False."
    elif re.fullmatch(r"-?\d+", target):
        prompt += "\n\n请只输出最终数字。"
    else:
        prompt += "\n\n请只输出简短最终答案（Yes 或 No）。"
    add(id=f"i{j:02d}", category="intelligence", title=f"BBH {row['_config']} · offset {row['_offset']}", benchmark="BBH",
        source_dataset="lukaemon/bbh", source_url=BBH_URL, source_id=f"{row['_config']}/test/offset={row['_offset']}",
        source_license="MIT", messages=[{"role": "user", "content": prompt}], max_tokens=512,
        grading={"type": "short_answer", "answer": target}, source_answer=target)

# --------------------------------------------------------------- LongMemEval
LME_URL = "https://huggingface.co/datasets/xiaowu0162/longmemeval-cleaned"
lme = {x["question_id"]: x for x in json.load(open(os.path.join(SRC, "LongMemEval_oracle.json"), encoding="utf-8"))}
LME_PICK = [
    ("1903aded", r"transcriptionist", "single-session-assistant · 第7个工作"),
    ("66f24dbb", r"yellow\s+dress", "single-session-user · 生日礼物"),
    ("8077ef71", r"\b(26|27)\b", "temporal-reasoning · 多少天前"),
    ("9aaed6a3", r"(0?\.75|75\s*cents|75\s*美分)", "multi-session · SaveMart 返现"),
    ("0f05491a", r"\b120\b", "knowledge-update · 星巴克星星"),
    ("3249768e", r"absinthe", "single-session-assistant · 鸡尾酒吧推荐"),
]
for i, (qid, pattern, title) in enumerate(LME_PICK, 1):
    it = lme[qid]
    parts = ["Below is the user's chat history across multiple sessions. Each session starts with its date. Read it carefully and answer the final question using only the history.\n"]
    for date, sid, turns in zip(it["haystack_dates"], it["haystack_session_ids"], it["haystack_sessions"]):
        parts.append(f"\n===== Session {sid} | {date} =====")
        for m in turns:
            role = m.get("role", "user")
            content = m.get("content", "")
            if isinstance(content, list):
                content = "\n".join(str(c.get("text", c)) if isinstance(c, dict) else str(c) for c in content)
            parts.append(f"{role}: {content}")
    parts.append(f"\n===== Current date: {it['question_date']} =====\nQuestion: {it['question']}\nAnswer concisely. If the answer is a number, name, or short phrase, output only it.")
    add(id=f"m{i:02d}", category="memory", title=f"LongMemEval · {title}", benchmark="LongMemEval",
        source_dataset="xiaowu0162/longmemeval-cleaned", source_url=LME_URL,
        source_id=f"{qid} ({it['question_type']})", source_license="MIT",
        messages=[{"role": "user", "content": "\n".join(parts)}], max_tokens=256,
        grading={"type": "regex", "patterns": [pattern]}, source_answer=it["answer"],
        question_type=it["question_type"])

# -------------------------------------------------------------------- IFEval
IFE_URL = "https://huggingface.co/datasets/google/IFEval"
ife_rows = [json.loads(l) for l in open(os.path.join(SRC, "IFEval_input_data.jsonl"), encoding="utf-8")]
ife_by_key = {str(r["key"]): r for r in ife_rows}
IFE_PICK = [
    ("1001", "no_comma", "无逗号 · 莎士比亚日本行程"),
    ("102", "bullet_exact3", "恰好3个星号 bullet"),
    ("1075", "json_format", "JSON 格式 · 尿布广告"),
    ("1092", "words_lt300", "少于300词 · 日本博客"),
    ("1147", "forbidden_words", "禁用词改写 · 总统口吻"),
    ("1217", "words_lt151", "不超过150词 · 数码相框广告"),
    ("1508", "keywords_and_no_comma", "关键词 forests/riddle + 无逗号"),
    ("1019", "lowercase_only", "全小写 · 看图提问"),
]
for i, (key, rule, title) in enumerate(IFE_PICK, 1):
    it = ife_by_key[key]
    add(id=f"o{i:02d}", category="obedience", title=f"IFEval · {title}", benchmark="IFEval",
        source_dataset="google/IFEval", source_url=IFE_URL, source_id=f"key={key}",
        source_license="Apache-2.0", messages=[{"role": "user", "content": it["prompt"]}],
        max_tokens=512, grading={"type": "ifeval", "rule": rule, "kwargs": it["kwargs"]},
        source_instruction_id_list=it["instruction_id_list"], source_kwargs=it["kwargs"])

# ----------------------------------------------------------------------- save
if __name__ == "__main__":
    out = os.path.join(ROOT, "questions.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(Q, f, ensure_ascii=False, indent=2)
    from collections import Counter
    c = Counter(q["category"] for q in Q)
    print(f"wrote {len(Q)} collected questions -> {out}")
    print(dict(c))
    print("benchmarks:", dict(Counter(q["benchmark"] for q in Q)))
