# Run Log Analyst

A command-line agent that answers questions about `agent_runs.json`. It runs its own tool-use loop on the Anthropic API, without an agent framework.

```bash
uv run main.py      # start the chat
uv run pytest       # run the tool tests
```

`CLAUDE.md` describes the code layout and conventions. `NOTES.md` has the notes I took while building it.
