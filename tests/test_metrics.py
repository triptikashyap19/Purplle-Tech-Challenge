# PROMPT: metrics edge cases empty store, conversion, staff
# CHANGES MADE: abandonment rate test

from datetime import datetime, timezone
import pytest
from app.models.db_models import POSTransaction
from app.services.metrics import MetricsService
from tests.conftest import make_event


@pytest.mark.asyncio
async def test_empty(db_session):
    m = await MetricsService(db_session).get_metrics("STORE_BLR_002")
    assert m.unique_visitors == 0


@pytest.mark.asyncio
async def test_staff_excluded(db_session):
    db_session.add(make_event("ENTRY", "VIS_s", is_staff=True))
    await db_session.flush()
    assert (await MetricsService(db_session).get_metrics("STORE_BLR_002")).unique_visitors == 0


@pytest.mark.asyncio
async def test_conversion(db_session):
    db_session.add(make_event("ENTRY", "VIS_b", timestamp=datetime(2026, 3, 3, 14, 30, tzinfo=timezone.utc)))
    db_session.add(make_event("ZONE_ENTER", "VIS_b", zone_id="BILLING", timestamp=datetime(2026, 3, 3, 14, 35, tzinfo=timezone.utc)))
    db_session.add(POSTransaction(store_id="STORE_BLR_002", transaction_id="T1", timestamp=datetime(2026, 3, 3, 14, 38, tzinfo=timezone.utc), basket_value_inr=100))
    await db_session.flush()
    m = await MetricsService(db_session).get_metrics("STORE_BLR_002")
    assert m.conversion_rate == 1.0
