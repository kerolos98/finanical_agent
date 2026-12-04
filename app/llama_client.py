import os

import requests


LLAMA_API_URL = os.getenv(
    "LLAMA_API_URL", "http://127.0.0.1:8080/v1/chat/completions"
)
LLAMA_MODEL = os.getenv("LLAMA_MODEL", "ternary-bonsai-2-2b-pq2")
LLAMA_MAX_TOKENS = int(os.getenv("LLAMA_MAX_TOKENS", "1536"))


class LlamaClient:
    def __init__(
        self, api_url=LLAMA_API_URL, model=LLAMA_MODEL, max_tokens=LLAMA_MAX_TOKENS
    ):
        self.api_url = api_url
        self.model = model
        self.max_tokens = max_tokens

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
        try:
            response.raise_for_status()
        except requests.HTTPError as error:
            detail = response.text[:2000]
            raise requests.HTTPError(
                f"llama.cpp API returned HTTP {response.status_code}: {detail}",
                response=response,
            ) from error
        return response.json()

    @staticmethod
    def map_tool(mcp_tool):
        schema = _clean_schema(mcp_tool.inputSchema)
        return {
            "type": "function",
            "function": {
                "name": mcp_tool.name,
                "description": mcp_tool.description,
                "parameters": schema,
            },
        }


def _clean_schema(value):
    if isinstance(value, dict):
        return {
            key: _clean_schema(item)
            for key, item in value.items()
            if key != "additionalProperties"
        }
    if isinstance(value, list):
        return [_clean_schema(item) for item in value]
    return value
