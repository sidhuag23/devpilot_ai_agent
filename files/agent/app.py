"""Web UI:  streamlit run app.py"""
import asyncio

import streamlit as st

from devpilot import config
from devpilot.agent import DevPilotAgent
from devpilot.mcp_registry import MCPRegistry

st.set_page_config(page_title="DevPilot", page_icon="🧭")
st.title("DevPilot: code review agent")

with st.sidebar:
    st.write("**Model:**", config.OLLAMA_MODEL or "(set OLLAMA_MODEL in .env)")
    st.write("**MCP servers:**")
    for u in config.MCP_SERVERS:
        st.code(u)
    allow_save = st.checkbox("Allow saving the report to disk", value=False)
    if st.button("Clear chat"):
        st.session_state.clear()
        st.rerun()

st.session_state.setdefault("chat", [])
for m in st.session_state.chat:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])

prompt = st.chat_input("e.g. Review my latest commit")
if prompt:
    st.session_state.chat.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    async def go(status):
        def on_event(e):
            if e["type"] == "tool_call":
                status.write(f"Step {e['step']}: `{e['name']}` {e['args']}")
            elif e["type"] == "tool_result":
                status.code(e["text"][:600])

        async def approve(name, args):
            return allow_save  # UI cannot pause mid-run, so this is the sidebar checkbox

        async with MCPRegistry() as registry:
            agent = DevPilotAgent(registry)
            await agent.preflight()
            return await agent.run(prompt, on_event=on_event, approve=approve, history=st.session_state.chat[:-1])

    with st.chat_message("assistant"):
        with st.status("Investigating...", expanded=True) as status:
            try:
                res = asyncio.run(go(status))
                status.update(label=f"Done: {res.steps} steps, {res.seconds:.0f}s", state="complete", expanded=False)
                answer = res.answer
            except Exception as e:
                status.update(label="Failed", state="error")
                answer = f"Error: {e}"
        st.markdown(answer)
    st.session_state.chat.append({"role": "assistant", "content": answer})
