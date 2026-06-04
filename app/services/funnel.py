from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.schemas import FunnelResponse, FunnelStage
from app.services.ingestion import EventRepository
from app.services.metrics import MetricsService, default_window
from app.services.sessions import unique_session_visitors


class FunnelService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repo = EventRepository(session)

    async def get_funnel(
        self, store_id: str, start: datetime | None = None, end: datetime | None = None
    ) -> FunnelResponse:
        window_start, window_end = default_window(end) if start is None else (start, end or datetime.now(timezone.utc))
        events = await self.repo.fetch_store_events(store_id, window_start, window_end)
        entry_visitors = unique_session_visitors(events)
        total = len(entry_visitors)
        zone_visitors = {
            e.visitor_id
            for e in events
            if e.event_type in ("ZONE_ENTER", "ZONE_DWELL") and e.zone_id and e.zone_id != "BILLING"
        }
        billing_visitors = {
            e.visitor_id
            for e in events
            if e.event_type in ("ZONE_ENTER", "BILLING_QUEUE_JOIN") and e.zone_id == "BILLING"
        }
        converted = await MetricsService(self.session).count_converted(store_id, events, window_start, window_end)
        zone_count = len(entry_visitors & zone_visitors)
        billing_count = len(entry_visitors & billing_visitors)
        stages = [
            FunnelStage(stage="Entry", count=total, drop_off_pct=None),
            FunnelStage(
                stage="Zone Visit",
                count=zone_count,
                drop_off_pct=round((1 - zone_count / total) * 100, 2) if total else None,
            ),
            FunnelStage(
                stage="Billing Queue",
                count=billing_count,
                drop_off_pct=round((1 - billing_count / zone_count) * 100, 2) if zone_count else None,
            ),
            FunnelStage(
                stage="Purchase",
                count=converted,
                drop_off_pct=round((1 - converted / billing_count) * 100, 2) if billing_count else None,
            ),
        ]
        return FunnelResponse(
            store_id=store_id,
            window_start=window_start,
            window_end=window_end,
            stages=stages,
            total_sessions=total,
        )
