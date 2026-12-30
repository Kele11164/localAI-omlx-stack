#!/bin/bash
# Start oMLX 0.8.9 + Splash 1.9.3 + fair gateway (workspace-contained install).
#   Brain   : Muse-Glimmer-1.5-30B-Abliterated-QAD-INT4-Vision-MLX + assistant DFlash2 draft
#   Soldier : Qwen4-35B-A3B-abliterated UD-Q4_K_M + incoai Qwen4 DFlash2 draft
#   Gateway : http://127.0.0.1:8010/v1  (queues cross-model calls, caps soldier at 64)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
export PATH="$ROOT/apps/bin:$PATH"
export OMLX_BASE_PATH="$ROOT/omlx-base"
export HF_HOME="$ROOT/.hfhome"
export HF_HUB_DISABLE_TELEMETRY=1
mkdir -p "$ROOT/omlx-base" "$ROOT/logs"
cd "$ROOT"

# ---- oMLX ---------------------------------------------------------------
if [ -f "$ROOT/logs/omlx.pid" ] && kill -0 "$(cat "$ROOT/logs/omlx.pid")" 2>/dev/null; then
  echo "oMLX already running (pid $(cat "$ROOT/logs/omlx.pid"))"
else
  nohup "$ROOT/.venv/bin/omlx" serve \
    --model-dir "$ROOT/models" \
    --no-hf-cache \
    --host 127.0.0.1 --port 8000 \
    --memory-guard off \
    --max-concurrent-requests 64 \
    >> "$ROOT/logs/omlx-serve.log" 2>&1 &
  echo $! > "$ROOT/logs/omlx.pid"
  echo "oMLX starting (pid $(cat "$ROOT/logs/omlx.pid"))"
  ready=0
  for i in $(seq 1 40); do
    if curl -s --max-time 2 http://127.0.0.1:8000/v1/models >/dev/null 2>&1; then ready=1; break; fi
    sleep 1
  done
  if [ "$ready" != 1 ]; then
    echo "oMLX did not answer within 40s; see $ROOT/logs/omlx-serve.log"
    exit 1
  fi
fi
echo "oMLX ready: http://127.0.0.1:8000  (admin: http://127.0.0.1:8000/admin)"

# ---- Fair gateway -------------------------------------------------------
export OMLX_UPSTREAM="${OMLX_UPSTREAM:-http://127.0.0.1:8000}"
export OMLX_GATEWAY_HOST="${OMLX_GATEWAY_HOST:-127.0.0.1}"
export OMLX_GATEWAY_PORT="${OMLX_GATEWAY_PORT:-8010}"
export OMLX_BRAIN_MAX_CONCURRENCY="${OMLX_BRAIN_MAX_CONCURRENCY:-8}"
export OMLX_SOLDIER_MAX_CONCURRENCY="${OMLX_SOLDIER_MAX_CONCURRENCY:-64}"
export OMLX_MAX_CONTEXT="${OMLX_MAX_CONTEXT:-262144}"
export OMLX_PRIORITY_AGING_SECONDS="${OMLX_PRIORITY_AGING_SECONDS:-60}"
export OMLX_PRIORITY_AGING_MAX="${OMLX_PRIORITY_AGING_MAX:-2.5}"
export OMLX_AUTO_REASON_EFFORT="${OMLX_AUTO_REASON_EFFORT:-low}"
export PREWARM_MIN_CACHE_RATIO="${PREWARM_MIN_CACHE_RATIO:-0.75}"
# Background/eval traffic keeps only two slots; stress showed 32/8 background slots hurt interactive latency.
export OMLX_BRAIN_BACKGROUND_CAP="${OMLX_BRAIN_BACKGROUND_CAP:-2}"
export OMLX_SOLDIER_BACKGROUND_CAP="${OMLX_SOLDIER_BACKGROUND_CAP:-2}"
if [ -f "$ROOT/logs/gateway.pid" ] && kill -0 "$(cat "$ROOT/logs/gateway.pid")" 2>/dev/null; then
  echo "Gateway already running (pid $(cat "$ROOT/logs/gateway.pid")) at http://$OMLX_GATEWAY_HOST:$OMLX_GATEWAY_PORT"
else
  nohup env PYTHONUNBUFFERED=1 "$ROOT/.venv/bin/python" "$ROOT/gateway/omlx_gateway.py" >> "$ROOT/logs/gateway.log" 2>&1 &
  echo $! > "$ROOT/logs/gateway.pid"
  gw=0
  for i in $(seq 1 20); do
    if ! kill -0 "$(cat "$ROOT/logs/gateway.pid")" 2>/dev/null; then break; fi
    if curl -s --max-time 2 "http://$OMLX_GATEWAY_HOST:$OMLX_GATEWAY_PORT/health" >/dev/null 2>&1; then gw=1; break; fi
    sleep 1
  done
  if [ "$gw" != 1 ]; then
    echo "Gateway did not answer within 20s; see $ROOT/logs/gateway.log"
    exit 1
  fi
fi
echo "Gateway ready (pid $(cat "$ROOT/logs/gateway.pid")): http://$OMLX_GATEWAY_HOST:$OMLX_GATEWAY_PORT/v1"
echo "  model aliases: brain -> Muse-Glimmer..., soldier -> Qwen4-35B-A3B-abliterated-UD-Q4_K_M"
echo "  concurrency  : brain up to $OMLX_BRAIN_MAX_CONCURRENCY, soldier up to $OMLX_SOLDIER_MAX_CONCURRENCY (one model resident, FIFO swap)"
