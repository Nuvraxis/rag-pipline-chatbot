"""Worker entrypoint. Run with: uv run -m app.worker"""

import asyncio

from .services.worker import run_worker
from .state import close, connect


async def main():
    await connect()
    try:
        await run_worker()
    finally:
        await close()


if __name__ == "__main__":
    asyncio.run(main())
