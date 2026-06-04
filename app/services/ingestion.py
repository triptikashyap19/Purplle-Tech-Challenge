import csv
import logging
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models.db_models import EventRecord, POSTransaction
from app.models.schemas import IngestResult, StoreEvent

logger = logging.getLogger(__name__)


class EventRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_existing_event_ids(self, event_ids: list[UUID]) -> set[UUID]:
        if not event_ids:
            return set()
        stmt = select(EventRecord.event_id).where(EventRecord.event_id.in_(event_ids))
        result = await self.session.execute(stmt)
        return set(result.scalars().all())

    async def insert_events(self, events: list[StoreEvent]) -> int:
        if not events:
            return 0
        now = datetime.now(timezone.utc)
        for e in events:
            self.session.add(
                EventRecord(
                    event_id=e.event_id,
                    store_id=e.store_id,
                    camera_id=e.camera_id,
                    visitor_id=e.visitor_id,
                    event_type=e.event_type.value,
                    timestamp=e.timestamp,
                    zone_id=e.zone_id,
                    dwell_ms=e.dwell_ms,
                    is_staff=e.is_staff,
                    confidence=e.confidence,
                    event_metadata=e.metadata.model_dump(),
                    ingested_at=now,
                )
            )
        await self.session.flush()
        return len(events)

    async def fetch_store_events(
        self, store_id: str, start: datetime, end: datetime, *, customer_only: bool = True
    ) -> list[EventRecord]:
        stmt = (
            select(EventRecord)
            .where(
                EventRecord.store_id == store_id,
                EventRecord.timestamp >= start,
                EventRecord.timestamp <= end,
            )
            .order_by(EventRecord.timestamp)
        )
        if customer_only:
            stmt = stmt.where(EventRecord.is_staff.is_(False))
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def last_event_timestamp(self, store_id: str) -> datetime | None:
        result = await self.session.execute(
            select(EventRecord.timestamp)
            .where(EventRecord.store_id == store_id)
            .order_by(EventRecord.timestamp.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def all_store_ids(self) -> list[str]:
        result = await self.session.execute(select(EventRecord.store_id).distinct())
        return list(result.scalars().all())


class IngestionService:
    def __init__(self, session: AsyncSession):
        self.repo = EventRepository(session)

    async def ingest(self, events: list[StoreEvent]) -> IngestResult:
        existing = await self.repo.get_existing_event_ids([e.event_id for e in events])
        new_events = [e for e in events if e.event_id not in existing]
        inserted = await self.repo.insert_events(new_events)
        return IngestResult(accepted=inserted, duplicates=len(existing), rejected=0, errors=[])


async def seed_pos_transactions(session: AsyncSession) -> None:
    settings = get_settings()
    path = settings.data_dir / "pos_transactions.csv"
    if not path.exists():
        return
    if (await session.execute(select(POSTransaction.id).limit(1))).scalar_one_or_none():
        return
    rows = []
    with path.open() as f:
        for row in csv.DictReader(f):
            rows.append(
                {
                    "store_id": row["store_id"],
                    "transaction_id": row["transaction_id"],
                    "timestamp": datetime.fromisoformat(row["timestamp"].replace("Z", "+00:00")),
                    "basket_value_inr": float(row["basket_value_inr"]),
                }
            )
    if rows:
        for r in rows:
            session.add(POSTransaction(**r))
        logger.info("Seeded %d POS transactions", len(rows))
