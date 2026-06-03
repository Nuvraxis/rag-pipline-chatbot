"""API-key auth. Fine for a demo; use real JWTs in production."""

from fastapi import HTTPException, Security
from fastapi.security import APIKeyHeader

from .config import settings

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


async def require_api_key(key: str = Security(api_key_header)) -> str:
    if key != settings.api_key:
        raise HTTPException(status_code=401, detail="Invalid API key")
    return key
