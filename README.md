# Store Intelligence Platform

Production-grade retail analytics: **CCTV → YOLOv8 detection → Events API → Live dashboard**.

North star: **Offline conversion rate** = purchasers ÷ unique visitors.

## Quick start

```bash
cd store-intelligence
cp .env.example .env
docker compose up --build
```

| Service | URL |
|---------|-----|
| API docs | http://localhost:8000/docs |
| Dashboard | http://localhost:3000 |
| Health | http://localhost:8000/health |

## Seed demo data (no GPU)

```bash
python scripts/seed_events.py http://localhost:8000
# or
./pipeline/run.sh --demo
```

Then open http://localhost:3000 — metrics update every 5 seconds.

## Run detection on CCTV clips

Clips live in the parent folder (`../CAM 1.mp4`, etc.):

```bash
pip install -r requirements-pipeline.txt
./pipeline/run.sh
# limits frames for speed: python -m pipeline.detect --max-frames 500 --api-url http://localhost:8000
```

Output: `data/output_events.jsonl` (auto-ingested when `--api-url` is set).

## API

- `POST /events/ingest` — batch ≤500, idempotent by `event_id`
- `GET /stores/{id}/metrics`
- `GET /stores/{id}/funnel`
- `GET /stores/{id}/heatmap`
- `GET /stores/{id}/anomalies`
- `GET /health`
- `GET /stream/{id}` — SSE for dashboard

## Development

```bash
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
docker compose up db redis -d
export DATABASE_URL=postgresql+asyncpg://storeintel:storeintel@localhost:5432/storeintel
export DATABASE_URL_SYNC=postgresql://storeintel:storeintel@localhost:5432/storeintel
alembic upgrade head
uvicorn app.main:app --reload
pytest
```

## Docs

- [docs/DESIGN.md](docs/DESIGN.md)
- [docs/CHOICES.md](docs/CHOICES.md)

## Structure

```
pipeline/   CV detection + event emission
app/        FastAPI intelligence API
frontend/   Next.js command center
tests/      pytest (>70% coverage)
data/       store_layout, POS, sample events
```
