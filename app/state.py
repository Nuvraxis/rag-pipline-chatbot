"""Shared service clients (Postgres pool, Qdrant, Azure OpenAI).

The API lifespan and the worker process both call connect()/close(), so the
connection setup only lives in one place.
"""

import asyncpg
import structlog
from azure.storage.blob.aio import BlobServiceClient
from openai import AsyncAzureOpenAI
from qdrant_client import AsyncQdrantClient
from qdrant_client.models import Distance, VectorParams

from .config import settings

log = structlog.get_logger()


class AppState:
    db: asyncpg.Pool
    qdrant: AsyncQdrantClient
    openai: AsyncAzureOpenAI
    blob: BlobServiceClient


state = AppState()


async def connect():
    state.db = await asyncpg.create_pool(settings.postgres_dsn, min_size=2, max_size=10)
    # demo convenience: make sure the jobs table is there. real apps use migrations.
    await state.db.execute(
        """
        CREATE TABLE IF NOT EXISTS ingest_jobs (
            id         TEXT PRIMARY KEY,
            filename   TEXT NOT NULL,
            status     TEXT NOT NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now()
        )
        """
    )

    state.qdrant = AsyncQdrantClient(url=settings.qdrant_url)
    state.openai = AsyncAzureOpenAI(
        azure_endpoint=settings.azure_openai_url,
        api_key=settings.azure_openai_key,
        api_version=settings.azure_openai_api_version,
    )

    # create the collection on first boot if it isn't there yet
    collections = await state.qdrant.get_collections()
    if settings.collection not in [c.name for c in collections.collections]:
        await state.qdrant.create_collection(
            settings.collection,
            vectors_config=VectorParams(size=settings.vector_dim, distance=Distance.COSINE),
        )

    state.blob = BlobServiceClient.from_connection_string(settings.blob_conn)
    container = state.blob.get_container_client(settings.blob_container)
    if not await container.exists():
        await container.create_container()

    log.info("state.connected")


async def close():
    await state.db.close()
    await state.qdrant.close()
    await state.blob.close()
    log.info("state.closed")
