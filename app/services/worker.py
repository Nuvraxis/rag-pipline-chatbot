"""Ingestion worker. Pulls jobs off Service Bus and processes them.

Runs as its own process (see app/worker.py). Failed messages get abandoned so
Service Bus retries them and eventually dead-letters the poison ones.
"""

import json

import structlog
from azure.servicebus.aio import ServiceBusClient

from ..config import settings
from .ingestion import process_document

log = structlog.get_logger()


async def run_worker():
    async with ServiceBusClient.from_connection_string(settings.service_bus_conn) as sb_client:
        async with sb_client.get_queue_receiver(settings.queue_name) as receiver:
            log.info("worker.listening", queue=settings.queue_name)
            # keep polling; receive_messages returns [] when the queue is idle
            while True:
                msgs = await receiver.receive_messages(max_message_count=10, max_wait_time=5)
                for msg in msgs:
                    payload = json.loads(str(msg))
                    job_id = payload["job_id"]
                    try:
                        await process_document(job_id, payload["filename"])
                        await receiver.complete_message(msg)
                        log.info("worker.completed", job_id=job_id)
                    except Exception as exc:
                        log.error("worker.failed", job_id=job_id, error=str(exc))
                        await receiver.abandon_message(msg)
