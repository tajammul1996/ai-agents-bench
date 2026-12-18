import json
from datetime import datetime
from enum import StrEnum
from pathlib import Path

from anthropic.types import ToolParam
from simpleeval import simple_eval

script_dir = Path(__file__).parent
json_file_path = script_dir / "agent_runs.json"


def get_data_from_file():
    with open(json_file_path, "r") as file:
        content = json.load(file)
        return content


class Status(StrEnum):
    SUCCESS = "success"
    FAILED = "failed"
    TIMEOUT = "timeout"


def list_runs(status=None):
    data_from_file = get_data_from_file()
    all_runs = data_from_file["runs"]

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


list_runs_schema = ToolParam(
    {
        "name": "list_runs",
        "description": "Lists the agent runs recorded in the run log, optionally filtered by status. Each item contains only the run's id (for example 'run_003'), its task description and its status, in the order the runs happened. Use this tool to get an overview of the log, to count runs by status, or to find the id of a run before calling get_run. It does not return tokens, cost, model, duration, steps or error messages; call get_run with a run id for those. With no status, it returns every run in the log; with a status, it returns only runs with exactly that status, and an empty list if none match.",
        "input_schema": {
            "type": "object",
            "properties": {
                "status": {
                    "type": "string",
                    "enum": [s.value for s in Status],
                    "description": "Only return runs with this status: 'success' (the run finished with an answer), 'failed' (the run stopped with an error) or 'timeout' (the run hit its time limit). Leave this out to list all runs.",
                }
            },
            "required": [],
            "additionalProperties": False,
        },
    }
)


def get_run(run_id):
    data_from_file = get_data_from_file()
    all_runs = data_from_file["runs"]

    run_with_runid = next((run for run in all_runs if run["id"] == run_id), None)

    if run_with_runid is None:
        raise ValueError("list_runs: Run with provided run_id doesn't exists")

    prices = data_from_file["model_prices_per_million_tokens"][run_with_runid["model"]]
    return {**run_with_runid, "prices": prices}


get_run_schema = ToolParam(
    {
        "name": "get_run",
        "description": "Returns the full record of one agent run from the run log, looked up by its id. The record includes the task, model, status, start time, duration in milliseconds, input and output token counts, tags, the final answer (null if the run did not finish), the error message if there was one, every tool step the run took, and the model's price per million input and output tokens. Use this tool when you need details about a specific run, such as its cost, its tokens, why it failed, or which tools it used. If you don't know the run's id yet, call list_runs first. It returns an error if no run has the given id.",
        "input_schema": {
            "type": "object",
            "properties": {
                "run_id": {
                    "type": "string",
                    "description": "The id of the run to fetch, exactly as list_runs returns it, e.g. 'run_005'.",
                }
            },
            "required": ["run_id"],
            "additionalProperties": False,
        },
    }
)


def calculate(expression):
    return simple_eval(expression)


calculate_schema = ToolParam(
    {
        "name": "calculate",
        "description": "Evaluates a single arithmetic expression and returns the numeric result. Supports numbers (including scientific notation like 1e6), + - * / ** % and parentheses. Use this tool for any arithmetic, such as working out a run's cost from its tokens and prices, converting milliseconds to seconds, or adding numbers together, instead of doing the maths yourself. It does not support variables, functions, units or text; put the actual numbers into the expression. It returns an error if the expression cannot be parsed.",
        "input_schema": {
            "type": "object",
            "properties": {
                "expression": {
                    "type": "string",
                    "minLength": 1,
                    "description": "The arithmetic expression to evaluate, using only numbers and operators, e.g. '(18900 * 5 + 3400 * 25) / 1e6' or '4210 / 1000'.",
                }
            },
            "required": ["expression"],
            "additionalProperties": False,
        },
        "input_examples": [
            {"expression": "(1840 * 1 + 312 * 5) / 1e6"},
            {"expression": "60000 / 1000"},
        ],
    }
)


def get_current_datetime(date_format="%Y-%m-%d %H:%M:%S"):
    if not date_format:
        raise ValueError("date_format cannont be empty")
    return datetime.now().strftime(date_format)


get_current_datetime_schema = ToolParam(
    {
        "name": "get_current_datetime",
        "description": "Returns the current local date and/or time as a formatted string. The time comes from the clock of the machine running the tool, in that machine's local time zone, and the output does not include a time zone name or UTC offset unless you ask for one with %Z or %z. Use this tool whenever you need today's date, the current time, the day of the week, or the current month or year, for example to answer 'what time is it?' or to work out how many days remain until a date. Do not use it to convert between time zones, to parse or validate dates the user gives you, or to do date arithmetic; it only reports the present moment. If date_format is omitted, the result looks like '2026-12-16 15:51:07'.",
        "input_schema": {
            "type": "object",
            "properties": {
                "date_format": {
                    "type": "string",
                    "minLength": 1,
                    "default": "%Y-%m-%d %H:%M:%S",
                    "description": "A Python strftime format string that controls how the result is formatted. Common codes: %Y year (2026), %m month (01-12), %d day (01-31), %H hour 24h (00-23), %I hour 12h (01-12), %M minute, %S second, %p AM/PM, %A weekday name (Wednesday), %B month name (December), %Z time zone name, %z UTC offset (+0530). Any other characters are copied as-is. Examples: '%H:%M' gives '15:51', '%A, %d %B %Y' gives 'Wednesday, 16 December 2026'. Must not be empty. Leave it out to get the default '%Y-%m-%d %H:%M:%S'.",
                }
            },
            "required": [],
            "additionalProperties": False,
        },
        "input_examples": [
            {},
            {"date_format": "%H:%M"},
            {"date_format": "%A, %d %B %Y"},
            {"date_format": "%Y-%m-%dT%H:%M:%S%z"},
        ],
    }
)


TOOLS = {
    "list_runs": list_runs,
    "get_run": get_run,
    "calculate": calculate,
    "get_current_datetime": get_current_datetime,
}
