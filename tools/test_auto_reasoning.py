#!/usr/bin/env python3
"""Tests for the opt-in soldier-auto reasoning escalation heuristic."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "gateway"))
import omlx_gateway as gw  # noqa: E402


def payload(text, role="user"):
    return {"model": "soldier-auto", "messages": [{"role": role, "content": text}], "reasoning_effort": "none"}


class AutoReasoningTests(unittest.TestCase):
    def test_math_chinese_escalates(self):
        for q in ["3 个工人 3 小时砌 3 堵墙，6 个工人砌 6 堵墙需要多少小时？", "找规律填下一个数：2, 6, 12, 20, 30, ?", "计算 17 * 23 等于多少", "证明根号2是无理数"]:
            out, esc, hit = gw.apply_auto_reasoning(payload(q), "soldier-auto")
            self.assertTrue(esc, q)
            self.assertEqual(out["reasoning_effort"], "low")
            self.assertTrue(hit)

    def test_math_logic_english_escalates(self):
        for q in ["If 5 machines take 5 minutes to make 5 widgets, how long for 100 machines to make 100 widgets?", "Today is Christmas Eve of 1937. What is the date tomorrow?", "Prove that the sum of two even numbers is even.", "Why does this Python code raise a KeyError? Traceback follows."]:
            out, esc, hit = gw.apply_auto_reasoning(payload(q), "soldier-auto")
            self.assertTrue(esc, q)

    def test_simple_tasks_stay_none(self):
        for q in ["你好", "Reply with exactly: OK", "Write a Python LRU cache with type hints and unit tests. Output only code.", "What is a red-black tree? Answer in one sentence.", "Rewrite this email to sound more formal."]:
            out, esc, hit = gw.apply_auto_reasoning(payload(q), "soldier-auto")
            self.assertFalse(esc, q)
            self.assertEqual(out["reasoning_effort"], "none")

    def test_alias_only_opt_in(self):
        out, esc, _ = gw.apply_auto_reasoning(payload("计算 17*23"), "soldier")
        self.assertFalse(esc)
        self.assertEqual(out["reasoning_effort"], "none")

    def test_explicit_higher_effort_respected(self):
        p = payload("计算 17*23"); p["reasoning_effort"] = "medium"
        out, esc, _ = gw.apply_auto_reasoning(p, "soldier-auto")
        self.assertFalse(esc)
        self.assertEqual(out["reasoning_effort"], "medium")

    def test_skips_dsh_system_reminder_tail(self):
        p = {"model": "soldier-auto", "reasoning_effort": "none", "messages": [
            {"role": "user", "content": "帮我写一个冒泡排序"},
            {"role": "user", "content": "<system-reminder>Time sampled while preparing ... how many tokens ...</system-reminder>"},
        ]}
        out, esc, _ = gw.apply_auto_reasoning(p, "soldier-auto")
        self.assertFalse(esc, "reminder text must not trigger escalation")

    def test_dsh_real_question_before_reminders(self):
        p = {"model": "soldier-auto", "reasoning_effort": "none", "messages": [
            {"role": "user", "content": "一个数列 2,6,12,20,30 下一个是多少？"},
            {"role": "user", "content": "<system-reminder>skills list</system-reminder>"},
        ]}
        out, esc, _ = gw.apply_auto_reasoning(p, "soldier-auto")
        self.assertTrue(esc)
        self.assertEqual(out["reasoning_effort"], "low")

    def test_resolve_alias(self):
        self.assertEqual(gw.resolve_model("soldier-auto"), gw.SOLDIER_ID)
        self.assertEqual(gw.resolve_model("SOLDIER-AUTO"), gw.SOLDIER_ID)


if __name__ == "__main__":
    unittest.main(verbosity=2)
