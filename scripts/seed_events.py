#!/usr/bin/env python3
import json
import sys
import urllib.request
from pathlib import Path

API = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"
path = Path(__file__).resolve().parents[1] / "data" / "sample_events.jsonl"
events = [json.loads(line) for line in path.open()]
req = urllib.request.Request(
    f"{API.rstrip('/')}/events/ingest",
    data=json.dumps({"events": events}).encode(),
    headers={"Content-Type": "application/json"},
    method="POST",
)
print(urllib.request.urlopen(req, timeout=30).read().decode())
