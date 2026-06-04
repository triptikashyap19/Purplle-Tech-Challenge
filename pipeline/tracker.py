from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np


@dataclass
class Track:
    track_id: int
    bbox: np.ndarray
    confidence: float
    frames_since_update: int = 0
    history: list[tuple[float, float]] = field(default_factory=list)
    crossed_entry: bool = False
    crossed_exit: bool = False
    current_zone: str | None = None
    zone_enter_frame: int = 0
    last_dwell_emit_frame: int = 0
    in_billing_queue: bool = False

    @property
    def centroid(self) -> tuple[float, float]:
        x1, y1, x2, y2 = self.bbox
        return ((x1 + x2) / 2, (y1 + y2) / 2)


def iou(a: np.ndarray, b: np.ndarray) -> float:
    x1, y1 = max(a[0], b[0]), max(a[1], b[1])
    x2, y2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0, x2 - x1) * max(0, y2 - y1)
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


class SimpleTracker:
    def __init__(self, iou_threshold: float = 0.3, max_age: int = 30):
        self.iou_threshold = iou_threshold
        self.max_age = max_age
        self.tracks: dict[int, Track] = {}
        self._next_id = 1

    def update(self, detections: list[tuple[np.ndarray, float]], frame_idx: int) -> list[Track]:
        matched: set[int] = set()
        results: list[Track] = []
        for det_bbox, conf in detections:
            best_id, best_iou = None, self.iou_threshold
            for tid, track in self.tracks.items():
                if tid in matched:
                    continue
                score = iou(det_bbox, track.bbox)
                if score > best_iou:
                    best_iou, best_id = score, tid
            if best_id is not None:
                track = self.tracks[best_id]
                track.bbox, track.confidence = det_bbox, conf
                track.frames_since_update = 0
                track.history.append(track.centroid)
                matched.add(best_id)
                results.append(track)
            else:
                track = Track(self._next_id, det_bbox, conf)
                track.history.append(track.centroid)
                self.tracks[self._next_id] = track
                matched.add(self._next_id)
                results.append(track)
                self._next_id += 1
        for tid in list(self.tracks):
            if tid not in matched:
                self.tracks[tid].frames_since_update += 1
                if self.tracks[tid].frames_since_update > self.max_age:
                    del self.tracks[tid]
        return results
