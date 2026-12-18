# Run Log Analyst — Day 2 Project

A command-line AI agent that answers plain-English questions about `agent_runs.json`, built with a **raw agent loop and no framework**. The agent never sees the file in its prompt: it has to decide which tools to call, in which order, to find each answer.

**Language:** Python · **Time:** one afternoon (about 3 hours) · **Builds on:** Day 1 (`agent_runs.json`, `get_current_datetime`)

---

## 1. Goal

By the end of today you should be able to explain, from your own code:

- how a model asks for a tool (`stop_reason == "tool_use"`)
- how your code runs the tool and sends the result back
- why the loop keeps going until the model stops asking for tools
- what happens when a tool fails

**Done when:** all four test questions in section 7 are answered correctly, and your terminal shows every step (which tool was chosen, its input, and its result).

---

## 2. Project structure

```
run-log-analyst/
├── pyproject.toml
├── .env                  # ANTHROPIC_API_KEY=...  (never commit this)
├── .gitignore            # include .env and .venv
├── agent_runs.json       # data from Day 1
├── tools.py              # tool functions + their JSON schemas
└── main.py               # the agent loop
```

Setup:

```bash
uv init run-log-analyst && cd run-log-analyst
uv add anthropic python-dotenv simpleeval
# copy agent_runs.json into this folder
```

---

## 3. The data

`agent_runs.json` holds 8 imaginary agent runs. Each run has an `id`, `task`, `model`, `status` (`success`, `failed` or `timeout`), `started_at`, `duration_ms`, `tokens` (`input`, `output`), `tags`, `final_answer` (can be `null`), an optional `error`, and a list of `steps` (each with `tool`, `input`, `ok`, `latency_ms`).

The file also has `model_prices_per_million_tokens`, used to work out cost:

```
cost = (input_tokens × input_price + output_tokens × output_price) / 1,000,000
```

> The prices in this file are practice numbers, not real pricing.

---

## 4. The tools

| Tool | Input | Returns |
|---|---|---|
| `list_runs` | optional `status` | `id`, `task`, `status` of each matching run |
| `get_run` | `run_id` (required) | Full details of one run, plus the model's prices |
| `calculate` | `expression` (required) | The numeric result |
| `get_current_datetime` *(bonus)* | optional `date_format` | Current local date/time as a string |

Design rule: **`list_runs` gives an overview, `get_run` gives details.** Each tool returns only what the model needs for its next step.

### 4.1 `list_runs` (you already wrote this)

```python
def list_runs(status=None):
    all_runs = get_all_runs_from_file()

    if status:
        try:
            status = Status(status)
        except ValueError:
            valid = ", ".join(s.value for s in Status)
            raise ValueError(f"Unknown status '{status}'. Use one of: {valid}")
        all_runs = [run for run in all_runs if run["status"] == status]

    return [
        {"id": run["id"], "task": run["task"], "status": run["status"]}
        for run in all_runs
    ]
```

Schema:

```json
{
  "name": "list_runs",
  "description": "Lists the agent runs recorded in the run log, optionally filtered by status. Each item contains only the run's id (for example 'run_003'), its task description and its status, in the order the runs happened. Use this tool to get an overview of the log, to count runs by status, or to find the id of a run before calling get_run. It does not return tokens, cost, model, duration, steps or error messages; call get_run with a run id for those. With no status, it returns every run in the log; with a status, it returns only runs with exactly that status, and an empty list if none match.",
  "input_schema": {
    "type": "object",
    "properties": {
      "status": {
        "type": "string",
        "enum": ["success", "failed", "timeout"],
        "description": "Only return runs with this status: 'success' (the run finished with an answer), 'failed' (the run stopped with an error) or 'timeout' (the run hit its time limit). Leave this out to list all runs."
      }
    },
    "required": [],
    "additionalProperties": false
  }
}
```

### 4.2 `get_run` (write this)

Behaviour:
- Find the run whose `id` matches `run_id`.
- If none matches, raise `ValueError` with a helpful message, e.g. `"No run with id 'run_99'. Call list_runs to see valid ids."`
- Return the whole run, plus a `prices` field copied from `model_prices_per_million_tokens[run["model"]]`, so the model has everything it needs to work out cost.

Schema:

```json
{
  "name": "get_run",
  "description": "Returns the full record of one agent run from the run log, looked up by its id. The record includes the task, model, status, start time, duration in milliseconds, input and output token counts, tags, the final answer (null if the run did not finish), the error message if there was one, every tool step the run took, and the model's price per million input and output tokens. Use this tool when you need details about a specific run, such as its cost, its tokens, why it failed, or which tools it used. If you don't know the run's id yet, call list_runs first. It returns an error if no run has the given id.",
  "input_schema": {
    "type": "object",
    "properties": {
      "run_id": {
        "type": "string",
        "description": "The id of the run to fetch, exactly as list_runs returns it, e.g. 'run_005'."
      }
    },
    "required": ["run_id"],
    "additionalProperties": false
  }
}
```

### 4.3 `calculate` (write this)

Behaviour:
- Evaluate a maths expression and return the result as a number.
- **Do not use Python's `eval()`** — it runs any code it is given. Use `simpleeval`:

```python
from simpleeval import simple_eval

def calculate(expression):
    return simple_eval(expression)
```

- If the expression is invalid, let the error propagate; the loop will send it back to the model (section 5.3).

Schema:

```json
{
  "name": "calculate",
  "description": "Evaluates a single arithmetic expression and returns the numeric result. Supports numbers (including scientific notation like 1e6), + - * / ** % and parentheses. Use this tool for any arithmetic, such as working out a run's cost from its tokens and prices, converting milliseconds to seconds, or adding numbers together, instead of doing the maths yourself. It does not support variables, functions, units or text; put the actual numbers into the expression. It returns an error if the expression cannot be parsed.",
  "input_schema": {
    "type": "object",
    "properties": {
      "expression": {
        "type": "string",
        "minLength": 1,
        "description": "The arithmetic expression to evaluate, using only numbers and operators, e.g. '(18900 * 5 + 3400 * 25) / 1e6' or '4210 / 1000'."
      }
    },
    "required": ["expression"],
    "additionalProperties": false
  },
  "input_examples": [
    { "expression": "(1840 * 1 + 312 * 5) / 1e6" },
    { "expression": "60000 / 1000" }
  ]
}
```

### 4.4 `get_current_datetime` (bonus, from Day 1)

Use the function and schema you wrote on Day 1. It lets the agent answer "how long ago" questions.

---

## 5. The agent loop

### 5.1 Shape

```
messages = [ {user: question} ]

repeat up to MAX_TURNS (e.g. 10):
    response = call Claude with system prompt, messages and tool schemas
    append the assistant's response to messages            ← don't forget

    if response.stop_reason == "tool_use":
        for each tool_use block in response.content:
            print the tool name and input
            run the matching Python function
            print the result
            collect a tool_result block
        append ONE user message containing all tool_result blocks
        continue

    else:
        print the final text answer
        stop

if MAX_TURNS reached: print a warning and stop
```

### 5.2 Claude API details

- Call: `client.messages.create(model=..., max_tokens=..., system=..., tools=[...schemas], messages=messages)`
- Use a small, cheap model for this (for example `claude-haiku-5-5`); the task is simple.
- When the model wants tools, `response.stop_reason` is `"tool_use"` and `response.content` contains blocks with `type == "tool_use"`, each with `id`, `name` and `input` (already a dict).
- A response can contain **text and several `tool_use` blocks**. Run all of them.
- Append the assistant turn as `{"role": "assistant", "content": response.content}`.
- Send results back as one user message:

```python
{
    "role": "user",
    "content": [
        {
            "type": "tool_result",
            "tool_use_id": block.id,           # must match the tool_use block
            "content": json.dumps(result),     # a string
        },
        # ...one per tool_use block
    ],
}
```

- When the loop ends normally, `stop_reason` is `"end_turn"` and the answer is in the `text` block(s) of `response.content`.

### 5.3 Error handling

Never let a tool error crash the loop. Catch it and send it back:

```python
{
    "type": "tool_result",
    "tool_use_id": block.id,
    "content": f"Error: {e}",
    "is_error": True,
}
```

The model reads the message and usually fixes its call by itself (for example, calls `list_runs` to find a valid id). This is why error messages should say what valid input looks like.

Also handle an unknown tool name the same way: `"Error: unknown tool 'xyz'"`.

### 5.4 Dispatch with a dict

Map tool names to functions instead of a long `if/elif`:

```python
TOOLS = {
    "list_runs": list_runs,
    "get_run": get_run,
    "calculate": calculate,
    "get_current_datetime": get_current_datetime,
}

result = TOOLS[block.name](**block.input)   # ** spreads the dict into keyword arguments
```

### 5.5 System prompt (starting point)

```
You are a run log analyst. You answer questions about a log of AI agent runs.
Use the tools to look up facts; never guess ids, numbers or statuses.
Use the calculate tool for all arithmetic.
Keep answers short and include the run ids you used.
```

### 5.6 What the terminal should show

```
You: How much did run_005 cost?

→ get_run({"run_id": "run_005"})
← {"id": "run_005", "model": "claude-opus", "tokens": {...}, "prices": {...}, ...}
→ calculate({"expression": "(18900 * 5 + 3400 * 25) / 1e6"})
← 0.1795

Agent: run_005 cost about $0.18 (18,900 input and 3,400 output tokens on claude-opus).
```

---

## 6. Python you'll probably need today

| Concept | JS equivalent | Used for |
|---|---|---|
| `json.load` / `json.dumps` | `JSON.parse` / `JSON.stringify` | Reading data, tool results |
| dicts, `d["key"]`, `d.get("key")` | objects | Everything |
| list comprehensions | `.filter()` / `.map()` | `list_runs` |
| `StrEnum` | constants object | `Status` |
| `try` / `except` | `try` / `catch` | Tool errors |
| `**kwargs` | spread `{...obj}` into arguments | Calling tools from `block.input` |
| `for` / `while`, `break` | same | The loop |
| `python-dotenv` (`load_dotenv()`) | `dotenv` | API key |
| `getattr(obj, "attr")` / `block.type` | property access | Reading response blocks (they're objects, not dicts) |

---

## 7. Test questions

Run each one from a fresh conversation and compare with the expected answer.

| # | Question | Expected answer | Tools it should use |
|---|---|---|---|
| 1 | Which runs didn't succeed, and why? | run_003 failed: tool `book_room` not available. run_007 timed out after hitting the 60 second limit. | `list_runs` (or list + filter), `get_run` ×2 |
| 2 | How much did run_005 cost? | ≈ $0.1795 | `get_run`, `calculate` |
| 3 | Which run used the most tokens, and what was its task? | run_007 (26,150 tokens): triage the five newest GitHub issues | `list_runs`, several `get_run`, `calculate` |
| 4 | How many hours ago did run_001 start? *(bonus)* | Depends on when you ask; run_001 started at 09:12 on 2026-12-15 IST | `get_run`, `get_current_datetime`, `calculate` |

Extra checks:

- **Bad id:** "Show me run_99." → the agent should recover (e.g. list the runs and say run_99 doesn't exist), not crash.
- **Bad status:** ask about "cancelled" runs → the agent should say there's no such status.
- **No tool needed:** "What can you help me with?" → it should answer without calling any tool.

---

## 8. Checklist

- [ ] Project set up with uv, `.env` in `.gitignore`
- [ ] `list_runs` + schema
- [ ] `get_run` + schema (includes `prices`)
- [ ] `calculate` with `simpleeval` (no `eval()`) + schema
- [ ] Agent loop with `MAX_TURNS`
- [ ] Every step printed (tool, input, result)
- [ ] Tool errors returned with `is_error: true`
- [ ] Test questions 1–3 pass
- [ ] Bonus: `get_current_datetime` + question 4
- [ ] Pushed to GitHub with a short README

---

## 9. Stretch goals (if you finish early)

1. **Chat mode:** keep `messages` between questions so you can ask follow-ups ("and what about run_004?").
2. **Token tracking:** add up `response.usage.input_tokens` and `output_tokens` across the loop and print the total at the end.
3. **Parallel calls:** when the model asks for several `get_run` calls at once, notice that they arrive in one response; check that your loop handles them all.
4. **Reflection:** after the final answer, make one more call asking the model to check its answer against the tool results, and print any corrections.
5. **Compare with aisuite:** rebuild the same agent with `aisuite` and `max_turns`, passing your Python functions directly. Note what it hides from you.

---

## 10. Notes

What I learned today:

-
-
-

Python concepts I had to look up:

-
-
