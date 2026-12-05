import unittest
from concurrent.futures import Future
from unittest.mock import patch

from app.background_tasks import run_query


class FakeAgentGridAssistant:
    def __init__(self, response="Assistant response"):
        self.response = response
        self.query = None
        self.history = None

    def answer(self, query, history=None):
        self.query = query
        self.history = history
        return self.response


class BackgroundTaskTests(unittest.TestCase):
    def setUp(self):
        from app import background_tasks

        background_tasks._assistant = None

    def test_query_uses_agentgrid_assistant(self):
        client = FakeAgentGridAssistant()
        with patch(
            "app.background_tasks.FinanceAssistant", return_value=client
        ):
            transcript = run_query("Check my portfolio")

        self.assertEqual(transcript, "Assistant response")
        self.assertEqual(client.query, "Check my portfolio")

    def test_chat_history_is_passed_to_agentgrid(self):
        client = FakeAgentGridAssistant()
        history = [{"role": "user", "content": "Hi"}]
        with patch(
            "app.background_tasks.FinanceAssistant", return_value=client
        ):
            run_query("Follow up", history)

        self.assertEqual(client.history, history)

    def test_queued_requests_add_prior_turns_to_chat_history(self):
        client = FakeAgentGridAssistant()
        previous = Future()
        previous.set_result("AAPL is trading at $200.")
        history = [{"role": "user", "content": "Hello"}]
        prior_tasks = [
            {"label": "What is Apple's price?", "future": previous}
        ]

        with patch(
            "app.background_tasks.FinanceAssistant", return_value=client
        ):
            run_query("Is that high?", history, prior_tasks)

        self.assertEqual(
            client.history,
            [
                {"role": "user", "content": "Hello"},
                {"role": "user", "content": "What is Apple's price?"},
                {"role": "assistant", "content": "AAPL is trading at $200."},
            ],
        )

    def test_empty_query_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "must not be empty"):
            run_query("  ")

