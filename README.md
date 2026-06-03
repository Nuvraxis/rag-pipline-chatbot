# Nuvraxis RAG Pipeline Chatbot

A small, illustrative RAG service: upload documents, have them chunked and
embedded into a vector store, then ask questions and get a streamed answer
grounded in those documents.

It's the example code from the Nuvraxis architecture article, so it's kept
simple on purpose. Don't treat it as a production drop-in.

## Stack

- **FastAPI** for the HTTP API (ingestion + streaming chat)
- **Azure Document Intelligence** for pulling text out of uploaded files
- **Azure OpenAI** for embeddings and chat completions
- **Azure Service Bus** as the queue between the API and the worker
- **Azure Blob Storage** for the uploaded files
- **Qdrant** as the vector store
- **PostgreSQL** for ingestion job records

## How it fits together

```
                 POST /api/v1/ingest
  client  ──────────────────────────►  API  ──►  Postgres (job row)
                                         │
                                         └──►  Service Bus (queue)
                                                     │
                                                     ▼
                                                  worker
                                          extract → chunk → embed
                                                     │
                                                     ▼
                                                  Qdrant

                 POST /api/v1/chat
  client  ◄────── SSE stream ──────────  API  ──►  Qdrant (retrieve)
                                              ──►  Azure OpenAI (generate)
```

Ingestion is async: the API just records the job and drops a message on the
queue, then returns `202`. A separate worker process consumes the queue and
does the slow work (text extraction, embedding, upserting to Qdrant). Chat is
synchronous and streams tokens back over Server-Sent Events.

## Project layout

```
app/
  config.py          # settings, read from env / .env
  state.py           # shared clients (Postgres, Qdrant, OpenAI) + connect/close
  schemas.py         # request models
  security.py        # API-key auth dependency
  main.py            # FastAPI app, lifespan, middleware, routers
  worker.py          # worker process entrypoint
  routers/
    health.py        # GET /health
    ingest.py        # POST /api/v1/ingest
    chat.py          # POST /api/v1/chat
  services/
    ingestion.py     # enqueue a job + process a document
    worker.py        # Service Bus consume loop
    rag.py           # retrieve + stream the answer
```

## Prerequisites

- Python 3.14+
- [uv](https://docs.astral.sh/uv/) for dependency management
- Running instances of Qdrant and Postgres (locally via Docker is easiest)
- Azure OpenAI, Document Intelligence, and Service Bus resources (or stub them
  while developing — the document processing already simulates extraction)

A quick way to get Qdrant locally:

```bash
docker run -p 6333:6333 qdrant/qdrant
```

## Setup

1. Install dependencies (creates the virtualenv too):

   ```bash
   uv sync
   ```

2. Create your local env file and fill in real values:

   ```bash
   cp .env.example .env
   ```

   Every key in `.env` maps to a field on `Settings` in `app/config.py`. Anything
   you leave out falls back to the placeholder default there, so you can run with
   a partial `.env` while you wire things up. `CORS_ORIGINS` is a JSON array.

## Running

The API and the worker are two separate processes.

API:

```bash
uv run fastapi run app/main.py
```

Worker (in another terminal):

```bash
uv run -m app.worker
```

Once the API is up, interactive docs are at `http://localhost:8000/docs`.

For autoreload while developing the API:

```bash
uv run fastapi dev app/main.py
```

## Using the API

All endpoints except `/health` require the `X-API-Key` header. The value is
whatever you set as `API_KEY` (defaults to `demo-secret-key`).

Health check:

```bash
curl http://localhost:8000/health
```

Upload a document for ingestion:

```bash
curl -X POST http://localhost:8000/api/v1/ingest \
  -H "X-API-Key: demo-secret-key" \
  -F "file=@./some-document.pdf"
```

You'll get back a `job_id`. The worker picks the job off the queue, processes
it, and upserts the chunks into Qdrant.

Ask a question (streams back over SSE):

```bash
curl -N -X POST http://localhost:8000/api/v1/chat \
  -H "X-API-Key: demo-secret-key" \
  -H "Content-Type: application/json" \
  -d '{"session_id": "abc", "question": "What is in the documents?"}'
```

The `-N` flag disables curl buffering so you see tokens as they arrive.

## Notes & shortcuts

This is example code, so a few things are deliberately simplified:

- The API uploads files to an Azure Blob Storage container (`BLOB_CONTAINER`),
  and the worker reads them back from there. The container is auto-created on
  startup, and blobs are deleted once a job finishes.
- Chunking is fixed-size character slicing. Use a real splitter for anything serious.
- Retrieval is dense-only. Add sparse vectors for proper hybrid search.
- Auth is a single shared API key. Swap in JWTs for real use.
- The `ingest_jobs` table is auto-created on startup (see `schema.sql`). A real
  project would use migrations instead.

## Support & commercial work

RAG Pipeline Chatbot is free under MIT — but if you'd rather hire someone to
customize, integrate, or build on top of it, [nuvraxis.com](https://nuvraxis.com)
offers commercial support, custom builds, and implementation services.

## License

MIT © nuvraxis. Use it, fork it, ship it — just keep the copyright notice.
