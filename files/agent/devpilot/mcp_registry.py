"""Connects to one or more MCP servers over streamable HTTP and exposes their tools."""
from contextlib import AsyncExitStack

import httpx

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

from . import config


async def _check_reachable(url):
    """Any HTTP answer means the server is up; only network errors count as unreachable."""
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            await client.get(url)
    except httpx.HTTPError as e:
        raise ConnectionError(
            f"Cannot reach MCP server at {url} ({type(e).__name__}). "
            "Check the IP/port in .env, that the server is running, same Wi-Fi, and the firewall."
        ) from e


class MCPRegistry:
    def __init__(self, urls=None):
        self.urls = urls or config.MCP_SERVERS
        self._stack = AsyncExitStack()
        self._sessions = {}   # tool name -> ClientSession
        self._tools = {}      # tool name -> mcp Tool

    async def __aenter__(self):
        try:
            for url in self.urls:
                await _check_reachable(url)
                try:
                    read, write, _ = await self._stack.enter_async_context(streamablehttp_client(url))
                    session = await self._stack.enter_async_context(ClientSession(read, write))
                    await session.initialize()
                    listed = await session.list_tools()
                except Exception as e:
                    raise ConnectionError(f"Could not connect to MCP server {url}: {e}") from e
                for tool in listed.tools:
                    if tool.name in self._sessions:
                        raise ValueError(f"Duplicate tool name '{tool.name}' (seen again at {url}). Tool names must be unique across servers.")
                    self._sessions[tool.name] = session
                    self._tools[tool.name] = tool
            return self
        except BaseException:
            try:
                await self._stack.aclose()
            except BaseException:
                pass  # cleanup noise must not hide the real connection error
            raise

    async def __aexit__(self, *exc):
        await self._stack.aclose()

    def tool_names(self):
        return sorted(self._tools)

    def schema(self, name):
        return self._tools[name].inputSchema if name in self._tools else None

    def ollama_tools(self):
        """MCP tool definitions converted to Ollama function-calling format."""
        return [
            {
                "type": "function",
                "function": {
                    "name": t.name,
                    "description": t.description or "",
                    "parameters": t.inputSchema,
                },
            }
            for t in self._tools.values()
        ]

    async def call(self, name, args):
        if name not in self._sessions:
            return f"ERROR: unknown tool '{name}'. Available tools: {', '.join(self.tool_names())}"
        result = await self._sessions[name].call_tool(name, args)
        text = "\n".join(c.text for c in result.content if getattr(c, "type", "") == "text") or "(empty result)"
        if result.isError:
            text = "ERROR: " + text
        if len(text) > config.MAX_TOOL_CHARS:
            text = text[: config.MAX_TOOL_CHARS] + f"\n...[truncated, {len(text)} chars total]"
        return text
