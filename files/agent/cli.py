"""Terminal interface:  python cli.py "Review my latest commit"   (or run with no argument for chat)"""
import asyncio
import sys

from devpilot import config
from devpilot.agent import DevPilotAgent
from devpilot.mcp_registry import MCPRegistry


def show(e):
    if e["type"] == "tool_call":
        print(f"  [step {e['step']}] -> {e['name']}({e['args']})")
    elif e["type"] == "tool_result":
        first = e["text"].strip().splitlines()[:1]
        print(f"      <- {first[0][:100] if first else ''}")


async def approve(name, args):
    answer = await asyncio.to_thread(input, f"\nAllow '{name}' with {args}? [y/N] ")
    return answer.strip().lower() == "y"


async def main():
    one_shot = " ".join(sys.argv[1:]).strip()
    async with MCPRegistry() as registry:
        agent = DevPilotAgent(registry)
        await agent.preflight()
        print(f"Model: {agent.model} | Tools: {', '.join(registry.tool_names())}\n")
        history = []
        while True:
            q = one_shot or await asyncio.to_thread(input, "You> ")
            if q.strip().lower() in ("", "exit", "quit"):
                break
            res = await agent.run(q, on_event=show, approve=approve, history=history)
            print(f"\n{res.answer}\n\n({res.steps} steps, {res.seconds:.1f}s, tools: {', '.join(res.tools_called)})\n")
            history += [{"role": "user", "content": q}, {"role": "assistant", "content": res.answer}]
            if one_shot:
                break


if __name__ == "__main__":
    asyncio.run(main())
