#!/bin/bash
# Stop the workspace-contained oMLX server and any Splash children it started.
ROOT="$(cd "$(dirname "$0")" && pwd)"
if [ -f "$ROOT/logs/omlx.pid" ]; then
  pid="$(cat "$ROOT/logs/omlx.pid")"
  kill "$pid" 2>/dev/null || true
  for i in 1 2 3 4 5; do kill -0 "$pid" 2>/dev/null || break; sleep 1; done
  kill -9 "$pid" 2>/dev/null || true
fi
if [ -f "$ROOT/logs/gateway.pid" ]; then
  gpid="$(cat "$ROOT/logs/gateway.pid")"
  kill "$gpid" 2>/dev/null || true
  for i in 1 2 3 4 5; do kill -0 "$gpid" 2>/dev/null || break; sleep 1; done
  kill -9 "$gpid" 2>/dev/null || true
  rm -f "$ROOT/logs/gateway.pid"
fi
pkill -f "gateway/omlx_gateway.py" 2>/dev/null || true
# Splash children run from the workspace Splash runtime; stop any stragglers.
pkill -f "$ROOT/apps/splash/engine/splash" 2>/dev/null || true
echo "oMLX + gateway stopped"
