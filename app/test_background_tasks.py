import os
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from app.background_tasks import run_query


class FakeMCPClient:
    def __init__(self):
        self.connected_to = None
        self.query = None
        self.cleaned_up = False

    async def connect_to_server(self, path):
        self.connected_to = path

    async def llama_process_query(self, query):
        self.query = query
        return "Assistant response"

    async def cleanup(self):
        self.cleaned_up = True


class BackgroundTaskTests(unittest.TestCase):
    def test_query_runs_in_worker_and_closes_its_mcp_client(self):
        client = FakeMCPClient()
        with patch("app.background_tasks.MCPClient", return_value=client):
            with ThreadPoolExecutor(max_workers=1) as executor:
                future = executor.submit(run_query, "Check my portfolio")
                transcript, response = future.result(timeout=5)

        self.assertEqual(transcript, "Check my portfolio")
        self.assertEqual(response, "Assistant response")
        self.assertEqual(os.path.basename(client.connected_to), "finance_server.py")
        self.assertEqual(os.path.basename(os.path.dirname(client.connected_to)), "server")
        self.assertEqual(client.query, "Check my portfolio")
        self.assertTrue(client.cleaned_up)

    def test_audio_transcription_runs_as_part_of_background_task(self):
        client = FakeMCPClient()
        with patch("app.background_tasks.MCPClient", return_value=client):
            with ThreadPoolExecutor(max_workers=1) as executor:
                future = executor.submit(
                    run_query,
                    "",
                    b"audio data",
                    lambda audio: "transcribed request",
                )
                transcript, response = future.result(timeout=5)

        self.assertEqual(transcript, "transcribed request")
        self.assertEqual(response, "Assistant response")
        self.assertEqual(client.query, "transcribed request")

