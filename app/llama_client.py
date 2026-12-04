import os

import requests


LLAMA_API_URL = os.getenv(
    "LLAMA_API_URL", "http://127.0.0.1:8080/v1/chat/completions"
)
LLAMA_MODEL = os.getenv("LLAMA_MODEL", "ternary-bonsai-ptq1")


class LlamaClient:
    def __init__(self, api_url=LLAMA_API_URL, model=LLAMA_MODEL):
        self.api_url = api_url
        self.model = model

    def chat(self, messages, tools=None, **options):
        payload = {
            "model": self.model,
            "messages": messages,
            "chat_template_kwargs": {"enable_thinking": False},
            **options,
        }
        if tools is not None:
            payload["tools"] = tools

        response = requests.post(self.api_url, json=payload, timeout=600)
        response.raise_for_status()
        return response.json()

    @staticmethod
    def map_tool(mcp_tool):
        schema = mcp_tool.inputSchema.copy()
        schema.pop("additionalProperties", None)
        return {
            "type": "function",
            "function": {
                "name": mcp_tool.name,
                "description": mcp_tool.description,
                "parameters": schema,
            },
        }
