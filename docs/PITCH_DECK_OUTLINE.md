# Pitch Deck Outline (export to PDF for Presentation upload)

## Slide 1 — Title
**Apex Store Intelligence**  
Real-time offline retail analytics from CCTV  
Tripti Kashyap / Team 3

## Slide 2 — Problem
- Online: every session tracked  
- Stores: cameras + POS, no visitor→purchase link  
- Apex Retail needs **conversion rate** and **operational alerts**

## Slide 3 — Solution
Diagram: CCTV → YOLOv8 Pipeline → Events → FastAPI → Dashboard

## Slide 4 — North Star
Conversion Rate = Purchasers ÷ Unique Visitors  
POS correlation via 5-minute billing window

## Slide 5 — Detection
- YOLOv8n + tracking  
- Entry/exit, zones, queue, staff, re-entry  
- Structured events, confidence preserved

## Slide 6 — Intelligence API
- Ingest (idempotent)  
- Metrics, funnel, heatmap, anomalies  
- Docker + PostgreSQL + Redis SSE

## Slide 7 — Dashboard
Screenshot: command center UI  
Live KPIs, funnel, anomalies

## Slide 8 — Engineering quality
- >70% test coverage  
- Structured logging, health endpoint  
- DESIGN.md + CHOICES.md

## Slide 9 — Demo
QR or link to video / repo

## Slide 10 — Thank you
Questions?
