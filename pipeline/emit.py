from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from pipeline.schemas import EventMetadata, StoreEvent


@dataclass
class VisitorSession:
    visitor_id: str
    store_id: str
    session_seq: int = 0
    is_staff: bool = False

    def next_seq(self) -> int:
        self.session_seq += 1
        return self.session_seq


class EventEmitter:
    def __init__(self, store_id: str, camera_id: str, clip_start: datetime):
        self.store_id = store_id
        self.camera_id = camera_id
        self.clip_start = clip_start
        self.events: list[StoreEvent] = []
        self.sessions: dict[str, VisitorSession] = {}

    def _ts(self, frame_idx: int, fps: float) -> str:
        return (self.clip_start + timedelta(seconds=frame_idx / fps)).astimezone(timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%SZ"
        )

    def get_session(self, track_id: str, is_staff: bool = False) -> VisitorSession:
        key = f"{self.store_id}:{track_id}"
        if key not in self.sessions:
            self.sessions[key] = VisitorSession(f"VIS_{uuid.uuid4().hex[:6]}", self.store_id, is_staff=is_staff)
        return self.sessions[key]

    def emit(self, session, event_type, frame_idx, fps, **kwargs) -> StoreEvent:
        meta = kwargs.pop("metadata", {}) or {}
        event = StoreEvent(
            event_id=str(uuid.uuid4()),
            store_id=self.store_id,
            camera_id=self.camera_id,
            visitor_id=session.visitor_id,
            event_type=event_type,
            timestamp=self._ts(frame_idx, fps),
            zone_id=kwargs.get("zone_id"),
            dwell_ms=kwargs.get("dwell_ms", 0),
            is_staff=session.is_staff,
            confidence=kwargs.get("confidence", 0.9),
            metadata=EventMetadata(session_seq=session.next_seq(), **meta),
        )
        self.events.append(event)
        return event
