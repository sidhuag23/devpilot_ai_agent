# DevPilot: Mac side (agent, MCP client, UI, evaluation)

## Setup
```bash
cd agent
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env     # then set OLLAMA_MODEL (see `ollama list`) and MCP_SERVERS
```

## Develop without your friend's laptop
```bash
python dev/fake_servers.py          # terminal 1: stand-in MCP servers on :8000
python dev/test_offline.py          # terminal 2: tests the loop with a scripted fake model (no Ollama needed)
python cli.py "Do a full review of the latest commit"     # real model + fake tools
streamlit run app.py                # web UI
```

## Open the UI from your phone or another laptop

The Streamlit UI and Ollama run on your Mac. Streamlit talks to Ollama through `localhost:11434`; your phone only needs to reach the UI. This avoids changing Ollama's bind address when Wi-Fi changes.

Start the fake MCP server in one terminal, then start the UI in another:

```bash
streamlit run app.py --server.address 0.0.0.0 --server.port 8501
```

Find the current private Wi-Fi IP of the Mac with `ipconfig getifaddr en0`. Open `http://<that-ip>:8501` on your phone or another laptop on the same network. The IP can change when you join a different Wi-Fi, so check it again on that network. Some college networks block connections between devices; if the page does not load, use a private overlay network such as Tailscale or ask the network administrator about device isolation.

The bundled fake MCP server listens only on localhost and returns sample data. For real reviews, set `MCP_SERVERS` in `.env` to Karan's reachable MCP server URL(s), using a private-network address or Tailscale hostname. His servers must support streamable HTTP at `/mcp` and match `TOOL_CONTRACT.md`.

Do not forward ports `8501`, `8000`, or `11434` from a router to the public internet. The UI and MCP tools have no login, and Ollama's API has no authentication. The UI can invoke repository tools and write an approved report.

## Evaluate
Edit `scenarios.json` to match the seeded repos, then `python evaluate.py` (writes `results.csv`).

## Layout
- `devpilot/agent.py` agent loop, arg cleanup, step limit, approval for write tools
- `devpilot/mcp_registry.py` connects to remote MCP servers, converts tools to Ollama format
- `devpilot/prompts.py` system prompt
- `TOOL_CONTRACT.md` give this file to your friend
