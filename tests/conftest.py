import os
import uuid
from datetime import datetime, timezone

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

os.environ["TESTING"] = "1"
from app.core.database import Base, get_db
from app.main import app
from app.models.db_models import EventRecord


@pytest.fixture
def sample_event_dict():
    return {
        "event_id": str(uuid.uuid4()),
        "store_id": "STORE_BLR_002",
        "camera_id": "CAM_ENTRY_01",
        "visitor_id": "VIS_test01",
        "event_type": "ENTRY",
        "timestamp": "2026-03-03T14:10:00Z",
        "zone_id": None,
        "dwell_ms": 0,
        "is_staff": False,
        "confidence": 0.9,
        "metadata": {"session_seq": 1},
    }


@pytest_asyncio.fixture
async def db_session():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as session:
        yield session
    await engine.dispose()


@pytest_asyncio.fixture
async def client(db_session):
    async def override():
        yield db_session

    app.dependency_overrides[get_db] = override
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


def make_event(event_type, visitor_id, **kw):
    return EventRecord(
        event_id=uuid.uuid4(),
        store_id="STORE_BLR_002",
        camera_id="CAM_ENTRY_01",
        visitor_id=visitor_id,
        event_type=event_type,
        timestamp=kw.get("timestamp", datetime(2026, 3, 3, 14, 10, tzinfo=timezone.utc)),
        zone_id=kw.get("zone_id"),
        dwell_ms=kw.get("dwell_ms", 0),
        is_staff=kw.get("is_staff", False),
        confidence=0.9,
        event_metadata=kw.get("metadata", {"session_seq": 1}),
        ingested_at=datetime.now(timezone.utc),
    )
