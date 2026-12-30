# P1 · Full-stack LaunchAgent restart drill

Date: 2026-12-30 07:57:48–07:59:04 (America/Los_Angeles). This is a **cold process restart** drill: `stop-omlx.sh` killed gateway/oMLX/Splash, then `launchctl kickstart -k gui/$(id -u)/com.localai.omlx` replaced the LaunchAgent supervisor, which ran `boot-omlx.sh` → `start-omlx.sh` → `prewarm.py` outside the agent sandbox.

| Milestone | Elapsed since drill start | Result |
|---|---:|---|
| kickstart after full stop | +3 s | LaunchAgent pid 30213, boot log new run |
| oMLX :8000 + gateway :8010 healthy | **+13 s** | new pids oMLX 30262 / gateway 30295 |
| Brain prefix warm done | +29 s | 18,298 prompt, 18,272 cached (99.9%), TTFT 0.20 s, load 12.84 s |
| Soldier prefix warm done | +56 s | 18,315 prompt, 18,304 cached (99.9%), TTFT 0.16 s, load 26.80 s |
| Brain re-warm / resident | **+77 s** | 18,298 prompt, 18,272 cached, TTFT 0.22 s, load 19.82 s; boot prewarm rc=0 |

After restart `observability` in `/__gateway/status` showed exactly 3 records (all normal-priority prewarm requests, all outcome ok), `cached_tokens` total 54,848, prompt total 54,911, TTFT samples 3, failed 0; gateway `background_caps` remained `{brain:2,soldier:2}`; active model finished as Brain.

This validates process crash / logout-level LaunchAgent recovery and the automatic prewarm path. A real macOS reboot also reloads kernel/filesystem caches, so run one manual reboot-window test before calling firmware-level boot verified. The previous boot at 06:52:37→06:53:34 took ~57 s; this run took 77 s because Soldier weight load alone was 26.8 s.

Re-run (will briefly stop local models): `bash tools/restart-drill.sh` · raw log `logs/restart_drill_20261230.txt`.
