from collections import defaultdict
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models.db_models import POSTransaction
from app.models.schemas import StoreMetrics
from app.services.ingestion import EventRepository
from app.services.sessions import unique_session_visitors

settings = get_settings()


def default_window(end: datetime | None = None) -> tuple[datetime, datetime]:
    end_dt = end or datetime.now(timezone.utc)
    return end_dt - timedelta(days=365), end_dt


class MetricsService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repo = EventRepository(session)

    async def get_metrics(
        self,
        store_id: str,
        start: datetime | None = None,
        end: datetime | None = None,
    ) -> StoreMetrics:
        window_start, window_end = default_window(end) if start is None else (start, end or datetime.now(timezone.utc))
        events = await self.repo.fetch_store_events(store_id, window_start, window_end)
        visitors = unique_session_visitors(events)
        unique_visitors = len(visitors)
        exited = {e.visitor_id for e in events if e.event_type == "EXIT"}
        entered = {e.visitor_id for e in events if e.event_type in ("ENTRY", "REENTRY")}
        active_sessions = len(entered - exited)

        dwell_by_zone: dict[str, list[int]] = defaultdict(list)
        for e in events:
            if e.zone_id and e.dwell_ms > 0:
                dwell_by_zone[e.zone_id].append(e.dwell_ms)

        avg_dwell = {z: (sum(v) / len(v) if v else 0.0) for z, v in dwell_by_zone.items()}
        queue_depths = [
            e.event_metadata.get("queue_depth", 0)
            for e in events
            if e.event_type == "BILLING_QUEUE_JOIN" and e.event_metadata.get("queue_depth") is not None
        ]
        current_queue = queue_depths[-1] if queue_depths else 0
        abandon_count = sum(1 for e in events if e.event_type == "BILLING_QUEUE_ABANDON")
        queue_joins = sum(1 for e in events if e.event_type == "BILLING_QUEUE_JOIN")
        abandonment_rate = (abandon_count / queue_joins) if queue_joins else 0.0
        converted = await self.count_converted(store_id, events, window_start, window_end)
        conversion_rate = (converted / unique_visitors) if unique_visitors else 0.0

        txn_result = await self.session.execute(
            select(POSTransaction).where(
                POSTransaction.store_id == store_id,
                POSTransaction.timestamp >= window_start,
                POSTransaction.timestamp <= window_end,
            )
        )
        transactions = list(txn_result.scalars().all())

        return StoreMetrics(
            store_id=store_id,
            window_start=window_start,
            window_end=window_end,
            unique_visitors=unique_visitors,
            active_sessions=active_sessions,
            conversion_rate=round(conversion_rate, 4),
            avg_dwell_by_zone={k: round(v, 1) for k, v in avg_dwell.items()},
            queue_depth=current_queue,
            abandonment_rate=round(abandonment_rate, 4),
            total_transactions=len(transactions),
        )

    async def count_converted(self, store_id: str, events: list, window_start: datetime, window_end: datetime) -> int:
        txn_result = await self.session.execute(
            select(POSTransaction).where(
                POSTransaction.store_id == store_id,
                POSTransaction.timestamp >= window_start,
                POSTransaction.timestamp <= window_end,
            )
        )
        transactions = list(txn_result.scalars().all())
        billing_visitors: dict[str, list[datetime]] = defaultdict(list)
        for e in events:
            if e.zone_id == "BILLING" or (
                e.event_type in ("BILLING_QUEUE_JOIN", "ZONE_ENTER") and e.zone_id == "BILLING"
            ):
                billing_visitors[e.visitor_id].append(e.timestamp)
        converted: set[str] = set()
        window_delta = timedelta(minutes=settings.conversion_window_minutes)
        for txn in transactions:
            for vid, times in billing_visitors.items():
                if any(txn.timestamp - window_delta <= t <= txn.timestamp for t in times):
                    converted.add(vid)
        return len(converted)
