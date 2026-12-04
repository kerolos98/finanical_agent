import asyncio
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from app.client import MCPClient


class FakeSession:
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
        return SimpleNamespace(
            messages=[SimpleNamespace(content=SimpleNamespace(text=name))]
        )

    async def read_resource(self, uri):
        return SimpleNamespace(contents=[SimpleNamespace(text=f"resource: {uri}")])

    async def call_tool(self, name, arguments):
        self.tool_call = (name, arguments)
        return SimpleNamespace(content=["tool result"])


def api_response(message):
    response = unittest.mock.Mock()
    response.json.return_value = {"choices": [{"message": message}]}
    return response


class LlamaClientTests(unittest.TestCase):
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
        self.assertEqual(
            first_payload["tools"][0]["function"]["name"], "get_stock_price"
        )
        self.assertEqual(second_payload["messages"][-1]["tool_call_id"], "call-1")
