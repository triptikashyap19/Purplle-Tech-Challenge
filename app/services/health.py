import json
from datetime import datetime, timezone

import redis.asyncio as aioredis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import check_db_connection
from app.models.schemas import HealthResponse, HealthStoreStatus
from app.services.ingestion import EventRepository

settings = get_settings()
KNOWN_STORES = ["STORE_BLR_002", "STORE_MUM_001"]


class HealthService:
    def __init__(self, session: AsyncSession):
        self.repo = EventRepository(session)

    async def get_health(self) -> HealthResponse:
        now = datetime.now(timezone.utc)
        db_ok = await check_db_connection()
        redis_status = await self._check_redis()
        warnings: list[str] = []
        store_ids = await self.repo.all_store_ids() or KNOWN_STORES
        store_statuses: list[HealthStoreStatus] = []

        for store_id in store_ids:
            last_ts = await self.repo.last_event_timestamp(store_id)
            lag_minutes = None
            status = "OK"
            if last_ts is None:
                status = "NO_DATA"
            else:
                if last_ts.tzinfo is None:
                    last_ts = last_ts.replace(tzinfo=timezone.utc)
                lag_minutes = round((now - last_ts).total_seconds() / 60, 2)
                if lag_minutes > settings.stale_feed_threshold_minutes:
                    status = "STALE_FEED"
                    warnings.append(f"{store_id}: feed stale ({lag_minutes} min)")

            store_statuses.append(
                HealthStoreStatus(
                    store_id=store_id,
                    last_event_at=last_ts,
                    status=status,
                    lag_minutes=lag_minutes,
                )
            )

        overall = "healthy" if db_ok and redis_status == "connected" else "degraded"
        if not db_ok:
            overall = "unhealthy"
        return HealthResponse(
            status=overall,
            database="connected" if db_ok else "unavailable",
            redis=redis_status,
            stores=store_statuses,
            warnings=warnings,
        )

    async def _check_redis(self) -> str:
        try:
            client = aioredis.from_url(settings.redis_url, decode_responses=True)
            await client.ping()
            await client.aclose()
            return "connected"
        except Exception:
            return "unavailable"


class RealtimePublisher:
    CHANNEL = "store_events"

    async def publish(self, store_id: str, payload: dict) -> None:
        try:
            client = aioredis.from_url(settings.redis_url, decode_responses=True)
            await client.publish(self.CHANNEL, json.dumps({"store_id": store_id, **payload}))
            await client.aclose()
        except Exception:
            pass

    async def subscribe(self):
        client = aioredis.from_url(settings.redis_url, decode_responses=True)
        pubsub = client.pubsub()
        await pubsub.subscribe(self.CHANNEL)
        return pubsub, client
