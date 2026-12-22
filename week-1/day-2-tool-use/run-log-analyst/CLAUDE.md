# Run Log Analyst

CLI agent that answers questions about agent_runs.json using a raw tool-use loop (no framework).

## Commands
- Install: `uv sync`
- Run the agent: `uv run main.py`
- Quick-test tools: `uv run tools.py`

## Layout
- `main.py`: agent loop, Claude API calls, terminal chat
- `tools.py`: tool functions + their JSON schemas (`*_schema`), and the TOOLS dispatch dict
- `agent_runs.json`: the data; read-only, never modify it

## Conventions
- Each tool function's parameter names must exactly match its schema's property names
- Keep each schema directly below its function in tools.py
- Use `StrEnum` for fixed string values; build schema enums from it: `[s.value for s in Status]`
- Tools raise `ValueError` with a message that says what valid input looks like
- Never use `eval()`; use `simpleeval` for arithmetic
- Model: `claude-haiku-5-5`. Don't change it without asking