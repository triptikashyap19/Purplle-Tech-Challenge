# CHOICES.md — Store Intelligence Platform

## 1. Detection model: YOLOv8n + IoU tracker

**Alternatives:** YOLOv8s, RT-DETR, MediaPipe, DeepSORT+OSNet.

**AI suggested:** YOLOv8n with frame-skip=3; upgrade to v8s if billing recall <80%; RT-DETR for occlusion-heavy billing clip.

**We chose:** YOLOv8n + SimpleTracker (ByteTrack-lite IoU association).

**Override:** Skipped second RT-DETR model — operational complexity. Low-confidence detections are emitted, not dropped. ReID for re-entry uses a lightweight exit registry per clip; full OSNet deferred to production.

**Tradeoff:** Group entry and occlusion may under-count; mitigated by conf=0.4 and motion fallback when weights unavailable.

---

## 2. Event schema: flat append-only log

**Alternatives:** Session documents, graph store, hybrid events+sessions table.

**AI suggested:** Hybrid with sessions updated on each event for faster `/metrics`.

**We chose:** Single `events` table, Pydantic validation, UUID `event_id`, JSON `event_metadata` with `session_seq`, `queue_depth`, `sku_zone`.

**Override:** Rejected dual-write — replaying ingest would corrupt counters. Funnel/session logic computed at read time.

**Tradeoff:** Heavier read queries; acceptable at challenge scale; index on `(store_id, timestamp)`.

---

## 3. API architecture: FastAPI + PostgreSQL + Redis SSE

**Alternatives:** SQLite, GraphQL, Kafka+Flink, incremental metric counters.

**AI suggested:** FastAPI + Postgres + Redis; GraphQL for dashboard.

**We chose:** REST endpoints matching the brief exactly; SSE for live updates; batch ingest 500 events.

**Override:** No GraphQL — four fixed query shapes. No incremental counters — event log is source of truth.

**Tradeoff at 40 stores:** First break is metrics aggregation — fix with partitioning + Redis cache before Flink.

---

## Summary

| Decision | Choice | Key override |
|----------|--------|--------------|
| Detection | YOLOv8n + IoU | No dual-model RT-DETR |
| Schema | Flat idempotent events | No sessions dual-write |
| API | REST + Postgres + SSE | No GraphQL / no live counters |
