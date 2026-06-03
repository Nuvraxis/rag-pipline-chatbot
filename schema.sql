-- Postgres schema for the RAG demo.
-- The app also creates this on startup (see app/state.py connect()), so running
-- it by hand is optional. A real project would manage this with migrations.

CREATE TABLE IF NOT EXISTS ingest_jobs (
    id         TEXT PRIMARY KEY,        -- job uuid
    filename   TEXT NOT NULL,
    status     TEXT NOT NULL,           -- queued | complete (and whatever else you add)
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
