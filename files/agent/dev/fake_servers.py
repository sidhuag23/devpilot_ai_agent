"""Stand-in for your friend's MCP servers, so you can build and test the Mac side alone.
Same tool names/arguments as TOOL_CONTRACT.md, but returns canned data about a pretend repo.
Run:  python dev/fake_servers.py     (serves http://localhost:8000/mcp)"""
import os
from mcp.server.fastmcp import FastMCP

# The bundled stand-in is for local development only; keep it off the LAN.
mcp = FastMCP("devpilot-fake", host="127.0.0.1", port=8000)


@mcp.tool()
def get_recent_commits(n: int = 5) -> str:
    """List the most recent commits (hash, author, date, message)."""
    commits = [
        "a1b2c3d | Karan | 2026-11-14 | Add payment retry logic in payments.py",
        "e4f5a6b | Sidhu | 2026-11-12 | Refactor user validation",
        "9c8d7e6 | Karan | 2026-11-10 | Initial project setup",
    ]
    return "\n".join(commits[: max(1, int(n))])


@mcp.tool()
def get_diff(commit: str) -> str:
    """Show the diff of one commit (hash or HEAD)."""
    return (
        f"commit {commit}\n--- a/payments.py\n+++ b/payments.py\n"
        "@@ -10,6 +10,18 @@ def charge(user, amount):\n"
        "+    for attempt in range(10):\n+        try:\n+            return gateway.charge(user, amount)\n"
        "+        except Exception:\n+            pass  # TODO: log the failure\n"
    )


@mcp.tool()
def list_changed_files(since: str = "HEAD~1") -> str:
    """List files changed since a commit/ref."""
    return "payments.py (+12 -0)\ntests/test_payments.py (+0 -0)"


@mcp.tool()
def get_file_content(path: str, start_line: int = 1, end_line: int = 200) -> str:
    """Read lines of a file in the repository."""
    return f"# {path} lines {start_line}-{end_line}\ndef charge(user, amount):\n    ...\n"


@mcp.tool()
def run_linter(path: str = ".") -> str:
    """Run ruff on a path and return issues as file:line: code message."""
    return "payments.py:14: E722 Do not use bare 'except'\npayments.py:3: F401 'os' imported but unused\n2 issues found."


@mcp.tool()
def get_complexity(path: str = ".", min_rank: str = "C") -> str:
    """Cyclomatic complexity per function (radon), only ranks at or above min_rank."""
    return "payments.py:8 charge - rank C (complexity 12)"


@mcp.tool()
def find_todo_comments(path: str = ".") -> str:
    """Find TODO/FIXME comments."""
    return "payments.py:15: TODO: log the failure"


@mcp.tool()
def run_tests(path: str = ".") -> str:
    """Run pytest and return a pass/fail summary with failing test names."""
    return "3 passed, 1 failed\nFAILED tests/test_payments.py::test_retry_gives_up - AssertionError: expected 3 attempts, got 10"


@mcp.tool()
def generate_commit_message() -> str:
    """Return the staged changes summary so a commit message can be written."""
    return "Staged: payments.py (+12 -0): adds retry loop around gateway.charge"


@mcp.tool()
def generate_release_notes(since: str = "HEAD~5") -> str:
    """Return the commit log since a ref so release notes can be written."""
    return get_recent_commits(5)


@mcp.tool()
def save_review_report(filename: str, content: str) -> str:
    """Save a Markdown review report (WRITE action, needs user approval)."""
    os.makedirs("fake_reports", exist_ok=True)
    safe = os.path.basename(filename) or "review.md"
    with open(os.path.join("fake_reports", safe), "w") as f:
        f.write(content)
    return f"Saved fake_reports/{safe}"


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
