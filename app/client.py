import asyncio
from typing import Optional
from contextlib import AsyncExitStack

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from google import genai

from dotenv import load_dotenv
import os
import sys

load_dotenv()  # load environment variables from .env

if __package__:
    from .agentgrid_assistant import FinanceAssistant
else:
    from agentgrid_assistant import FinanceAssistant


class MCPClient:
    def __init__(self):
        # Initialize session and client objects
        self.session: Optional[ClientSession] = None
        self.exit_stack = AsyncExitStack()
        self.agentgrid = None
        self.gemini = genai.Client(api_key=os.getenv("GEMINI_KEY")) if os.getenv("GEMINI_KEY") else None

    async def connect_to_server(self, server_script_path: str):
        is_python = server_script_path.endswith(".py")
        is_js = server_script_path.endswith(".js")
    
        if not (is_python or is_js):
            raise ValueError("Server script must be a .py or .js file")
    
        command = sys.executable if is_python else "node"
    
        server_params = StdioServerParameters(
            command=command, args=[server_script_path], env=None
        )
    
        # FIX: We enter the transport first
        # This keeps the stdio_client alive across the session
        self.transport = stdio_client(server_params)
        self.stdio, self.write = await self.exit_stack.enter_async_context(self.transport)
    
        # FIX: Initialize the session within the same stack
        self.session = ClientSession(self.stdio, self.write)
        await self.exit_stack.enter_async_context(self.session)
    
        await self.session.initialize()
    
        response = await self.session.list_tools()
        print("\nConnected to server with tools:", [tool.name for tool in response.tools])

    async def agentgrid_process_query(self, query: str) -> str:
        """Process a query with AgentGrid's tool-selecting finance agent."""
        if self.agentgrid is None:
            self.agentgrid = FinanceAssistant()
        return self.agentgrid.answer(query)

    async def process_query(self, query: str) -> str:
        """Process a query using Gemini and MCP tools"""

        # 1. Fetch and map MCP tools to Gemini Function Declarations
        mcp_tools_resp = await self.session.list_tools()
        gemini_tools = [map_mcp_to_gemini(tool) for tool in mcp_tools_resp.tools]

        # 2. Start a Chat Session (This manages conversation state/history automatically)

        chat = self.gemini.chats.create(
            model="gemini-2.5-flash-lite",
            config={"tools": [{"function_declarations": gemini_tools}]},
        )

        final_output_parts = []

        # 3. Initial request
        response = chat.send_message(query)

        # 4. Enter the tool-handling loop
        while True:
            # We look at the actual Parts of the response
            # Gemini 3 might include 'text', 'thought', and 'function_call' parts
            parts = response.candidates[0].content.parts

            # Find all function calls in this turn
            function_calls = [p.function_call for p in parts if p.function_call]

            if not function_calls:
                # If no more calls, we are done
                final_output_parts.append(response.text)
                break

            # 5. Process all calls found in the current turn
            tool_responses = []
            for call in function_calls:
                tool_name = call.name
                tool_args = call.args

                # Execute the tool via MCP
                # Note: result.content from MCP is often a list of content blocks
                result = await self.session.call_tool(tool_name, tool_args)

                # Gemini 3 is strict: the response must be a map
                # We wrap the MCP result in a 'content' key
                tool_responses.append(
                    {
                        "function_response": {
                            "name": tool_name,
                            "response": {"content": result.content},
                        }
                    }
                )

            # 6. Send the responses back to the chat session
            # The 'chat' object handles the 'thought_signature' under the hood
            # as long as we are responding to the *immediate* previous turn.
            try:
                response = chat.send_message(tool_responses)
            except Exception as e:
                # If you still get the signature error, it means the session
                # state was desynced. We log it here.
                print(f"Error sending tool results: {e}")
                raise

        return "\n".join(final_output_parts)

    async def chat_loop(self):
        """Run an interactive chat loop"""
        print("\nMCP Client Started!")
        print("Type your queries or 'quit' to exit.")

        while True:
            try:
                query = input("\nQuery: ").strip()

                if query.lower() == "quit":
                    break

                response = await self.agentgrid_process_query(query)
                print("\n" + response)

            except Exception as e:
                print(f"\nError: {str(e)}")

    async def cleanup(self):
        """Safe cleanup to prevent AnyIO RuntimeError"""
        try:
            # Close the stack in LIFO order
            await self.exit_stack.aclose()
        except RuntimeError as e:
            if "cancel scope" in str(e):
                # This suppresses the noisy AnyIO error during forced shutdown
                pass
            else:
                raise e


async def main():
    agent_client = MCPClient()
    try:
        await agent_client.chat_loop()
    finally:
        await agent_client.cleanup()


def map_mcp_to_gemini(mcp_tool):
    """
    Cleans MCP tool schema for Gemini/Pydantic compatibility.
    """
    # Deep copy or dictionary comprehension to avoid mutating original
    schema = mcp_tool.inputSchema.copy()

    # 1. Remove 'additionalProperties' which causes the 'extra_forbidden' error
    if "additionalProperties" in schema:
        del schema["additionalProperties"]

    # Recursively remove it from nested objects if necessary
    if "properties" in schema:
        for prop in schema["properties"].values():
            if isinstance(prop, dict) and "additionalProperties" in prop:
                del prop["additionalProperties"]

    return {
        "name": mcp_tool.name,
        "description": mcp_tool.description,
        "parameters": schema,
    }


if __name__ == "__main__":
    import sys

    asyncio.run(main())
