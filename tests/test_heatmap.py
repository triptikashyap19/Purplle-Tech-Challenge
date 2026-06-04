# PROMPT: heatmap confidence flag
# CHANGES MADE: normalization test

import pytest
from app.services.heatmap import HeatmapService
from tests.conftest import make_event


@pytest.mark.asyncio
async def test_low_confidence(db_session):
    db_session.add(make_event("ENTRY", "VIS_a"))
    await db_session.flush()
    h = await HeatmapService(db_session).get_heatmap("STORE_BLR_002")
    assert h.data_confidence is False
