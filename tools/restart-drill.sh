#!/bin/bash
# P1 restart drill: stop whole stack, replace LaunchAgent, poll health + prewarm completion.
set -uo pipefail
cd "$(dirname "$0")/.."
T0=$(date +%s)
LOG="logs/restart_drill_$(date +%Y%m%d_%H%M%S).txt"
echo "drill_start=$(date '+%F %T')" | tee "$LOG"
./stop-omlx.sh | tee -a "$LOG"
launchctl kickstart -k "gui/$(id -u)/com.localai.omlx" 2>&1 | tee -a "$LOG"
health_ready=0; prewarm_ready=0
for i in $(seq 1 150); do
  off=$(( $(date +%s) - T0 ))
  if [ "$health_ready" -eq 0 ] && curl -sf --max-time 2 http://127.0.0.1:8010/health >/dev/null 2>&1; then
    health_ready=$off; echo "health_ready +${off}s" | tee -a "$LOG"
  fi
  if [ "$health_ready" -gt 0 ] && curl -s --max-time 2 http://127.0.0.1:8010/__gateway/status 2>/dev/null | \
     .venv/bin/python -c "import json,sys; d=json.load(sys.stdin); r=d.get('observability',{}).get('recent',[]); raise SystemExit(0 if len([x for x in r if x.get('outcome')=='ok' and x.get('priority')=='normal' and (x.get('prompt_tokens') or 0)>18000])>=3 else 1)" 2>/dev/null; then
    prewarm_ready=$off; echo "prewarm_ready +${off}s" | tee -a "$LOG"; break
  fi
  sleep 1
done
echo "health_ready=$health_ready prewarm_ready=$prewarm_ready total=$(( $(date +%s)-T0 ))s" | tee -a "$LOG"
[ "$health_ready" -gt 0 ] && [ "$prewarm_ready" -gt 0 ]
