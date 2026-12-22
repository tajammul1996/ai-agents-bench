# ai-agents-bench

My work from an AI agents course, one folder per day.

| Day | Folder | Topic | Run |
|-----|--------|-------|-----|
| W1D1 | [week-1/day-1-json-warmup](week-1/day-1-json-warmup) | Python warmup: read and print agent run logs | `uv run python week-1/day-1-json-warmup/main.py` |
| W1D2 | [week-1/day-2-tool-use/notebooks](week-1/day-2-tool-use/notebooks) | Anthropic Academy lessons on tool use | open in Jupyter (`uv run jupyter notebook`) |
| W1D2 | [week-1/day-2-tool-use/run-log-analyst](week-1/day-2-tool-use/run-log-analyst) | Agent built from a raw tool-use loop | `cd` there, then `uv run main.py` |
| W1D3 | [week-1/day-3-claude-code-cleanup](week-1/day-3-claude-code-cleanup) | Used Claude Code to clean up run-log-analyst and add tests | `cd` into run-log-analyst, then `uv run pytest` |
| W1D4 | [week-1/day-4-mcp/cli_project](week-1/day-4-mcp/cli_project) | MCP client and server chat CLI | `cd` there, then `uv run main.py` |

## Setup

This repo is a [uv workspace](https://docs.astral.sh/uv/concepts/projects/workspaces/). Every project shares one `.venv` and one `uv.lock`, both at the top level.

```bash
uv sync --all-packages          # install every project and the notebook tools
cp .env.example .env            # then add your ANTHROPIC_API_KEY
```

- Python is pinned to 3.13 in `.python-version`. The MCP project needs a version below 3.14.
- When you add a new project, give it its own `pyproject.toml` and add its path to `[tool.uv.workspace].members` in the top-level `pyproject.toml`.
- Notebook outputs are removed automatically on commit by an nbstripout filter, so API responses never get committed. After a fresh clone, run this once:
  ```bash
  git config filter.nbstripout.clean 'uv run --quiet nbstripout'
  git config filter.nbstripout.smudge cat
  ```
