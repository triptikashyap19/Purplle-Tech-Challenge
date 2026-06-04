#!/usr/bin/env bash
# One-time local setup for pipeline (macOS-friendly)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

PYTHON="${PYTHON:-$(command -v python3)}"
if [[ -z "$PYTHON" ]]; then
  echo "Install Python 3 from https://www.python.org/downloads/ or: brew install python@3.12"
  exit 1
fi

echo "Using: $($PYTHON --version)"
"$PYTHON" -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt -r requirements-pipeline.txt
echo ""
echo "Done. Next:"
echo "  source .venv/bin/activate"
echo "  ./pipeline/run.sh --demo          # seed sample events to API"
echo "  ./pipeline/run.sh --max-frames 300  # process CCTV clips (quick test)"
