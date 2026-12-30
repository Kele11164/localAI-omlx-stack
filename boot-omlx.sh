#!/bin/bash
# Login-time launcher for the local oMLX brain+soldier stack (macOS LaunchAgent).
# Runs outside the agent sandbox as the logged-in user, so Splash can use
# /var/folders/.../C/splash-ane for its decode-step calibration cache.
ROOT="/Users/404jailbreak/localAI"
cd "$ROOT" || exit 1
mkdir -p "$ROOT/logs"
log() { printf '[%s] [boot] %s\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$*" >> "$ROOT/logs/boot.log"; }

log "boot launcher starting (uid=$(id -u), home=$HOME)"
# Wait for the user session filesystem/network stack to settle after login.
sleep 3

# Remove PID files only when their process is gone (stale across a reboot).
for name in omlx gateway; do
  f="$ROOT/logs/$name.pid"
  if [ -f "$f" ]; then
    p="$(cat "$f" 2>/dev/null || true)"
    if [ -z "$p" ] || ! kill -0 "$p" 2>/dev/null; then rm -f "$f"; fi
  fi
done

"$ROOT/start-omlx.sh" >> "$ROOT/logs/boot.log" 2>&1
log "start-omlx rc=$?"

# Warm the DSH desktop prompt prefixes: brain (cold prefill) -> soldier -> brain.
"$ROOT/.venv/bin/python" "$ROOT/tools/prewarm.py" >> "$ROOT/logs/boot.log" 2>&1
log "prewarm rc=$?"

# Stay alive as a lightweight supervisor: restart the stack if it ever dies.
while true; do
  sleep 30
  if ! curl -sf --max-time 4 http://127.0.0.1:8010/health >/dev/null 2>&1; then
    log "health check failed; restarting stack"
    "$ROOT/start-omlx.sh" >> "$ROOT/logs/boot.log" 2>&1
    log "restart rc=$?"
    "$ROOT/.venv/bin/python" "$ROOT/tools/prewarm.py" >> "$ROOT/logs/boot.log" 2>&1
    log "re-prewarm rc=$?"
  fi
done
