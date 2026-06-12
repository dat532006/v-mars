"""V-MARS FastAPI application entry point."""

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.api.routes import router
from backend.config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: startup and shutdown events."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    # Init database schema
    from backend.database.connection import init_database

    init_database()

    # Init search engine (auto-detect mock vs real)
    from backend.search.provider import init_search_engine

    init_search_engine()

    yield
    # Shutdown: cleanup resources


app = FastAPI(
    title="V-MARS API",
    description="Vietnamese Multimedia AI Retrieval System — AI Challenge HCMC 2026",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS middleware
origins = [o.strip() for o in settings.cors_origins.split(",")]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static file mounts for thumbnails, frames and video preview (W4 LD-P2-1)
_static_dirs = {
    "thumbnails": settings.thumbnail_dir,
    "frames": settings.frame_dir,
    "videos": settings.video_dir,
}
for mount_name, dir_path in _static_dirs.items():
    path = Path(dir_path)
    path.mkdir(parents=True, exist_ok=True)
    app.mount(f"/{mount_name}", StaticFiles(directory=str(path)), name=mount_name)

# API routes
app.include_router(router, prefix="/api")
