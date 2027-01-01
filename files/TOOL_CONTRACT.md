# DevPilot MCP tool contract (shared by both machines)

Transport: **streamable HTTP**, path `/mcp` (e.g. `http://<laptop-ip>:8000/mcp`). One server or several; tool names must be unique across all of them.
Run each server with: `mcp.run(transport="streamable-http")` and `FastMCP(name, host="0.0.0.0", port=8000)`.

## Rules for every tool
- Return **plain text** (Markdown ok), max about 6000 characters. Summarise long output (top issues, first N lines) instead of dumping it.
- On failure return text starting with `ERROR:` and a short reason (don't crash).
- Paths are relative to the repo root; refuse paths outside it.
- Write a clear one-line docstring: the 20B model chooses tools from the description and argument names alone.
- Only `save_review_report` writes anything (into a `reports/` folder). Everything else is read-only.

## Tools
| Server | Tool | Arguments | Returns |
|---|---|---|---|
| Git | `get_recent_commits` | `n: int = 5` | one line per commit: `hash \| author \| date \| message` |
| Git | `get_diff` | `commit: str` | unified diff (truncate at ~200 lines, say so) |
| Git | `list_changed_files` | `since: str = "HEAD~1"` | `path (+added -removed)` per line |
| Git | `get_file_content` | `path: str, start_line: int = 1, end_line: int = 200` | the lines, with line numbers |
| Analysis | `run_linter` | `path: str = "."` | `file:line: CODE message` per line + total count |
| Analysis | `get_complexity` | `path: str = ".", min_rank: str = "C"` | `file:line function - rank X (complexity N)` |
| Analysis | `find_todo_comments` | `path: str = "."` | `file:line: text` |
| Test | `run_tests` | `path: str = "."` | `N passed, M failed` + failing test names and reasons |
| Report | `generate_commit_message` | none | summary of staged changes |
| Report | `generate_release_notes` | `since: str = "HEAD~5"` | commit log since the ref |
| Report | `save_review_report` | `filename: str, content: str` | `Saved reports/<filename>` (**write action**) |

`dev/fake_servers.py` implements this exact contract with canned data. The real servers just need to match it.
