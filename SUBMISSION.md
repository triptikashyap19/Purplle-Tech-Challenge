# Hackathon Submission — Copy & Paste Guide

Use the sections below directly in the submission form. Replace placeholders marked `[YOUR_...]`.

---

## Title

**Apex Store Intelligence — Real-Time Retail Analytics from CCTV**

(Alternatives: *Store Intelligence Platform: Offline Conversion at Scale* | *CCTV-to-Insights Pipeline for Retail Command Centers*)

---

## Description

**Apex Store Intelligence** turns anonymised in-store CCTV into live retail analytics — the offline equivalent of e-commerce session tracking.

### Problem
Physical stores are a data blind spot: online teams see every click, but stores only have cameras and POS receipts with no link between foot traffic and purchases.

### Solution
An end-to-end pipeline:

1. **Detection layer** — YOLOv8 person detection + multi-object tracking on CCTV clips; entry/exit, zone dwell, billing queue, staff exclusion, re-entry handling.
2. **Event stream** — Structured JSON events (schema-compliant, idempotent `event_id`, confidence scores preserved).
3. **Intelligence API** — FastAPI + PostgreSQL: ingest, real-time metrics, conversion funnel, zone heatmap, operational anomalies.
4. **Live dashboard** — Next.js command center with KPIs, funnel, anomalies, 5s live refresh.

### North star metric
**Offline conversion rate** = visitors who purchased (POS correlated within 5 min of billing zone) ÷ unique visitor sessions.

### Tech stack
- **CV:** YOLOv8n, OpenCV, zone geometry from `store_layout.json`
- **Backend:** FastAPI, SQLAlchemy, PostgreSQL, Redis (SSE)
- **Frontend:** Next.js 15, Tailwind, Framer Motion, Recharts
- **Ops:** Docker Compose, Alembic, structured JSON logging, pytest (>70% coverage)

### Highlights
- Idempotent batch ingest (500 events)
- Staff excluded from customer metrics
- Anomalies: queue spike, conversion drop, dead zone, stale feed
- Production-minded: health endpoint, trace IDs, DESIGN.md + CHOICES.md

### Links (update after you push)
- Repository: `[YOUR_GITHUB_URL]`
- API docs (local): `http://localhost:8000/docs`
- Dashboard (local): `http://localhost:3000`

---

## Theme

Pick the closest match from your hackathon list:

| If available | Choose |
|--------------|--------|
| AI / Machine Learning | ✅ Best fit |
| Retail / E-commerce / Consumer | ✅ Strong fit |
| Data Analytics / Business Intelligence | ✅ Strong fit |
| Computer Vision | ✅ Good fit |
| IoT / Smart Cities | Acceptable |

**Recommended:** **AI / Machine Learning** or **Retail / Data Analytics**

---

## Snapshots (what to upload)

Take **4–6 screenshots** (PNG/JPG, &lt;3MB each):

1. **Dashboard home** — KPI cards (visitors, conversion, queue) on dark UI  
2. **Funnel chart** — Entry → Zone → Billing → Purchase  
3. **Anomalies panel** — or “All systems nominal” state  
4. **API docs** — `http://localhost:8000/docs` showing endpoints  
5. **Health endpoint** — JSON from `/health` in browser or Postman  
6. **(Optional)** Terminal: `docker compose up` + successful seed

**How to capture:** Run stack → seed data → open http://localhost:3000 → macOS `Cmd+Shift+4` or Windows Snipping Tool.

---

## Video URL (optional but recommended)

Record a **2–3 minute** screen recording:

1. `docker compose up`  
2. `python3 scripts/seed_events.py http://localhost:8000`  
3. Dashboard updating metrics  
4. Quick tour of `/docs` and one API call  

Upload to **YouTube (unlisted)** or **Loom**, then paste URL.

Placeholder: `[YOUR_YOUTUBE_OR_LOOM_URL]`

---

## Presentation (optional)

If required, export 8–10 slides:

1. Problem — offline retail blind spot  
2. Architecture diagram (CCTV → Pipeline → API → Dashboard)  
3. Event schema  
4. Demo screenshot  
5. Tech choices (YOLOv8, FastAPI, event-sourced metrics)  
6. Results / metrics  
7. Scale & future work (40 stores)  
8. Team / thank you  

Save as PDF → upload. You can generate from `docs/DESIGN.md` + screenshots.

---

## Demo Link * (required)

Reviewers **cannot** open `localhost` on your machine. Use **one** of these:

### Option A — Public deploy (best)
Deploy API + frontend to Railway / Render / Fly.io and paste public URL.

### Option B — Video as demo (common for hackathons)
Use your **Video URL** as the primary demo; in Demo Link field write:

```
Local demo — see Repository + Instructions to Run. Live walkthrough: [YOUR_VIDEO_URL]
```

### Option C — Temporary tunnel (quick)
With stack running locally:

```bash
# Install ngrok, then:
ngrok http 3000
```

Paste the `https://xxxx.ngrok.io` URL (dashboard) and note API at `https://xxxx-api.ngrok.io` if you tunnel port 8000 too.

**Suggested Demo Link text if staying local:**

```
http://localhost:3000 (reviewer setup required — see Instructions to Run)
Supplementary video demo: [YOUR_VIDEO_URL]
```

---

## Repository URL * (required)

1. Create a **private** GitHub repo (or public if rules allow).  
2. Push the `store-intelligence` folder (not parent CCTV footage).  
3. Invite reviewer per challenge email.  
4. Paste: `https://github.com/[YOUR_USERNAME]/store-intelligence`

```bash
cd "/Users/apple/Downloads/CCTV Footage/store-intelligence"
git init
git add .
git commit -m "Store Intelligence Platform — Purplle Tech Challenge submission"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/store-intelligence.git
git push -u origin main
```

---

## Source Code * (required)

Create a zip **without** `.venv`, `node_modules`, or video files:

```bash
cd "/Users/apple/Downloads/CCTV Footage/store-intelligence"
./scripts/pack_submission.sh
```

Upload: `store-intelligence-submission.zip` from the parent folder.

---

## Instructions to Run * (required)

Paste the block below into the form.

---

### Prerequisites
- Docker Desktop installed and running  
- Git  
- Python 3.11+ (`python3 --version`) for seed script only  

### Steps (5 commands)

```bash
# 1. Clone the repository
git clone https://github.com/YOUR_USERNAME/store-intelligence.git
cd store-intelligence

# 2. Environment
cp .env.example .env

# 3. Start all services (Postgres, Redis, API, Dashboard)
docker compose up --build
```
Wait until API is healthy (~30–60 seconds).

```bash
# 4. In a NEW terminal — load sample events
cd store-intelligence
python3 scripts/seed_events.py http://localhost:8000

# 5. Verify
curl http://localhost:8000/health
curl http://localhost:8000/stores/STORE_BLR_002/metrics
```

### URLs
| Service | URL |
|---------|-----|
| Live dashboard | http://localhost:3000 |
| API documentation | http://localhost:8000/docs |
| Health check | http://localhost:8000/health |

### Optional — CV pipeline on CCTV clips
Place MP4 files in parent directory or set `FOOTAGE_DIR`. With API running:

```bash
./scripts/setup_local.sh    # once
source .venv/bin/activate
./pipeline/run.sh --demo    # replay sample events
# OR process video (requires GPU/time):
./pipeline/run.sh --max-frames 300
```

### Tests
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
PYTHONPATH=. pytest
```

### Documentation
- Architecture: `docs/DESIGN.md`  
- Technical decisions: `docs/CHOICES.md`  

### Troubleshooting
- **API exits on start:** `docker compose logs api` — ensure ports 5432/8000/3000 are free.  
- **Empty dashboard:** Run seed script (step 4).  
- **`python` not found on macOS:** Use `python3` everywhere.

---

## Checklist before Publish

- [ ] GitHub repo pushed and link added  
- [ ] Zip uploaded (`pack_submission.sh`)  
- [ ] 4+ screenshots uploaded  
- [ ] Instructions to Run pasted  
- [ ] Demo link or video URL filled  
- [ ] Theme selected  
- [ ] DESIGN.md & CHOICES.md reviewed (personalize 2–3 sentences)  
- [ ] No CCTV video files in repo or zip (challenge licence)
