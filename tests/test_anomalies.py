# PROMPT: anomaly detection tests
# CHANGES MADE: use recent timestamps for queue spike

from datetime import datetime, timezone
import pytest
from app.services.anomalies import AnomalyService
from tests.conftest import make_event


@pytest.mark.asyncio
async def test_queue_spike(db_session):
    now = datetime.now(timezone.utc)
    db_session.add(make_event("ENTRY", "VIS_a", timestamp=now))
    for i in range(6):
        db_session.add(make_event("BILLING_QUEUE_JOIN", f"VIS_{i}", zone_id="BILLING", timestamp=now, metadata={"queue_depth": 6, "session_seq": 1}))
    await db_session.flush()
    types = [a.anomaly_type.value for a in await AnomalyService(db_session).get_anomalies("STORE_BLR_002")]
    assert "QUEUE_SPIKE" in types


@pytest.mark.asyncio
async def test_health(client):
    assert (await client.get("/health")).status_code == 200
