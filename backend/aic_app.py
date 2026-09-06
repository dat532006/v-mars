"""Standalone FastAPI app for the AIC operator UI.

Separate from ``backend/app.py`` on purpose. The generic app's lifespan calls
``init_database()`` and ``init_search_engine()``, which pull in SQLite, the W1
FAISS index and the OpenCLIP ViT-L/14 model — none of which the competition path
touches (the legacy ``backend/search`` stack and the AIC ``backend/aic`` stack
have no call path between them). Loading them on the contest machine would burn
RAM and startup time for a stack that contributes nothing to the score.

Consequences of the split, both deliberate:

* the generic ``/api/search`` behaviour is untouched — this file adds routes, it
  does not modify the existing app;
* running this app gives you the AIC engine **only**. There is no fallback to
  mock search: if a corpus or tower is missing, ``/api/aic/status`` says so and
  ``/api/aic/search`` returns a DEGRADED result naming the arm that failed.

Run:
    .venv/Scripts/python.exe -m uvicorn backend.aic_app:app --port 8010
"""

from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager

from backend.aic.deployment import bootstrap_deployment
from backend.aic.offline import install_offline_network_guard

# The deployment authority and dependency offline flags must exist before the
# route/service imports below can initialise any model library.
DEPLOYMENT_BOOTSTRAP = bootstrap_deployment()
install_offline_network_guard()

from fastapi import FastAPI  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402

from backend.api.aic_routes import get_service  # noqa: E402
from backend.api.aic_routes import router as aic_router  # noqa: E402
from backend.api.aic_workspace_routes import router as aic_workspace_router  # noqa: E402

#: Warm visual towers and OCR at startup unless explicitly disabled. Paying a
#: cold load during boot is right; paying it on the operator's first query is
#: not. Set AIC_WARMUP=0 for a fast start (tests, status checks).
WARMUP_ON_STARTUP = os.getenv("AIC_WARMUP", "1") not in ("0", "false", "False")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    log = logging.getLogger("aic")
    from backend.aic.corpus_health import official_corpus_health
    from backend.aic.preflight import contest_preflight

    corpus = official_corpus_health()
    log.info("%s", corpus["message"])
    if corpus["status"] != "READY":
        log.error("Official corpus health is invalid; see /api/aic/health")
    preflight = contest_preflight()
    log.info(
        "AIC CONTEST PREFLIGHT: ready=%s deployment=%s digest=%s",
        preflight["contest_ready"],
        preflight.get("deployment_id", ""),
        preflight.get("deployment_digest", "")[:12],
    )
    for check in preflight["checks"]:
        if check["status"] != "READY":
            log.warning("preflight %s: %s — %s", check["status"], check["name"], check["summary"])
    if WARMUP_ON_STARTUP and preflight["contest_ready"]:
        log.info("warming AIC resources (visual arms + OCR index) ...")
        errors = get_service().warmup()
        for name, message in errors.items():
            log.error("resource %s unavailable: %s", name, message)
        if not errors:
            log.info("all AIC resources hot")
    else:
        log.info("Warmup skipped (AIC_WARMUP disabled or contest preflight invalid)")
    yield


app = FastAPI(
    title="V-MARS AIC Operator API",
    description=(
        "Human-in-the-loop driver for the AIC 2026 prequal engine: three-arm "
        "retrieval, late RRF k=3, operator reranking, official ZIP export."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

_origins = os.getenv("AIC_CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in _origins.split(",") if o.strip()],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(aic_router, prefix="/api/aic")
# The Round Workspace: the persistent authority for review state. Mounted on the
# same prefix and the same process as retrieval, so a workspace search is the
# same `aic_search` call the stateless route makes rather than a second engine.
app.include_router(aic_workspace_router, prefix="/api/aic")
