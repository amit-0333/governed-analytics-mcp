# -- agent B: can only use the 3 MCP tools
import json
from mcp import Client

from agents.loop import ANSWER_RULES, run_agent
from server.mcp_app import build_server


async def ask_governed(chat, llm, question, session, today):
    system = f"You are a data analyst. Today is {today}. Use the metric tools.\n"
    system += "Call list_metrics first if you are unsure which metric to use.\n"
    system += ANSWER_RULES

    # -- connects to the MCP server inside this program, using the real protocol
    async with Client(build_server(session)) as client:
        listed = await client.list_tools()
        tools = []
        for tool in listed.tools:
            tools.append({"type": "function", "function": {
                "name": tool.name, "description": tool.description, "parameters": tool.input_schema}})

        async def call_tool(name, arguments):
            reply = await client.call_tool(name, arguments)
            text = "".join(part.text for part in reply.content if part.type == "text")
            if reply.is_error:
                return json.dumps({"error": text})
            return text

        return await run_agent(chat, llm, system, question, tools, call_tool)
