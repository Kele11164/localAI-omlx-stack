#!/usr/bin/env python3
"""Unit tests for gateway admission priorities, background headroom and aging."""
import asyncio
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "gateway"))
import omlx_gateway as gw  # noqa: E402


class DummyRequest:
    def __init__(self, headers):
        self.headers = headers


class PrioritySchedulerTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.sched = gw.ModelScheduler()
        self.bg_cap = min(gw.CAPS[gw.SOLDIER_ID], gw.BACKGROUND_CAPS[gw.SOLDIER_ID])

    async def test_background_cap_reserves_headroom(self):
        for _ in range(self.bg_cap):
            self.assertEqual(await self.sched.acquire(gw.SOLDIER_ID, "background"), 0.0)
        self.assertEqual(self.sched.active[gw.SOLDIER_ID], self.bg_cap)
        # 33rd (or 65th) background request must wait.
        bg = asyncio.create_task(self.sched.acquire(gw.SOLDIER_ID, "background"))
        await asyncio.sleep(0.03)
        self.assertFalse(bg.done(), "background exceeded its reserved cap")
        # Foreground still gets a slot immediately in the reserved headroom.
        fg_wait = await self.sched.acquire(gw.SOLDIER_ID, "foreground")
        self.assertLess(fg_wait, 0.05)
        self.assertEqual(self.sched.active[gw.SOLDIER_ID], self.bg_cap + 1)
        # Foreground occupies one reserved slot; releasing it returns to the
        # background cap, so one more running background request must finish
        # before the queued background request may enter.
        await self.sched.release(gw.SOLDIER_ID)
        await asyncio.sleep(0.02)
        self.assertFalse(bg.done(), "background must stay within its cap")
        await self.sched.release(gw.SOLDIER_ID)
        await asyncio.wait_for(bg, 0.5)
        self.assertEqual(self.sched.active[gw.SOLDIER_ID], self.bg_cap)

    async def test_foreground_jumps_ahead_of_queued_background(self):
        # Fill the foreground capacity of the brain model.
        for _ in range(gw.CAPS[gw.BRAIN_ID]):
            await self.sched.acquire(gw.BRAIN_ID, "foreground")
        order = []
        bg = asyncio.create_task(self._waiter("background", order))
        await asyncio.sleep(0.03)
        normal = asyncio.create_task(self._waiter("normal", order))
        await asyncio.sleep(0.03)
        fg = asyncio.create_task(self._waiter("foreground", order))
        await asyncio.sleep(0.03)
        # Three waiters; free one slot -> foreground must win despite arriving last.
        await self.sched.release(gw.BRAIN_ID)
        await asyncio.wait_for(fg, 0.5)
        self.assertEqual(order, ["foreground"])
        # Free another -> normal beats background.
        await self.sched.release(gw.BRAIN_ID)
        await asyncio.wait_for(normal, 0.5)
        self.assertEqual(order, ["foreground", "normal"])
        # Background gets in once enough slots drain to its reserved cap.
        bg_cap = min(gw.CAPS[gw.BRAIN_ID], gw.BACKGROUND_CAPS[gw.BRAIN_ID])
        while self.sched.active[gw.BRAIN_ID] >= bg_cap:
            await self.sched.release(gw.BRAIN_ID)
        await asyncio.wait_for(bg, 0.5)
        self.assertEqual(order, ["foreground", "normal", "background"])

    async def _waiter(self, priority, order):
        await self.sched.acquire(gw.BRAIN_ID, priority)
        order.append(priority)

    async def test_cross_model_foreground_preferred_when_idle(self):
        # One foreground request on brain makes it resident.
        await self.sched.acquire(gw.BRAIN_ID, "foreground")
        order = []

        async def want(model, priority):
            await self.sched.acquire(model, priority)
            order.append(priority)

        bg = asyncio.create_task(want(gw.SOLDIER_ID, "background"))
        await asyncio.sleep(0.03)
        fg = asyncio.create_task(want(gw.SOLDIER_ID, "foreground"))
        await asyncio.sleep(0.03)
        # Idle brain: release -> both target soldier; foreground chosen first.
        await self.sched.release(gw.BRAIN_ID)
        await asyncio.wait_for(fg, 0.5)
        # Foreground is admitted first; the background request may then share
        # the same resident model when capacity permits.
        self.assertEqual(order[0], "foreground")
        await asyncio.wait_for(bg, 0.5)
        self.assertEqual(order, ["foreground", "background"])

    async def test_aging_lifts_long_waiting_background(self):
        import time as _time
        now = _time.monotonic()
        # Background arrived first and has aged a full level (0 -> 1.0). A fresh
        # normal request also scores 1.0; tie-break by arrival lets old background win.
        self.sched.waiters = [
            {"model": gw.BRAIN_ID, "priority": 0, "priority_name": "background", "enqueued": now - gw.PRIORITY_AGING_SECONDS * 2, "seq": 1, "token": object()},
            {"model": gw.BRAIN_ID, "priority": 1, "priority_name": "normal", "enqueued": now, "seq": 2, "token": object()},
        ]
        chosen = self.sched._choose_locked()
        self.assertEqual(chosen["priority_name"], "background")


class PriorityHeaderTests(unittest.TestCase):
    def test_resolution(self):
        self.assertEqual(gw.resolve_priority(DummyRequest({}), "dsh"), "foreground")
        self.assertEqual(gw.resolve_priority(DummyRequest({}), "eval"), "background")
        self.assertEqual(gw.resolve_priority(DummyRequest({}), "curl"), "normal")
        self.assertEqual(gw.resolve_priority(DummyRequest({"x-omlx-priority": "low"}), "dsh"), "background")
        self.assertEqual(gw.resolve_priority(DummyRequest({"x-omlx-priority": "vip"}), "eval"), "foreground")
        self.assertEqual(gw.resolve_priority(DummyRequest({"x-omlx-priority": "bogus"}), "eval"), "background")


if __name__ == "__main__":
    unittest.main(verbosity=2)
