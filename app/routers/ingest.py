import uuid

import structlog
from fastapi import APIRouter, BackgroundTasks, Depends, UploadFile

from ..security import require_api_key
from ..services.ingestion import enqueue_job
from ..state import state
from ..storage import save_upload

log = structlog.get_logger()

router = APIRouter(prefix="/api/v1", tags=["ingestion"])


@router.post("/ingest", status_code=202)
async def ingest_document(
    file: UploadFile,
    background_tasks: BackgroundTasks,
    _: str = Depends(require_api_key),
):
    """Accept an upload, record the job, and hand it off to the queue."""
    job_id = str(uuid.uuid4())
    content = await file.read()

    # stash the bytes in blob storage so the worker can pick them up
    await save_upload(job_id, content)
    log.info("ingest.received", job_id=job_id, filename=file.filename, size=len(content))

    await state.db.execute(
        "INSERT INTO ingest_jobs (id, filename, status) VALUES ($1, $2, 'queued')",
        job_id, file.filename,
    )

    # enqueue after we respond so the upload returns fast
    background_tasks.add_task(enqueue_job, job_id, file.filename)

    return {"job_id": job_id, "status": "queued"}
