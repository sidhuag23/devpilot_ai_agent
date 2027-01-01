"""Runs scenarios.json against the agent and writes results.csv.
Edit scenarios.json to match the seeded repos on your friend's laptop."""
import asyncio
import csv
import json

from devpilot.agent import DevPilotAgent
from devpilot.mcp_registry import MCPRegistry


async def main():
    with open("scenarios.json", encoding="utf-8") as f:
        scenarios = json.load(f)
    if not scenarios:
        raise SystemExit("scenarios.json contains no scenarios")
    rows = []
    async with MCPRegistry() as registry:
        agent = DevPilotAgent(registry)
        await agent.preflight()
        for s in scenarios:
            print(f"Running {s['id']} ...")
            res = await agent.run(s["prompt"], approve=None)  # write tools are always denied here
            called = set(res.tools_called)
            tool_ok = set(s["expected_tools"]) <= called
            hits = [k for k in s.get("must_mention", []) if k.lower() in res.answer.lower()]
            rows.append({
                "id": s["id"], "tool_selection_ok": tool_ok,
                "expected_tools": " ".join(s["expected_tools"]), "called_tools": " ".join(res.tools_called),
                "keywords_found": f"{len(hits)}/{len(s.get('must_mention', []))}",
                "steps": res.steps, "seconds": round(res.seconds, 1), "hit_step_limit": res.hit_step_limit,
            })
    with open("results.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    ok = sum(r["tool_selection_ok"] for r in rows)
    print(f"\nTool selection correct: {ok}/{len(rows)}   avg time: {sum(r['seconds'] for r in rows)/len(rows):.1f}s   -> results.csv")


if __name__ == "__main__":
    asyncio.run(main())
