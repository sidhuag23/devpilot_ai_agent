"""Tests the agent loop without Ollama: a scripted fake model drives the real MCP client + fake server.
Run (with fake_servers.py running):  python dev/test_offline.py"""
import asyncio
import sys
from types import SimpleNamespace as NS

sys.path.insert(0, ".")
from devpilot.agent import DevPilotAgent
from devpilot.mcp_registry import MCPRegistry


def call(name, **args):
    return NS(function=NS(name=name, arguments=args))


def reply(content="", calls=None):
    return NS(message=NS(content=content, tool_calls=calls or []))


class ScriptedClient:
    def __init__(self, script):
        self.script, self.seen_tool_msgs = list(script), []

    async def chat(self, **kw):
        self.seen_tool_msgs = [m for m in kw["messages"] if isinstance(m, dict) and m["role"] == "tool"]
        return self.script.pop(0)


async def main():
    script = [
        reply(calls=[call("get_recent_commits", n="2")]),                    # string "2" must be coerced to int
        reply(calls=[call("run_linter", path=".", bogus_arg=1)]),            # unknown arg must be dropped
        reply(calls=[call("save_review_report", filename="r.md", content="x")]),  # no approver -> denied
        reply(calls=[call("get_recent_commits", n=2)]),                      # exact repeat -> blocked
        reply("## Summary\nDone."),
    ]
    client = ScriptedClient(script)
    async with MCPRegistry(["http://localhost:8000/mcp"]) as reg:
        assert len(reg.tool_names()) == 11, reg.tool_names()
        assert len(reg.ollama_tools()) == 11
        res = await DevPilotAgent(reg, model="fake", client=client).run("review")
    tools = {m["tool_name"]: m["content"] for m in client.seen_tool_msgs}
    assert res.tools_called == ["get_recent_commits", "run_linter", "save_review_report", "get_recent_commits"], res.tools_called
    assert any("a1b2c3d" in m["content"] for m in client.seen_tool_msgs), client.seen_tool_msgs
    assert "denied" in tools["save_review_report"].lower(), tools["save_review_report"]
    assert res.answer.startswith("## Summary") and res.steps == 5 and not res.hit_step_limit
    print("OK:", res.tools_called, f"{res.steps} steps")

    # step limit path
    from devpilot import config
    config.MAX_STEPS = 2
    script = [reply(calls=[call("find_todo_comments")]), reply(calls=[call("run_tests")]), reply("forced final")]
    async with MCPRegistry(["http://localhost:8000/mcp"]) as reg:
        res = await DevPilotAgent(reg, model="fake", client=ScriptedClient(script)).run("x")
    assert res.hit_step_limit and res.answer == "forced final"
    print("OK: step limit")


asyncio.run(main())
