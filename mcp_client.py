import json
import ollama
from fastmcp import Client as MCPClient
import asyncio
import sys
from dotenv import load_dotenv
import os

load_dotenv()

OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL")
MCP_SERVER_URL = os.environ.get("MCP_SERVER_URL")

async def load_mcp_tools():
    try:
        async with MCPClient(MCP_SERVER_URL) as mcp:
            tools_list = await mcp.list_tools()

            ollama_tools = []
            for tool in tools_list:
                ollama_tools.append({
                    "type": "function",
                    "function": {
                        "name": tool.name,
                        "description": tool.description,
                        "parameters": tool.inputSchema,
                    },
                })
            return ollama_tools
    except Exception as e:
        print(f"ERROR while connecting to MCP server: {e}")
        sys.exit(1)

async def execute_tool(tool_name: str, arguments: dict):
    """Call a tool on the MCP server with given arguments"""
    try:
        async with MCPClient(MCP_SERVER_URL) as mcp:
            result = await mcp.call_tool(tool_name, arguments)
            return result
    except Exception as e:
        print(f"ERROR executing tool: {e}")
        return {"error": str(e)}

async def main():
    print("Loading MCP tools...")
    tools = await load_mcp_tools()
    print(f"Loaded {len(tools)} tools:")
    print("##")
    for tool in tools:
        print(tool['function']['name'])
        print(tool['function']['description'])
        print(tool['function']['parameters']['properties'])
        print()

    print("##")

    user_msg = "Please greet Luiz Fernando and then add 280 + 6"
    print("User message:", user_msg)
    print()

    try:
        response = ollama.chat(
            model=OLLAMA_MODEL,
            messages = [{"role": "user", "content": user_msg}],
            tools = tools,
            stream = False,
        )
    except Exception as e:
        print(f"ERROR calling Ollama: {e}")
        sys.exit(1)

    print("##")
    print("The response of the ollama server regarding the user message is the following:")
    print(f"{response=}")
    print()

    if not response.get("message", {}).get("tool_calls"):
        print("No tools called!")
        print(response["message"]["content"])
        return
    
    print("##")
    print("The usage of tools was required:")
    print()

    messages = [
        {"role":"system","content":"You are a helpful agent. Considering the previous response and the response of each tool, format the user request. <IMPORTANT> make sure to keep the structure of the tools' responses."},
        {"role": "user", "content": user_msg},
        response["message"]
    ]

    for tool_call in response['message']['tool_calls']:
        tool_name = tool_call["function"]["name"]
        args = tool_call["function"]["arguments"]

        if isinstance(args, str):
            args = json.loads(args)

        print(f"Tool requested: {tool_name}")
        print(f"Arguments: {args}")

        tool_result = await execute_tool(tool_name, args)
        print(f"Tool result: {tool_result}")

        messages.append({
            "role": "tool",
            "content" : json.dumps(tool_result) if isinstance(tool_result, dict) else str(tool_result)
        })

        print()

    print("##")
    print(f"{messages=}")
    print()

    final = ollama.chat(
        model=OLLAMA_MODEL,
        messages=messages
    )

    print("Final AI response:")
    print(final["message"]["content"])

if __name__ == "__main__":
    asyncio.run(main())