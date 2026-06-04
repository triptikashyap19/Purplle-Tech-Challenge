from datetime import datetime, timedelta, timezone
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models.schemas import Anomaly, AnomalySeverity, AnomalyType
from app.services.ingestion import EventRepository
from app.services.metrics import MetricsService

settings = get_settings()


def _aware(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


class AnomalyService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repo = EventRepository(session)
        self.metrics = MetricsService(session)

    async def get_anomalies(self, store_id: str) -> list[Anomaly]:
        now = datetime.now(timezone.utc)
        window_start = now - timedelta(hours=24)
        metrics = await self.metrics.get_metrics(store_id, window_start, now)
        events = await self.repo.fetch_store_events(store_id, window_start, now)
        anomalies: list[Anomaly] = []

        if metrics.queue_depth >= 5:
            anomalies.append(
                Anomaly(
                    anomaly_id=str(uuid4()),
                    store_id=store_id,
                    anomaly_type=AnomalyType.QUEUE_SPIKE,
                    severity=AnomalySeverity.WARN if metrics.queue_depth < 8 else AnomalySeverity.CRITICAL,
                    timestamp=now,
                    explanation=f"Billing queue depth at {metrics.queue_depth} — above normal threshold.",
                    suggested_action="Deploy additional billing staff or open express lane.",
                    metadata={"queue_depth": metrics.queue_depth},
                )
            )

        baseline = 0.35
        if metrics.unique_visitors >= 5 and metrics.conversion_rate < baseline * 0.7:
            anomalies.append(
                Anomaly(
                    anomaly_id=str(uuid4()),
                    store_id=store_id,
                    anomaly_type=AnomalyType.CONVERSION_DROP,
                    severity=AnomalySeverity.WARN,
                    timestamp=now,
                    explanation=f"Conversion {metrics.conversion_rate:.1%} below baseline {baseline:.1%}.",
                    suggested_action="Review funnel drop-offs and in-store promotions.",
                    metadata={"current_rate": metrics.conversion_rate, "baseline": baseline},
                )
            )

        recent = [
            e
            for e in events
            if _aware(e.timestamp) >= now - timedelta(minutes=settings.dead_zone_threshold_minutes)
        ]
        if not any(e.event_type in ("ZONE_ENTER", "ZONE_DWELL") for e in recent) and metrics.unique_visitors > 0:
            anomalies.append(
                Anomaly(
                    anomaly_id=str(uuid4()),
                    store_id=store_id,
                    anomaly_type=AnomalyType.DEAD_ZONE,
                    severity=AnomalySeverity.INFO,
                    timestamp=now,
                    explanation=f"No zone activity in {settings.dead_zone_threshold_minutes} minutes.",
                    suggested_action="Verify camera coverage and floor staffing.",
                    metadata={},
                )
            )

        last_ts = await self.repo.last_event_timestamp(store_id)
        if last_ts:
            last_ts = _aware(last_ts)
            lag = (now - last_ts).total_seconds() / 60
            if lag > settings.stale_feed_threshold_minutes:
                anomalies.append(
                    Anomaly(
                        anomaly_id=str(uuid4()),
                        store_id=store_id,
                        anomaly_type=AnomalyType.STALE_FEED,
                        severity=AnomalySeverity.CRITICAL,
                        timestamp=now,
                        explanation=f"Last event {lag:.1f} minutes ago.",
                        suggested_action="Check camera ingest pipeline and network.",
                        metadata={"lag_minutes": lag},
                    )
                )
        return anomalies
