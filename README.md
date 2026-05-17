# V-MARS

Vietnamese Multimedia AI Retrieval System for AI Challenge TP.HCM 2026.

V-MARS is designed as a competition-oriented multimedia retrieval assistant for Vietnamese queries over video, image, audio, and text data. The planned stack includes OpenCLIP/SigLIP visual retrieval, OCR, ASR, object metadata, hybrid retrieval, score fusion, a fast manual search UI, and optional agent mode.

## Current Stage

Phase 1 foundation:

- GitHub/repo structure
- Registration checklist
- 50 seed evaluation queries
- MVP target: text query -> top frame results

## Key Docs

- `docs/Guideline.md`
- `docs/Plan/PLAN-ai-challenge-research-p1.md`
- `docs/Plan/PLAN-ai-challenge-research-p2.md`
- `docs/Plan/PLAN-ai-challenge-research-p3.md`
- `docs/RoadMap/MasterRoadMap.md`
- `docs/Competition/registration_checklist.md`
- `review_plan/review_ver2.md`

## Local Setup

Copy `.env.example` to `.env` when running locally, then follow:

```powershell
docker-compose up --build
```

The backend/frontend implementation is planned in W1. See `docs/TaskBrief/Leader/phase1/w1.md`.

