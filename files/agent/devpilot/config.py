import os
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "").strip()
MCP_SERVERS = [u.strip() for u in os.getenv("MCP_SERVERS", "http://localhost:8000/mcp").split(",") if u.strip()]
MAX_STEPS = int(os.getenv("MAX_STEPS", "8"))
MAX_TOOL_CHARS = int(os.getenv("MAX_TOOL_CHARS", "6000"))  # protects the model's context window
TEMPERATURE = float(os.getenv("TEMPERATURE", "0.1"))       # low = more reliable tool calls
NUM_CTX = int(os.getenv("NUM_CTX", "8192"))

# Tools that change something. These always need human approval.
WRITE_TOOLS = {"save_review_report"}
