"""Document ingestion: push uploads onto the queue, then process them.

The processing step (extract, chunk, embed, upsert) is what the worker calls
once it picks a message off Service Bus.
"""

import json
import uuid

import structlog
from azure.ai.documentintelligence.aio import DocumentIntelligenceClient
from azure.ai.documentintelligence.models import AnalyzeDocumentRequest
from azure.core.credentials import AzureKeyCredential
from azure.servicebus import ServiceBusMessage
from azure.servicebus.aio import ServiceBusClient
from qdrant_client.models import PointStruct

from ..config import settings
from ..state import state
from ..storage import delete_upload, load_upload

log = structlog.get_logger()


async def enqueue_job(job_id, filename):
    """Publish a message to Service Bus for the worker to pick up."""
    async with ServiceBusClient.from_connection_string(settings.service_bus_conn) as client:
        async with client.get_queue_sender(settings.queue_name) as sender:
            msg = ServiceBusMessage(
                body=json.dumps({"job_id": job_id, "filename": filename}),
                message_id=job_id,
                content_type="application/json",
            )
            await sender.send_messages(msg)
    log.info("ingest.enqueued", job_id=job_id)


async def process_document(job_id, filename):
    content = await load_upload(job_id)

    # pull text out of the document with Azure Document Intelligence
    async with DocumentIntelligenceClient(
        settings.azure_doc_endpoint, AzureKeyCredential(settings.azure_doc_key)
    ) as di:
        poller = await di.begin_analyze_document(
            "prebuilt-read", AnalyzeDocumentRequest(bytes_source=content)
        )
        result = await poller.result()
    pages_text = result.content or ""

    # naive fixed-size chunking; swap in a real splitter for anything serious
    chunks = [pages_text[i:i + 500] for i in range(0, len(pages_text), 500)]
    if not chunks:
        log.warning("worker.empty_document", job_id=job_id)
        await delete_upload(job_id)
        return

    # one batch embedding call for all the chunks
    embed_resp = await state.openai.embeddings.create(model=settings.embed_model, input=chunks)
    vectors = [item.embedding for item in embed_resp.data]

    points = [
        PointStruct(
            id=str(uuid.uuid4()),
            vector=vec,
            payload={"job_id": job_id, "filename": filename, "chunk_index": i, "text": chunk},
        )
        for i, (chunk, vec) in enumerate(zip(chunks, vectors))
    ]
    await state.qdrant.upsert(collection_name=settings.collection, points=points)

    await state.db.execute("UPDATE ingest_jobs SET status='complete' WHERE id=$1", job_id)
    await delete_upload(job_id)
    log.info("worker.chunked", job_id=job_id, chunks=len(chunks), chars=len(pages_text))
