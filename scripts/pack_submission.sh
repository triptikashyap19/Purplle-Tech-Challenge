#!/usr/bin/env bash
# Create submission zip (excludes venv, node_modules, videos, large files)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$(dirname "$ROOT")/store-intelligence-submission.zip"
cd "$ROOT"

zip -r "$OUT" . \
  -x "*.venv/*" \
  -x "*node_modules/*" \
  -x "*.pytest_cache/*" \
  -x "*__pycache__/*" \
  -x "*.git/*" \
  -x "*.DS_Store" \
  -x "*.mp4" \
  -x "*.pt" \
  -x "data/output_events.jsonl" \
  -x ".env"

echo "Created: $OUT"
ls -lh "$OUT"
