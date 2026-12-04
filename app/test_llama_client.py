import asyncio
import requests
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from app.client import MCPClient
from app.llama_client import LlamaClient


class FakeSession:
    def __init__(self):
        self.prompt_calls = []

    async def list_tools(self):
        tool = SimpleNamespace(
            name="get_stock_price",
            description="Get a stock price",
            inputSchema={
                "type": "object",
                "properties": {"ticker": {"type": "string"}},
                "additionalProperties": False,
            },
        )
        return SimpleNamespace(tools=[tool])

    async def get_prompt(self, name, arguments=None):
        self.prompt_calls.append(name)
        return SimpleNamespace(
            messages=[SimpleNamespace(content=SimpleNamespace(text=name))]
        )

    async def read_resource(self, uri):
        return SimpleNamespace(contents=[SimpleNamespace(text=f"resource: {uri}")])

    async def call_tool(self, name, arguments):
        self.tool_call = (name, arguments)
        return SimpleNamespace(content=["tool result"])


def api_response(message):
    response = Mock()
    response.json.return_value = {"choices": [{"message": message}]}
    return response


class LlamaClientTests(unittest.TestCase):
    def test_stock_price_query_skips_unused_ticker_extraction(self):
        client = MCPClient()
        client.session = FakeSession()
        client.llama.chat = Mock(
            return_value={"choices": [{"message": {"content": "Price response"}}]}
        )

        answer = asyncio.run(
            client.llama_process_query("What is Apple's stock price?")
        )

        self.assertEqual(answer, "Price response")
        self.assertEqual(client.llama.chat.call_count, 1)
        self.assertNotIn("extract_ticker_prompt", client.session.prompt_calls)

    def test_chat_completions_execute_mcp_tool_and_continue(self):
        client = MCPClient()
        client.session = FakeSession()
        tool_message = {
            "role": "assistant",
            "tool_calls": [
                {
                    "id": "call-1",
                    "function": {
                        "name": "get_stock_price",
                        "arguments": '{"ticker":"AAPL"}',
                    },
                }
            ],
        }
        responses = [
            api_response(tool_message),
            api_response({"role": "assistant", "content": "AAPL is $100."}),
        ]

        with patch("app.llama_client.requests.post", side_effect=responses) as post:
            answer = asyncio.run(client.llama_process_query("portfolio overview"))

        self.assertEqual(answer, "AAPL is $100.")
        self.assertEqual(
            client.session.tool_call, ("get_stock_price", {"ticker": "AAPL"})
        )
        first_payload = post.call_args_list[0].kwargs["json"]
        second_payload = post.call_args_list[1].kwargs["json"]
        first_roles = [message["role"] for message in first_payload["messages"]]
        self.assertEqual(first_roles[:2], ["system", "user"])
        self.assertEqual(first_roles.count("system"), 1)
        self.assertIn("portfolio_analysis_prompt", first_payload["messages"][0]["content"])
        self.assertIn("User portfolio:", first_payload["messages"][0]["content"])
        self.assertIn("Investment rules:", first_payload["messages"][0]["content"])
        self.assertEqual(
            first_payload["tools"][0]["function"]["name"], "get_stock_price"
        )
        self.assertEqual(
            [message["role"] for message in second_payload["messages"]].count("system"),
            1,
        )
        self.assertEqual(second_payload["messages"][-1]["tool_call_id"], "call-1")

    def test_map_tool_removes_nested_additional_properties(self):
        tool = SimpleNamespace(
            name="portfolio_value",
            description="Calculate portfolio value",
            inputSchema={
                "type": "object",
                "properties": {
                    "portfolio": {
                        "anyOf": [
                            {
                                "type": "object",
                                "additionalProperties": {"type": "number"},
                            },
                            {"type": "array", "items": {"type": "object"}},
                        ]
                    }
                },
                "additionalProperties": False,
            },
        )

        mapped = LlamaClient.map_tool(tool)
        params = mapped["function"]["parameters"]

        self.assertNotIn("additionalProperties", params)
        self.assertNotIn(
            "additionalProperties",
            params["properties"]["portfolio"]["anyOf"][0],
        )
        self.assertEqual(len(params["properties"]["portfolio"]["anyOf"]), 2)

    def test_http_errors_include_llama_server_response(self):
        response = Mock()
        response.status_code = 400
        response.text = "invalid tool schema"
        response.raise_for_status.side_effect = requests.HTTPError(
            "400 Client Error"
        )

        with patch("app.llama_client.requests.post", return_value=response):
            with self.assertRaisesRegex(
                requests.HTTPError, "HTTP 400: invalid tool schema"
            ):
                LlamaClient().chat([{"role": "user", "content": "hello"}])
