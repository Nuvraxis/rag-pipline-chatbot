"""Upload storage backed by Azure Blob Storage.

The API writes the uploaded bytes here under the job id; the worker (a separate
process) reads them back. Both share the BlobServiceClient held in state.
"""

from azure.core.exceptions import ResourceNotFoundError

from .config import settings
from .state import state


def _blob(job_id: str):
    return state.blob.get_blob_client(settings.blob_container, job_id)


async def save_upload(job_id: str, content: bytes) -> None:
    await _blob(job_id).upload_blob(content, overwrite=True)


async def load_upload(job_id: str) -> bytes:
    stream = await _blob(job_id).download_blob()
    return await stream.readall()


async def delete_upload(job_id: str) -> None:
    try:
        await _blob(job_id).delete_blob()
    except ResourceNotFoundError:
        pass
