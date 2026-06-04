import asyncio
import json
import logging

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.schemas import HealthResponse
from app.services.health import HealthService, RealtimePublisher

logger = logging.getLogger(__name__)
router = APIRouter()
publisher = RealtimePublisher()


@router.get("/health", response_model=HealthResponse)
async def health(db: AsyncSession = Depends(get_db)) -> HealthResponse:
    return await HealthService(db).get_health()


@router.get("/stream/{store_id}")
async def stream_store_events(store_id: str, request: Request):
    async def gen():
        try:
            pubsub, client = await publisher.subscribe()
            yield f"data: {json.dumps({'type': 'connected', 'store_id': store_id})}\n\n"
            while True:
                if await request.is_disconnected():
                    break
                msg = await pubsub.get_message(ignore_subscribe_messages=True, timeout=1.0)
                if msg and msg.get("type") == "message":
                    data = json.loads(msg["data"])
                    if data.get("store_id") == store_id:
                        yield f"data: {json.dumps(data)}\n\n"
                await asyncio.sleep(0.1)
            await pubsub.unsubscribe(publisher.CHANNEL)
            await client.aclose()
        except Exception:
            yield f"data: {json.dumps({'type': 'error'})}\n\n"

    return StreamingResponse(gen(), media_type="text/event-stream")
