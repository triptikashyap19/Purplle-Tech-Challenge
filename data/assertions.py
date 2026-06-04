"""Example assertions for local validation (not the full scoring harness)."""

import httpx

API = "http://localhost:8000"
STORE = "STORE_BLR_002"


def test_health():
    r = httpx.get(f"{API}/health", timeout=10)
    assert r.status_code == 200
    assert "status" in r.json()


def test_metrics_after_seed():
    r = httpx.get(f"{API}/stores/{STORE}/metrics", timeout=10)
    assert r.status_code == 200
    data = r.json()
    assert "conversion_rate" in data
    assert data["unique_visitors"] >= 0


if __name__ == "__main__":
    test_health()
    print("health OK")
    test_metrics_after_seed()
    print("metrics OK")
