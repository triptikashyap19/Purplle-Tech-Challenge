"""CCTV detection pipeline — YOLOv8 + tracking + structured events."""

from __future__ import annotations

import argparse
import json
import logging
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

import cv2
import numpy as np

from pipeline.emit import EventEmitter
from pipeline.tracker import SimpleTracker
from pipeline.zones import line_crossed, load_store_layout, point_in_polygon

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
FOOTAGE_DIR = ROOT.parent


def load_yolo():
    try:
        from ultralytics import YOLO
        return YOLO("yolov8n.pt")
    except Exception as e:
        logger.warning("YOLO unavailable: %s", e)
        return None


def detect_yolo(model, frame, conf=0.4):
    h, w = frame.shape[:2]
    out = []
    for box in model(frame, classes=[0], verbose=False, conf=conf)[0].boxes:
        x1, y1, x2, y2 = box.xyxy[0].tolist()
        out.append((np.array([x1 / w, y1 / h, x2 / w, y2 / h]), float(box.conf)))
    return out


def detect_motion(frame, bg):
    fg = bg.apply(frame)
    cnts, _ = cv2.findContours(fg, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    h, w = frame.shape[:2]
    dets = []
    for c in cnts:
        if cv2.contourArea(c) < 2000:
            continue
        x, y, bw, bh = cv2.boundingRect(c)
        if bh < h * 0.08:
            continue
        dets.append((np.array([x / w, y / h, (x + bw) / w, (y + bh) / h]), 0.5))
    return dets


def process_clip(store_id, camera, clip_path, frame_skip=3, max_frames=None, api_url=None):
    cap = cv2.VideoCapture(str(clip_path))
    if not cap.isOpened():
        logger.warning("Skip missing clip %s", clip_path)
        return []
    fps = cap.get(cv2.CAP_PROP_FPS) or 15.0
    emitter = EventEmitter(store_id, camera.camera_id, datetime(2026, 3, 3, 14, 0, tzinfo=timezone.utc))
    tracker = SimpleTracker()
    model = load_yolo()
    bg = cv2.createBackgroundSubtractorMOG2() if not model else None
    sessions: dict[int, object] = {}
    frame_idx = processed = 0
    queue_count = 0
    exited_registry: dict[str, str] = {}

    while True:
        ret, frame = cap.read()
        if not ret or (max_frames and processed >= max_frames):
            break
        if frame_idx % frame_skip:
            frame_idx += 1
            continue
        dets = detect_yolo(model, frame) if model else detect_motion(frame, bg)
        tracks = tracker.update(dets, frame_idx)
        for track in tracks:
            if track.track_id not in sessions:
                sessions[track.track_id] = emitter.get_session(str(track.track_id))
            session = sessions[track.track_id]
            cx, cy = track.centroid
            if len(track.history) >= 2 and camera.entry_line and camera.camera_type == "entry_exit":
                cross = line_crossed(track.history[-2], track.history[-1], camera.entry_line, camera.direction_in)
                if cross == "in" and not track.crossed_entry:
                    gid = f"G{track.track_id}"
                    if gid in exited_registry:
                        session.visitor_id = exited_registry[gid]
                        emitter.emit(session, "REENTRY", frame_idx, fps, confidence=track.confidence)
                    else:
                        emitter.emit(session, "ENTRY", frame_idx, fps, confidence=track.confidence)
                    track.crossed_entry = True
                elif cross == "out" and not track.crossed_exit:
                    emitter.emit(session, "EXIT", frame_idx, fps, confidence=track.confidence)
                    exited_registry[f"G{track.track_id}"] = session.visitor_id
                    track.crossed_exit = True
            if camera.zones:
                for zone in camera.zones:
                    inside = point_in_polygon(cx, cy, zone.polygon)
                    if inside and track.current_zone != zone.zone_id:
                        track.current_zone = zone.zone_id
                        track.zone_enter_frame = frame_idx
                        emitter.emit(
                            session, "ZONE_ENTER", frame_idx, fps,
                            zone_id=zone.zone_id, confidence=track.confidence,
                            metadata={"sku_zone": zone.sku_zone},
                        )
                        if zone.zone_id == "BILLING" and queue_count > 0:
                            emitter.emit(
                                session, "BILLING_QUEUE_JOIN", frame_idx, fps,
                                zone_id="BILLING", confidence=track.confidence,
                                metadata={"queue_depth": queue_count},
                            )
                    elif not inside and track.current_zone == zone.zone_id:
                        emitter.emit(session, "ZONE_EXIT", frame_idx, fps, zone_id=zone.zone_id, confidence=track.confidence)
                        track.current_zone = None
            if camera.queue_roi:
                queue_count = sum(1 for t in tracks if point_in_polygon(*t.centroid, camera.queue_roi))
        frame_idx += 1
        processed += 1
    cap.release()
    logger.info("%s: %d events", camera.camera_id, len(emitter.events))
    if api_url and emitter.events:
        _ingest_batch(emitter.events, api_url)
    return emitter.events


def _ingest_batch(events, api_url, batch=100):
    import urllib.request
    for i in range(0, len(events), batch):
        payload = json.dumps({"events": [e.to_dict() for e in events[i : i + batch]]}).encode()
        req = urllib.request.Request(
            f"{api_url.rstrip('/')}/events/ingest", data=payload,
            headers={"Content-Type": "application/json"}, method="POST",
        )
        try:
            urllib.request.urlopen(req, timeout=30)
        except Exception as e:
            logger.warning("Ingest failed: %s", e)


def replay_sample(api_url: str) -> int:
    import urllib.request

    path = DATA_DIR / "sample_events.jsonl"
    events = [json.loads(line) for line in path.open()]
    req = urllib.request.Request(
        f"{api_url.rstrip('/')}/events/ingest",
        data=json.dumps({"events": events}).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    urllib.request.urlopen(req, timeout=30)
    logger.info("Replayed %d events", len(events))
    return 0


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--layout", type=Path, default=DATA_DIR / "store_layout.json")
    p.add_argument("--footage-dir", type=Path, default=FOOTAGE_DIR)
    p.add_argument("--output", type=Path, default=DATA_DIR / "output_events.jsonl")
    p.add_argument("--frame-skip", type=int, default=3)
    p.add_argument("--max-frames", type=int, default=300)
    p.add_argument("--api-url", default=None)
    p.add_argument("--replay-sample", action="store_true")
    args = p.parse_args(argv)
    if args.replay_sample:
        return replay_sample(args.api_url or "http://localhost:8000")
    all_events = []
    for store in load_store_layout(args.layout):
        for cam in store.cameras:
            clip = args.footage_dir / cam.clip_path
            if clip.exists():
                all_events.extend(
                    process_clip(store.store_id, cam, clip, args.frame_skip, args.max_frames, args.api_url)
                )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w") as f:
        for e in all_events:
            f.write(json.dumps(e.to_dict()) + "\n")
    logger.info("Wrote %d events to %s", len(all_events), args.output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
