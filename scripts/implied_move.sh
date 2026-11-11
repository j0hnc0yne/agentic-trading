#!/usr/bin/env bash
set -euo pipefail

if [ "$#" -ne 1 ]; then
    echo "Usage: $0 <TICKER>" >&2
    exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
TICKER="$(echo "$1" | tr '[:lower:]' '[:upper:]')"

exec "$REPO_ROOT/.venv/bin/python" "$SCRIPT_DIR/implied_move.py" "$TICKER"
