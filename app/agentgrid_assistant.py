import os

from agentgrid import Orchestrator

if __package__:
    from . import agentgrid_tools
else:
    import agentgrid_tools


AGENT_NAME = "finance_assistant"
AGENTGRID_MODEL = os.getenv(
    "AGENTGRID_MODEL",
    f"openai/{os.getenv('LLAMA_MODEL', 'ternary-bonsai-2-2b-pq2')}",
)
LLAMA_API_BASE = os.getenv("LLAMA_API_BASE", "http://127.0.0.1:8080/v1")
LLAMA_API_KEY = os.getenv("LLAMA_API_KEY", "local-model")
MAX_STEPS = 6
MAX_TOOL_CALLS = 12

AGENT_INSTRUCTIONS = """You are the financial assistant in a conversational chat.
Answer the user's current request; do not start a full stock analysis merely
because the user mentions a stock, asks a casual question, or uses the word
"analysis". Use a financial tool only when the request needs current market
data, a calculation, or a portfolio lookup. Choose only the tools and metrics
needed for the request. If the user explicitly asks for a comprehensive stock
analysis, gather relevant evidence with the available tools and explain any
missing data. For general conversation, answer directly without calling tools.
Use prior chat turns to understand follow-up questions. Be clear about uncertainty,
never invent financial figures, and present findings as informational rather
than personalized investment advice."""


class FinanceAssistant:
    def __init__(self):
        self.orchestrator = Orchestrator({"tools_modules": [agentgrid_tools]})
        self.orchestrator.load_modules()
        self.orchestrator.add_agent(
            AGENT_NAME,
            model=AGENTGRID_MODEL,
            allowed_tools=(
                "get_stock_price",
                "get_stocks_prices",
                "get_fundamentals",
                "moving_averages",
                "rsi_indicator",
                "valuation_summary",
                "portfolio_value",
                "get_dividend_income_summary",
                "get_user_portfolio",
                "get_investing_rules",
            ),
        )

    def answer(self, query: str, history=None) -> str:
        conversation = []
        for message in (history or [])[-12:]:
            role = message.get("role")
            content = message.get("content")
            if role in {"user", "assistant"} and content:
                speaker = "User" if role == "user" else "Assistant"
                conversation.append(f"{speaker}: {content}")

        conversation_text = "\n".join(conversation) or "(none)"
        prompt = (
            f"{AGENT_INSTRUCTIONS}\n\n"
            f"Recent conversation:\n{conversation_text}\n\n"
            f"Current user request:\n{query}"
        )
        response = self.orchestrator.run_agent(
            AGENT_NAME,
            prompt,
            api_base=LLAMA_API_BASE,
            api_key=LLAMA_API_KEY,
            max_steps=MAX_STEPS,
            max_tool_calls=MAX_TOOL_CALLS,
        )
        return response.choices[0].message.content or ""
