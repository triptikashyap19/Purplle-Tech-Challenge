# PROMPT: idempotent ingest tests
# CHANGES MADE: partial validation failure test

import uuid
import pytest


@pytest.mark.asyncio
async def test_ingest(client, sample_event_dict):
    r = await client.post("/events/ingest", json={"events": [sample_event_dict]})
    assert r.status_code == 200
    assert r.json()["accepted"] == 1


@pytest.mark.asyncio
async def test_idempotent(client, sample_event_dict):
    eid = str(uuid.uuid4())
    sample_event_dict["event_id"] = eid
    await client.post("/events/ingest", json={"events": [sample_event_dict]})
    r2 = await client.post("/events/ingest", json={"events": [sample_event_dict]})
    assert r2.json()["duplicates"] == 1


@pytest.mark.asyncio
async def test_partial(client, sample_event_dict):
    bad = {**sample_event_dict, "confidence": 2.0}
    good = {**sample_event_dict, "event_id": str(uuid.uuid4())}
    r = await client.post("/events/ingest", json={"events": [bad, good]})
    assert r.json()["accepted"] >= 1
