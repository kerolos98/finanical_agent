import unittest
from types import SimpleNamespace
from unittest.mock import patch

from agentgrid.orchestrator import Orchestrator

from app.agentgrid_assistant import (
    AGENTGRID_MODEL,
    AGENT_INSTRUCTIONS,
    FinanceAssistant,
)


def completion_response(content=None, tool_calls=None):
    message = SimpleNamespace(content=content, tool_calls=tool_calls)
    return SimpleNamespace(choices=[SimpleNamespace(message=message)])


class AgentGridAssistantTests(unittest.TestCase):
    def setUp(self):
        self.assistant = FinanceAssistant()

    def test_chat_uses_agentgrid_tools_and_does_not_force_analysis(self):
        with patch(
            "agentgrid.orchestrator.completion",
            return_value=completion_response("Hello!"),
        ) as completion:
            answer = self.assistant.answer("Hi, how are you?")

        self.assertEqual(answer, "Hello!")
        self.assertIsInstance(self.assistant.orchestrator, Orchestrator)
        call = completion.call_args.kwargs
        self.assertEqual(call["model"], AGENTGRID_MODEL)
        self.assertEqual(call["tool_choice"], "auto")
        self.assertIn(
            "do not start a full stock analysis",
            call["messages"][0]["content"].lower(),
        )
        self.assertEqual(call["api_base"], "http://127.0.0.1:8080/v1")
        self.assertIn("get_stock_price", {
            tool["function"]["name"] for tool in call["tools"]
        })

    def test_follow_up_context_is_included_in_agent_prompt(self):
        with patch(
            "agentgrid.orchestrator.completion",
            return_value=completion_response("Apple trades at $200."),
        ) as completion:
            self.assistant.answer(
                "What about its current price?",
                [
                    {"role": "user", "content": "Tell me about Apple"},
                    {"role": "assistant", "content": "Apple is a technology company."},
                ],
            )

        prompt = completion.call_args.kwargs["messages"][0]["content"]
        self.assertIn("User: Tell me about Apple", prompt)
        self.assertIn("Assistant: Apple is a technology company.", prompt)
        self.assertIn("What about its current price?", prompt)

    def test_agentgrid_executes_only_requested_finance_tool(self):
        tool_call = SimpleNamespace(
            id="call-1",
            function=SimpleNamespace(
                name="get_user_portfolio", arguments="{}"
            ),
        )
        responses = [
            completion_response(tool_calls=[tool_call]),
            completion_response("Your saved portfolio is available."),
        ]

        with patch(
            "agentgrid.orchestrator.completion", side_effect=responses
        ) as completion:
            answer = self.assistant.answer("What holdings are saved in my portfolio?")

        self.assertEqual(answer, "Your saved portfolio is available.")
        self.assertEqual(completion.call_count, 2)
        tool_names = {
            tool["function"]["name"]
            for tool in completion.call_args_list[0].kwargs["tools"]
        }
        self.assertIn("get_user_portfolio", tool_names)
        self.assertEqual(
            completion.call_args_list[1].kwargs["messages"][-1]["role"], "tool"
        )
