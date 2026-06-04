from datetime import datetime
from enum import Enum
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class EventType(str, Enum):
    ENTRY = "ENTRY"
    EXIT = "EXIT"
    ZONE_ENTER = "ZONE_ENTER"
    ZONE_EXIT = "ZONE_EXIT"
    ZONE_DWELL = "ZONE_DWELL"
    BILLING_QUEUE_JOIN = "BILLING_QUEUE_JOIN"
    BILLING_QUEUE_ABANDON = "BILLING_QUEUE_ABANDON"
    REENTRY = "REENTRY"


class EventMetadata(BaseModel):
    model_config = ConfigDict(extra="allow")

    queue_depth: int | None = None
    sku_zone: str | None = None
    session_seq: int = Field(default=1, ge=1)


class StoreEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_id: UUID
    store_id: str
    camera_id: str
    visitor_id: str
    event_type: EventType
    timestamp: datetime
    zone_id: str | None = None
    dwell_ms: int = Field(default=0, ge=0)
    is_staff: bool = False
    confidence: float = Field(ge=0.0, le=1.0)
    metadata: EventMetadata = Field(default_factory=EventMetadata)

    @field_validator("timestamp")
    @classmethod
    def ensure_utc(cls, v: datetime) -> datetime:
        from datetime import timezone

        if v.tzinfo is None:
            return v.replace(tzinfo=timezone.utc)
        return v.astimezone(timezone.utc)


class IngestRequest(BaseModel):
    events: list[StoreEvent] = Field(..., max_length=500)


class IngestResult(BaseModel):
    accepted: int
    duplicates: int
    rejected: int
    errors: list[dict[str, Any]] = Field(default_factory=list)


class AnomalySeverity(str, Enum):
    INFO = "INFO"
    WARN = "WARN"
    CRITICAL = "CRITICAL"


class AnomalyType(str, Enum):
    QUEUE_SPIKE = "QUEUE_SPIKE"
    CONVERSION_DROP = "CONVERSION_DROP"
    DEAD_ZONE = "DEAD_ZONE"
    STALE_FEED = "STALE_FEED"


class Anomaly(BaseModel):
    anomaly_id: str
    store_id: str
    anomaly_type: AnomalyType
    severity: AnomalySeverity
    timestamp: datetime
    explanation: str
    suggested_action: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class FunnelStage(BaseModel):
    stage: str
    count: int
    drop_off_pct: float | None = None


class FunnelResponse(BaseModel):
    store_id: str
    window_start: datetime
    window_end: datetime
    stages: list[FunnelStage]
    total_sessions: int


class ZoneHeatmapCell(BaseModel):
    zone_id: str
    visit_frequency: float
    avg_dwell_ms: float
    normalized_score: float


class HeatmapResponse(BaseModel):
    store_id: str
    window_start: datetime
    window_end: datetime
    zones: list[ZoneHeatmapCell]
    data_confidence: bool


class StoreMetrics(BaseModel):
    store_id: str
    window_start: datetime
    window_end: datetime
    unique_visitors: int
    active_sessions: int
    conversion_rate: float
    avg_dwell_by_zone: dict[str, float]
    queue_depth: int
    abandonment_rate: float
    total_transactions: int


class HealthStoreStatus(BaseModel):
    store_id: str
    last_event_at: datetime | None
    status: str
    lag_minutes: float | None = None


class HealthResponse(BaseModel):
    status: str
    database: str
    redis: str
    stores: list[HealthStoreStatus]
    warnings: list[str] = Field(default_factory=list)


class ErrorResponse(BaseModel):
    error: str
    detail: str
    trace_id: str | None = None
