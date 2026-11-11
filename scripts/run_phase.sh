#!/usr/bin/env bash
# Headless phase runner for the autonomous trading agent.
# Usage: run_phase.sh <a|b|c>
# Invoked by cron on the Raspberry Pi (see DEPLOY.md). Each call is a fresh,
# non-interactive Claude Code run that rebuilds context from CLAUDE.md +
# memory.json + journal/ + live Robinhood positions.
set -euo pipefail

# Repo root, regardless of where cron invokes us from.
cd "$(dirname "$0")/.."

PHASE="${1:-}"
case "$PHASE" in
  a|b|c) ;;
  *) echo "usage: $0 <a|b|c>" >&2; exit 2 ;;
esac

# Manual kill switch: `touch HALT` in the repo root halts all trading activity
# without editing crontab. `rm HALT` resumes.
if [ -f HALT ]; then
  echo "$(date '+%F %T %Z') HALT file present — phase ${PHASE} skipped"
  exit 0
fi

PROMPT_FILE="prompts/phase_${PHASE}.md"
if [ ! -f "$PROMPT_FILE" ]; then
  echo "missing prompt file: $PROMPT_FILE" >&2
  exit 1
fi

mkdir -p logs
TS="$(date +%F_%H%M%S)"
LOG="logs/phase_${PHASE}_${TS}.log"

# Optional model override, e.g. CLAUDE_MODEL=claude-sonnet-5-5 for the frequent
# Phase B runs to conserve subscription usage. Defaults to your configured model.
MODEL_ARG=()
if [ -n "${CLAUDE_MODEL:-}" ]; then
  MODEL_ARG=(--model "$CLAUDE_MODEL")
fi

echo "$(date '+%F %T %Z') starting phase ${PHASE}" | tee -a "$LOG"
# Capture claude's exit code instead of letting `set -e` abort before the
# "finished" line, so failures (e.g. expired OAuth) show up in the log.
rc=0
claude -p "$(cat "$PROMPT_FILE")" \
  --dangerously-skip-permissions \
  "${MODEL_ARG[@]}" \
  >> "$LOG" 2>&1 || rc=$?
echo "$(date '+%F %T %Z') finished phase ${PHASE} (exit ${rc})" | tee -a "$LOG"
exit "$rc"
