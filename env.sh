# >>> oMLX localAI environment >>>
# Source this file from ~/.zprofile / ~/.zshrc; persistent and idempotent.
export OMLX_HOME="/Users/404jailbreak/localAI"
export OMLX_UPSTREAM_URL="http://127.0.0.1:8000/v1"
export OMLX_GATEWAY_URL="http://127.0.0.1:8010"
export OMLX_BASE_URL="http://127.0.0.1:8010/v1"
export OMLX_API_KEY="local-omlx"
# Drop-in OpenAI-compatible variables for tools that read the standard names.
export OPENAI_BASE_URL="http://127.0.0.1:8010/v1"
export OPENAI_API_KEY="local-omlx"
# Model IDs (gateway also accepts the short aliases brain / soldier).
export OMLX_BRAIN_MODEL="Muse-Glimmer-1.5-30B-Abliterated-QAD-INT4-Vision-MLX"
export OMLX_SOLDIER_MODEL="Qwen4-35B-A3B-abliterated-UD-Q4_K_M"
export OMLX_DEFAULT_MODEL="$OMLX_BRAIN_MODEL"
export OMLX_MAX_CONTEXT="262144"
# Scheduler tuning: one model resident at a time; Queen... I mean soldier lanes.
export OMLX_BRAIN_MAX_CONCURRENCY="8"
export OMLX_SOLDIER_MAX_CONCURRENCY="64"
export OMLX_GUARD_CHARS="200000"
# QoS: interactive DSH=foreground, scripts=normal, eval=background; background gets half caps.
export OMLX_PRIORITY_AGING_SECONDS="60"
export OMLX_PRIORITY_AGING_MAX="2.5"
# soldier-auto alias: escalate hard math/logic/debug prompts from none to this effort.
export OMLX_AUTO_REASON_EFFORT="low"
export PREWARM_MIN_CACHE_RATIO="0.75"
export OMLX_BRAIN_BACKGROUND_CAP="2"
export OMLX_SOLDIER_BACKGROUND_CAP="2"
# CLI tools from the workspace install.
case ":$PATH:" in
  *":/Users/404jailbreak/localAI/.venv/bin:"*) ;;
  *) export PATH="/Users/404jailbreak/localAI/.venv/bin:/Users/404jailbreak/localAI/apps/bin:$PATH" ;;
esac
# Convenience commands.
alias omlx-up="cd $OMLX_HOME && ./start-omlx.sh"
alias omlx-down="cd $OMLX_HOME && ./stop-omlx.sh"
alias omlx-status="curl -s http://127.0.0.1:8010/__gateway/status | python3 -m json.tool"
# <<< oMLX localAI environment <<<
