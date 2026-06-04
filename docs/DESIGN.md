# DESIGN.md — Store Intelligence Platform

## Overview

The platform converts anonymised CCTV into real-time store analytics for Apex Retail. Raw video passes through a computer-vision detection layer, emits structured behavioural events, and feeds a FastAPI intelligence API backed by PostgreSQL. A Next.js command-center dashboard polls (and optionally subscribes via SSE) for live KPIs.

The north star metric is **offline conversion rate**: visitors who purchased (POS correlated within a 5-minute billing-window) divided by unique visitor sessions.

## Architecture

```
CCTV → pipeline/ (YOLOv8 + IoU tracker) → POST /events/ingest
                                              ↓
                                         PostgreSQL (events)
                                              ↓
                                    metrics / funnel / heatmap / anomalies
                                              ↓
                              Redis pub/sub → SSE → frontend/
```

### Detection layer

YOLOv8n detects persons; an IoU-based tracker maintains track IDs per clip. Zone polygons and entry lines come from `data/store_layout.json`. Events include ENTRY, EXIT, ZONE_*, BILLING_QUEUE_*, REENTRY with confidence scores never suppressed.

### API layer

FastAPI async services compute metrics on read from an append-only event log. Idempotent ingest uses `event_id` unique constraint. Staff events are stored with `is_staff=true` and excluded from customer metrics at query time.

### Realtime

Redis pub/sub notifies SSE subscribers after ingest. Dashboard falls back to 5-second polling if Redis is unavailable.

## Event lifecycle

1. Frame → detection → track association  
2. Line crossing / zone containment → event type  
3. Session `visitor_id` assigned on ENTRY; REENTRY reuses prior ID  
4. JSONL or HTTP batch ingest  
5. Deduplication + persistence  
6. Aggregation on API read  
7. Optional Redis broadcast  

## Scalability (40 stores)

| Bottleneck | Mitigation |
|------------|------------|
| Event table growth | Partition by `(store_id, date)` |
| Metrics latency | Redis cache TTL 15s |
| Cross-camera dedup | OSNet ReID + central visitor graph (future) |
| Ingest throughput | Batch 500, connection pool 10+20 |

## Tradeoffs

- **Compute-on-read** vs materialised counters — chose read-path for idempotent replay correctness  
- **YOLOv8n** vs heavier models — speed for 20-min clips; document upgrade path  
- **SSE** vs WebSocket — unidirectional updates suffice  

## AI-assisted decisions

1. **VLM zone classification** — considered for ambiguous zones; rejected for latency. Rule-based polygons from `store_layout.json` used instead.  
2. **Dual-write sessions table** — AI suggested; rejected to avoid ingest inconsistency. Session logic lives in funnel service.  
3. **Tremor dashboard templates** — rejected; custom dark UI built with Framer Motion + Recharts for premium density.

## Observability

Structured JSON logs: `trace_id`, `request_id`, `endpoint`, `latency_ms`, `event_count`, `status_code`. `/health` reports per-store feed lag and STALE_FEED when >10 minutes.

## Deployment

`docker compose up` runs Postgres, Redis, API (Alembic migrate on start), and Next.js frontend. Pipeline runs via `docker compose --profile pipeline run pipeline` or `./pipeline/run.sh` locally.
