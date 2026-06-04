from collections import defaultdict
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models.schemas import HeatmapResponse, ZoneHeatmapCell
from app.services.ingestion import EventRepository
from app.services.metrics import default_window
from app.services.sessions import unique_session_visitors

settings = get_settings()


class HeatmapService:
    def __init__(self, session: AsyncSession):
        self.repo = EventRepository(session)

    async def get_heatmap(
        self, store_id: str, start: datetime | None = None, end: datetime | None = None
    ) -> HeatmapResponse:
        window_start, window_end = default_window(end) if start is None else (start, end or datetime.now(timezone.utc))
        events = await self.repo.fetch_store_events(store_id, window_start, window_end)
        total_sessions = len(unique_session_visitors(events))
        zone_dwell: dict[str, list[int]] = defaultdict(list)
        zone_unique: dict[str, set[str]] = defaultdict(set)
        for e in events:
            if e.zone_id and e.event_type in ("ZONE_ENTER", "ZONE_DWELL"):
                zone_unique[e.zone_id].add(e.visitor_id)
                if e.dwell_ms > 0:
                    zone_dwell[e.zone_id].append(e.dwell_ms)
        max_visits = max((len(v) for v in zone_unique.values()), default=1)
        zones = []
        for zone_id, visitors in zone_unique.items():
            dwells = zone_dwell.get(zone_id, [])
            avg_dwell = sum(dwells) / len(dwells) if dwells else 0.0
            freq = len(visitors) / total_sessions if total_sessions else 0.0
            zones.append(
                ZoneHeatmapCell(
                    zone_id=zone_id,
                    visit_frequency=round(freq, 4),
                    avg_dwell_ms=round(avg_dwell, 1),
                    normalized_score=round((len(visitors) / max_visits) * 100, 2),
                )
            )
        return HeatmapResponse(
            store_id=store_id,
            window_start=window_start,
            window_end=window_end,
            zones=zones,
            data_confidence=total_sessions >= settings.heatmap_min_sessions,
        )
