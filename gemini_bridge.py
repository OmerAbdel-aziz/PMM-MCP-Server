"""
Gemini MCP Bridge — Translates between Google Gemini's function-calling API
and a remote MCP server.

Usage:
    # CLI — one-shot query
    python gemini_bridge.py --mcp-url https://mcp.yourdomain.com/mcp \
        --prompt "List all projects"

    # As a module
    from gemini_bridge import GeminiMCPBridge
    bridge = GeminiMCPBridge(mcp_url="https://mcp.yourdomain.com/mcp")
    bridge.chat("List all projects")
"""

import argparse
import json
import os
import sys
from typing import Any

import httpx
import google.genai as genai


class MCPClientError(Exception):
    pass


class MCPClient:
    """Minimal Streamable HTTP MCP client that can list tools and call them."""

    def __init__(self, base_url: str, timeout: float = 30.0):
        self.base_url = base_url.rstrip("/")
        self.session_url: str | None = None
        self._client = httpx.Client(timeout=timeout)

    def initialize(self) -> dict:
        payload = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2025-03-26",
                "capabilities": {},
                "clientInfo": {"name": "gemini-bridge", "version": "0.1.0"},
            },
        }
        resp = self._client.post(self.base_url, json=payload)
        if resp.status_code != 200:
            raise MCPClientError(f"MCP initialize failed: {resp.status_code} {resp.text}")
        return resp.json()

    def list_tools(self) -> list[dict]:
        payload = {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/list",
            "params": {},
        }
        resp = self._client.post(self.base_url, json=payload)
        if resp.status_code != 200:
            raise MCPClientError(f"MCP tools/list failed: {resp.status_code} {resp.text}")
        data = resp.json()
        if "result" in data:
            return data["result"].get("tools", [])
        return []

    def call_tool(self, tool_name: str, arguments: dict) -> Any:
        payload = {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {"name": tool_name, "arguments": arguments},
        }
        resp = self._client.post(self.base_url, json=payload)
        if resp.status_code != 200:
            raise MCPClientError(f"MCP tools/call failed: {resp.status_code} {resp.text}")
        data = resp.json()
        if "result" in data:
            content = data["result"].get("content", [])
            text_parts = [
                c["text"] for c in content if c.get("type") == "text"
            ]
            return "\n".join(text_parts) if text_parts else json.dumps(data["result"])
        if "error" in data:
            raise MCPClientError(f"MCP error: {data['error']}")
        return data

    def close(self):
        self._client.close()


def mcp_schema_to_gemini_param(schema: dict) -> dict:
    """Convert a JSON Schema object to a Gemini FunctionDeclaration parameter schema."""
    gemini: dict[str, Any] = {}

    schema_type = schema.get("type", "object")

    if schema_type == "object":
        gemini["type"] = "OBJECT"
        properties = schema.get("properties", {})
        if properties:
            gemini["properties"] = {
                k: mcp_schema_to_gemini_param(v) for k, v in properties.items()
            }
        required = schema.get("required", [])
        if required:
            gemini["required"] = required
        return gemini

    type_map = {
        "string": "STRING",
        "integer": "INTEGER",
        "number": "NUMBER",
        "boolean": "BOOLEAN",
        "array": "ARRAY",
    }
    gemini["type"] = type_map.get(schema_type, "STRING")

    if gemini["type"] == "ARRAY" and "items" in schema:
        gemini["items"] = mcp_schema_to_gemini_param(schema["items"])

    if "description" in schema:
        gemini["description"] = schema["description"]

    if "enum" in schema:
        gemini["enum"] = schema["enum"]

    return gemini


def mcp_tools_to_gemini_declarations(mcp_tools: list[dict]) -> list[dict]:
    """Convert MCP tool definitions to Gemini FunctionDeclaration dicts."""
    declarations = []
    for tool in mcp_tools:
        decl: dict[str, Any] = {
            "name": tool["name"],
            "description": tool.get("description", ""),
        }

        input_schema = tool.get("inputSchema", {})
        if input_schema:
            decl["parameters"] = mcp_schema_to_gemini_param(input_schema)
        else:
            decl["parameters"] = {"type": "OBJECT", "properties": {}}

        declarations.append(decl)
    return declarations


class GeminiMCPBridge:
    """Orchestrates conversations between Gemini and the MCP server."""

    def __init__(
        self,
        mcp_url: str,
        gemini_api_key: str | None = None,
        model: str = "gemini-2.5-flash",
    ):
        self.mcp = MCPClient(mcp_url)
        self.gemini_api_key = gemini_api_key or os.environ.get("GEMINI_API_KEY")
        if not self.gemini_api_key:
            raise ValueError("GEMINI_API_KEY env var or gemini_api_key argument required")

        self.model = model
        self.client = genai.Client(api_key=self.gemini_api_key)
        self._tools_cache: list[dict] | None = None

    def _get_mcp_tools(self) -> list[dict]:
        if self._tools_cache is None:
            self.mcp.initialize()
            self._tools_cache = self.mcp.list_tools()
        return self._tools_cache

    def _build_gemini_tools(self) -> list:
        mcp_tools = self._get_mcp_tools()
        declarations = mcp_tools_to_gemini_declarations(mcp_tools)
        return [genai.types.FunctionDeclaration(**d) for d in declarations]

    def chat(self, prompt: str, max_iterations: int = 10) -> str:
        mcp_tools = self._get_mcp_tools()
        tool_map = {t["name"]: t for t in mcp_tools}

        gemini_tools = [genai.types.FunctionDeclaration(**d)
                        for d in mcp_tools_to_gemini_declarations(mcp_tools)]
        config = genai.types.GenerateContentConfig(
            tools=[genai.types.Tool(function_declarations=gemini_tools)],
        )

        chat = self.client.chats.create(model=self.model, config=config)
        response = chat.send_message(prompt)

        for _ in range(max_iterations):
            parts = response.candidates[0].content.parts
            function_calls = [p for p in parts if p.function_call]

            if not function_calls:
                text_parts = [p.text for p in parts if hasattr(p, "text") and p.text]
                return "\n".join(text_parts) if text_parts else str(response.text)

            function_responses = []
            for fc in function_calls:
                tool_name = fc.function_call.name
                arguments = dict(fc.function_call.args) if fc.function_call.args else {}

                try:
                    result = self.mcp.call_tool(tool_name, arguments)
                    function_responses.append(
                        genai.types.Part.from_function_response(
                            name=tool_name,
                            response={"result": result},
                        )
                    )
                except Exception as e:
                    function_responses.append(
                        genai.types.Part.from_function_response(
                            name=tool_name,
                            response={"error": str(e)},
                        )
                    )

            response = chat.send_message(function_responses)

        return "Max tool-call iterations reached."

    def close(self):
        self.mcp.close()


def main():
    parser = argparse.ArgumentParser(description="Gemini MCP Bridge")
    parser.add_argument(
        "--mcp-url",
        default="http://localhost:8000/mcp",
        help="URL of the MCP server (default: http://localhost:8000/mcp)",
    )
    parser.add_argument(
        "--model",
        default="gemini-2.5-flash",
        help="Gemini model to use (default: gemini-2.5-flash)",
    )
    parser.add_argument(
        "--prompt",
        required=True,
        help="Prompt to send to Gemini",
    )
    args = parser.parse_args()

    bridge = GeminiMCPBridge(mcp_url=args.mcp_url, model=args.model)
    try:
        result = bridge.chat(args.prompt)
        print(result)
    finally:
        bridge.close()


if __name__ == "__main__":
    main()