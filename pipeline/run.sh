#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

# macOS often has python3/pip3 but not python/pip
PYTHON="${PYTHON:-$(command -v python3 || command -v python || true)}"
if [[ -z "$PYTHON" ]]; then
  echo "ERROR: python3 not found. Install Python 3.11+ from https://www.python.org/downloads/"
  exit 1
fi

API_URL="${API_URL:-http://localhost:8000}"
FOOTAGE_DIR="${FOOTAGE_DIR:-$(dirname "$ROOT")}"

if [[ "${1:-}" == "--demo" ]]; then
  "$PYTHON" -m pipeline.detect --replay-sample --api-url "$API_URL"
  exit 0
fi

"$PYTHON" -m pipeline.detect --footage-dir "$FOOTAGE_DIR" --output data/output_events.jsonl --api-url "$API_URL" "$@"
