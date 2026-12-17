from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import models  # noqa: F401  (register tables)
from .config import settings
from .db import Base, engine, ensure_columns
from .live import BroadcastChangesMiddleware
from .live import router as live_router
from .routers import tournaments
from .spa import mount_frontend


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(engine)
    ensure_columns(engine)
    yield


app = FastAPI(title="Kaindorf Games – Smash Turnier", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.cors_origins.split(",") if o.strip()],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(BroadcastChangesMiddleware)
app.include_router(tournaments.router)
app.include_router(live_router)


@app.get("/api/health")
def health() -> dict:
    return {"ok": True}


if settings.frontend_dir:
    mount_frontend(app, settings.frontend_dir)
