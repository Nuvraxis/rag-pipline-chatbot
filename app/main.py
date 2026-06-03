"""
Nuvraxis - simple RAG example
FastAPI + Qdrant + Azure Document Intelligence + Azure Service Bus

Illustrative code for the Nuvraxis architecture article. Kept simple on
purpose, so don't treat it as a production drop-in.

API:    fastapi run app/main.py
Worker: uv run -m app.worker
"""

from contextlib import asynccontextmanager
from pathlib import Path

import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from .config import settings
from .routers import chat, health, ingest
from .state import close, connect

log = structlog.get_logger()

STATIC_DIR = Path(__file__).parent / "static"


@asynccontextmanager
async def lifespan(app: FastAPI):
    await connect()
    log.info("app.started")
    yield
    await close()
    log.info("app.stopped")


app = FastAPI(title=settings.app_name, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,  # tighten this in prod
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(ingest.router)
app.include_router(chat.router)


@app.get("/", include_in_schema=False)
async def index():
    return FileResponse(STATIC_DIR / "chatbot.html")
