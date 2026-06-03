"""RAG query path: embed the question, pull matching chunks, stream an answer."""

import json
from typing import AsyncGenerator

import structlog

from ..config import settings
from ..state import state

log = structlog.get_logger()


async def rag_stream(question: str) -> AsyncGenerator[str, None]:
    try:
        q_embed = await state.openai.embeddings.create(model=settings.embed_model, input=[question])
        q_vector = q_embed.data[0].embedding

        # dense search only for now; add sparse vectors for proper hybrid
        hits = await state.qdrant.query_points(
            collection_name=settings.collection,
            query=q_vector,
            limit=5,
            with_payload=True,
        )
        context = "\n\n---\n\n".join(p.payload["text"] for p in hits.points if p.payload)

        if not context:
            yield "data: I couldn't find relevant information in the knowledge base.\n\n"
            return

        system_prompt = (
            "You are a helpful assistant. Answer ONLY using the context below. "
            "If the answer is not in the context, say so.\n\n"
            f"CONTEXT:\n{context}"
        )

        stream = await state.openai.chat.completions.create(
            model=settings.chat_model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": question},
            ],
            stream=True,
        )

        async for chunk in stream:
            delta = chunk.choices[0].delta.content if chunk.choices else None
            if delta:
                yield f"data: {json.dumps({'token': delta})}\n\n"

        yield "data: [DONE]\n\n"

    except Exception as exc:
        log.error("chat.error", error=str(exc))
        yield f"data: {json.dumps({'error': 'Something went wrong'})}\n\n"
