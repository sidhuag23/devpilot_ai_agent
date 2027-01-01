"""The agent loop: Ollama decides, MCP tools act, results go back to the model."""
import time
from dataclasses import dataclass, field

from ollama import AsyncClient

from . import config
from .prompts import SYSTEM_PROMPT


@dataclass
class RunResult:
    answer: str
    tools_called: list = field(default_factory=list)
    steps: int = 0
    seconds: float = 0.0
    hit_step_limit: bool = False


def _coerce(value, typ):
    """Small models often send numbers/bools as strings. Fix them using the tool's schema."""
    try:
        if typ == "integer" and not isinstance(value, bool):
            return int(float(value))
        if typ == "number" and not isinstance(value, bool):
            return float(value)
        if typ == "boolean" and isinstance(value, str):
            return value.strip().lower() in ("true", "1", "yes")
    except (ValueError, TypeError):
        pass
    return value


def clean_args(args, schema):
    props = (schema or {}).get("properties")
    args = dict(args or {})
    if props:
        args = {k: _coerce(v, props[k].get("type")) for k, v in args.items() if k in props}
    return args


class DevPilotAgent:
    def __init__(self, registry, model=None, client=None):
        self.registry = registry
        self.model = model or config.OLLAMA_MODEL
        self.client = client or AsyncClient(host=config.OLLAMA_HOST)

    async def preflight(self):
        """Fail early with a clear message if Ollama or the model is not ready."""
        try:
            listing = await self.client.list()
        except Exception as e:
            raise RuntimeError(f"Cannot reach Ollama at {config.OLLAMA_HOST}: {e}") from e
        names = [getattr(m, "model", getattr(m, "name", "")) for m in listing.models]
        names = [name for name in names if name]
        if not self.model:
            raise RuntimeError("OLLAMA_MODEL is not set. Installed models: " + ", ".join(names))
        # Ollama may report a default tag as either `model` or `model:latest`.
        available = {name for name in names}
        available.update(name.removesuffix(":latest") for name in names)
        available.update(f"{name}:latest" for name in names if ":" not in name)
        if self.model not in available:
            raise RuntimeError(f"Model '{self.model}' not found. Installed models: " + ", ".join(names))
        info = await self.client.show(self.model)
        caps = getattr(info, "capabilities", None)
        if caps and "tools" not in caps:
            raise RuntimeError(f"Model '{self.model}' does not support tool calling (capabilities: {caps}). Pick another model.")

    async def _chat(self, messages, tools=None):
        return await self.client.chat(
            model=self.model,
            messages=messages,
            tools=tools,
            options={"temperature": config.TEMPERATURE, "num_ctx": config.NUM_CTX},
        )

    async def run(self, user_message, on_event=None, approve=None, history=None):
        """
        on_event(dict): optional sync callback for UI updates.
        approve(name, args) -> bool: async callback; required for WRITE_TOOLS, otherwise they are denied.
        history: optional earlier messages (list of role/content dicts) for follow-up questions.
        """
        emit = on_event or (lambda e: None)
        messages = [{"role": "system", "content": SYSTEM_PROMPT}] + list(history or [])
        messages.append({"role": "user", "content": user_message})
        tools = self.registry.ollama_tools()
        called, seen = [], set()
        t0 = time.time()

        for step in range(1, config.MAX_STEPS + 1):
            resp = await self._chat(messages, tools)
            msg = resp.message
            calls = msg.tool_calls or []
            if not calls:
                emit({"type": "final", "text": msg.content or ""})
                return RunResult(msg.content or "", called, step, time.time() - t0)

            messages.append({
                "role": "assistant",
                "content": msg.content or "",
                "tool_calls": [{"function": {"name": c.function.name, "arguments": dict(c.function.arguments or {})}} for c in calls],
            })
            for c in calls:
                name = c.function.name
                args = clean_args(c.function.arguments, self.registry.schema(name))
                key = (name, repr(sorted(args.items())))
                emit({"type": "tool_call", "step": step, "name": name, "args": args})
                called.append(name)

                if key in seen:
                    result = "ERROR: you already made this exact call. Use the earlier result or try something different."
                elif name in config.WRITE_TOOLS:
                    ok = await approve(name, args) if approve else False
                    if ok:
                        try:
                            result = await self.registry.call(name, args)
                        except Exception as e:
                            result = f"ERROR: tool '{name}' failed: {e}"
                    else:
                        result = "The user denied this action. Do not retry it."
                else:
                    try:
                        result = await self.registry.call(name, args)
                    except Exception as e:
                        result = f"ERROR: tool '{name}' failed: {e}"
                if not isinstance(result, str):
                    result = str(result)
                seen.add(key)

                emit({"type": "tool_result", "name": name, "text": result})
                messages.append({"role": "tool", "tool_name": name, "content": result})

        # Step limit reached: force a final answer from what we already have.
        messages.append({"role": "user", "content": "Step limit reached. Write the final answer now using only the tool results above."})
        resp = await self._chat(messages, tools=None)
        text = resp.message.content or ""
        emit({"type": "final", "text": text})
        return RunResult(text, called, config.MAX_STEPS, time.time() - t0, hit_step_limit=True)
