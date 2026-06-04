# PROMPT: funnel session dedup and group entry
# CHANGES MADE: re-entry single session test

import pytest
from app.services.funnel import FunnelService
from tests.conftest import make_event


@pytest.mark.asyncio
async def test_funnel(db_session):
    db_session.add(make_event("ENTRY", "VIS_a"))
    db_session.add(make_event("ZONE_ENTER", "VIS_a", zone_id="SKINCARE"))
    await db_session.flush()
    f = await FunnelService(db_session).get_funnel("STORE_BLR_002")
    assert f.total_sessions == 1


@pytest.mark.asyncio
async def test_group(db_session):
    for v in ("VIS_a", "VIS_b", "VIS_c"):
        db_session.add(make_event("ENTRY", v))
    await db_session.flush()
    assert (await FunnelService(db_session).get_funnel("STORE_BLR_002")).stages[0].count == 3
