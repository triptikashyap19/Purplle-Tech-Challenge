import logging
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Body, Depends, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.schemas import (
    Anomaly,
    FunnelResponse,
    HeatmapResponse,
    IngestResult,
    StoreEvent,
    StoreMetrics,
)
from app.services.anomalies import AnomalyService
from app.services.funnel import FunnelService
from app.services.health import RealtimePublisher
from app.services.heatmap import HeatmapService
from app.services.ingestion import IngestionService
from app.services.metrics import MetricsService

logger = logging.getLogger(__name__)
router = APIRouter()
publisher = RealtimePublisher()


@router.post("/events/ingest", response_model=IngestResult)
async def ingest_events(
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    body: dict = Body(...),
) -> IngestResult:
    raw = body.get("events", [])[:500]
    parsed: list[StoreEvent] = []
    errors: list[dict] = []
    for item in raw:
        try:
            parsed.append(StoreEvent.model_validate(item))
        except Exception as exc:
            errors.append({"event_id": str(item.get("event_id", "")), "error": str(exc)})

    result = await IngestionService(db).ingest(parsed)
    result.errors.extend(errors)
    result.rejected = len(errors)

    logger.info(
        "ingest",
        extra={
            "endpoint": "/events/ingest",
            "event_count": len(raw),
            "status_code": 200,
            "latency_ms": getattr(request.state, "latency_ms", 0),
            "store_id": parsed[0].store_id if parsed else None,
        },
    )
    if result.accepted and parsed:
        await publisher.publish(parsed[0].store_id, {"accepted": result.accepted})
    return result


@router.get("/stores/{store_id}/metrics", response_model=StoreMetrics)
async def get_metrics(
    store_id: str,
    db: Annotated[AsyncSession, Depends(get_db)],
    start: datetime | None = Query(None),
    end: datetime | None = Query(None),
) -> StoreMetrics:
    return await MetricsService(db).get_metrics(store_id, start, end)


@router.get("/stores/{store_id}/funnel", response_model=FunnelResponse)
async def get_funnel(
    store_id: str,
    db: Annotated[AsyncSession, Depends(get_db)],
    start: datetime | None = Query(None),
    end: datetime | None = Query(None),
) -> FunnelResponse:
    return await FunnelService(db).get_funnel(store_id, start, end)


@router.get("/stores/{store_id}/heatmap", response_model=HeatmapResponse)
async def get_heatmap(
    store_id: str,
    db: Annotated[AsyncSession, Depends(get_db)],
    start: datetime | None = Query(None),
    end: datetime | None = Query(None),
) -> HeatmapResponse:
    return await HeatmapService(db).get_heatmap(store_id, start, end)


@router.get("/stores/{store_id}/anomalies", response_model=list[Anomaly])
async def get_anomalies(store_id: str, db: Annotated[AsyncSession, Depends(get_db)]) -> list[Anomaly]:
    return await AnomalyService(db).get_anomalies(store_id)
