# add user message, assistant message, client, chat helper method
# tools - list_runs(status=None), get_run(run_id), calculate(expr), get_current_datetime()

import json

from anthropic import Anthropic
from anthropic.types import Message
from dotenv import load_dotenv
from tools import (
    calculate,
    calculate_schema,
    get_current_datetime,
    get_current_datetime_schema,
    get_run,
    get_run_schema,
    list_runs,
    list_runs_schema,
)

load_dotenv()

client = Anthropic()
model = "claude-sonnet-5-5"


def add_user_message(messages, message):
    print(
        f"User Message - {message.content if isinstance(message, Message) else message}"
    )
    messages.append(
        {
            "role": "user",
            "content": message.content if isinstance(message, Message) else message,
        }
    )


def add_assistant_message(messages, message):
    print(
        f"Assistant Message - {message.content if isinstance(message, Message) else message}"
    )

    messages.append(
        {
            "role": "assistant",
            "content": message.content if isinstance(message, Message) else message,
        }
    )


def text_from_message(message):
    return "\n".join([block.text for block in message.content if block.type == "text"])


messages = []


def chat(messages, system=None, temperature=1.0, stop_sequences=[], tools=None):
    params = {
        "model": model,
        "max_tokens": 1000,
        "messages": messages,
        "stop_sequences": stop_sequences,
    }

    if tools:
        params["tools"] = tools

    if system:
        params["system"] = system

    message = client.messages.create(**params)
    return message


def run_tool(tool_name, tool_input):
    if tool_name == "get_run":
        return get_run(**tool_input)
    elif tool_name == "list_runs":
        return list_runs(**tool_input)
    elif tool_name == "calculate":
        return calculate(**tool_input)
    elif tool_name == "get_current_datetime":
        return get_current_datetime(**tool_input)


def run_tools(message):
    tool_requests = [block for block in message.content if block.type == "tool_use"]

    tool_result_blocks = []

    for tr in tool_requests:
        print(f"Tool - {tr.name} with Input - {tr.input}")

    for tool_request in tool_requests:
        try:
            tool_output = run_tool(tool_request.name, tool_request.input)
            tool_result_block = {
                "type": "tool_result",
                "tool_use_id": tool_request.id,
                "content": json.dumps(tool_output),
                "is_error": False,
            }
        except Exception as e:
            tool_result_block = {
                "type": "tool_result",
                "tool_use_id": tool_request.id,
                "content": f"Error: {e}",
                "is_error": True,
            }

        tool_result_blocks.append(tool_result_block)

    return tool_result_blocks


def run_conversation(messages):
    while True:
        response = chat(
            messages,
            tools=[
                get_run_schema,
                list_runs_schema,
                get_current_datetime_schema,
                calculate_schema,
            ],
        )

        add_assistant_message(messages, response)
        print(text_from_message(response))

        if response.stop_reason != "tool_use":
            break

        tool_results = run_tools(response)
        add_user_message(messages, tool_results)

    return messages


def main():
    messages = []
    print("Run Log Analyst. Type 'exit' to quit.\n")

    while True:
        try:
            question = input("You: ").strip()
        except (KeyboardInterrupt, EOFError):  # Ctrl+C or Ctrl+D
            print("\nBye!")
            break

        if not question:
            continue  # ignore empty lines
        if question.lower() in ("exit", "quit"):
            print("Bye!")
            break

        add_user_message(messages, question)
        run_conversation(messages)
        print()  # blank line between answers


if __name__ == "__main__":
    main()
