import asyncio
import os
from typing import Callable, Optional

if __package__:
    from .client import MCPClient
else:
    from client import MCPClient


def run_query(
    query: str,
    audio_bytes: Optional[bytes] = None,
    transcriber: Optional[Callable[[bytes], str]] = None,
):
    if audio_bytes is not None:
        if transcriber is None:
            raise ValueError("An audio transcriber is required for audio input")
        query = transcriber(audio_bytes)

    if not query.strip():
        return query, "I couldn't transcribe that audio. Please try again."

    async def process():
        client = MCPClient()
        try:
            server_path = os.path.join(
                os.path.dirname(__file__), "server", "finance_server.py"
            )
            await client.connect_to_server(server_path)
            return await client.llama_process_query(query)
        finally:
            await client.cleanup()

    return query, asyncio.run(process())
