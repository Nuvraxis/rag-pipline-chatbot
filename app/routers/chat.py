from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from ..schemas import ChatRequest
from ..security import require_api_key
from ..services.rag import rag_stream

router = APIRouter(prefix="/api/v1", tags=["chat"])


@router.post("/chat")
async def chat(req: ChatRequest, _: str = Depends(require_api_key)):
    """Embed the question, retrieve from Qdrant, and stream the answer over SSE."""
    return StreamingResponse(rag_stream(req.question), media_type="text/event-stream")
