"""Part 3 — the router: one loop, two tools, model chooses.

Mohammad Javed — CSCE 5565

Compared with agent.py, almost nothing about the control flow changed.
What changed is the menu: both tools are registered at once, and a plain
dictionary (AVAILABLE_FUNCTIONS) maps the name the model sends back to
the Python function that runs. That dictionary lookup is the entire
"routing" mechanism — the judgment lives in the model, the dispatch
lives here.
"""

from __future__ import annotations

import json

from agent import MAX_STEPS, MODEL, make_groq_client
from tools import AVAILABLE_FUNCTIONS, AVERAGE_TOOL, PASSWORD_TOOL

TOOLS = [AVERAGE_TOOL, PASSWORD_TOOL]

SYSTEM_PROMPT = (
    "You are a careful assistant with two tools: one averages numbers, "
    "one rates password strength. Call a tool only when it genuinely "
    "fits the request; otherwise answer directly. Never invent a tool "
    "result — if you need a number or a rating, ask the tool for it."
)


def _dispatch(call):
    """Run one requested tool call and package the outcome for the model.

    Every failure mode — a tool name we do not have, arguments that are
    not valid JSON, a function rejecting its input — becomes an error
    message in the conversation instead of an exception, so the model
    gets a chance to recover and the user gets an explanation.
    """
    function = AVAILABLE_FUNCTIONS.get(call.function.name)
    if function is None:
        return {"error": f"no tool named {call.function.name!r} exists"}
    try:
        arguments = json.loads(call.function.arguments)
    except json.JSONDecodeError:
        return {"error": "tool arguments were not valid JSON"}
    try:
        return {"result": function(**arguments)}
    except (TypeError, ValueError) as exc:
        return {"error": str(exc)}


def run_router(user_prompt, client=None):
    """Answer *user_prompt*, letting the model route between both tools."""
    if client is None:
        client = make_groq_client()

    # A fresh history per call: yesterday's tool results must not leak
    # into today's question.
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_prompt},
    ]

    for _step in range(MAX_STEPS):
        reply = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=TOOLS,
            tool_choice="auto",
        )
        message = reply.choices[0].message

        if not message.tool_calls:
            return message.content

        messages.append(
            {
                "role": "assistant",
                "content": message.content,
                "tool_calls": [
                    {
                        "id": call.id,
                        "type": "function",
                        "function": {
                            "name": call.function.name,
                            "arguments": call.function.arguments,
                        },
                    }
                    for call in message.tool_calls
                ],
            }
        )
        for call in message.tool_calls:
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": call.id,
                    "name": call.function.name,
                    "content": json.dumps(_dispatch(call)),
                }
            )
        # Loop: the model now observes the result(s) and either asks
        # for another tool or writes the final answer.

    return "I hit my step limit before reaching a final answer."


if __name__ == "__main__":
    print("--- Should route to calculate_average ---")
    print(run_router("What's the average of these exam scores: 80, 90, 70, 100?"))
    print("\n--- Should route to check_password_strength ---")
    print(run_router("Is 'hunter2' a strong password?"))
    print("\n--- Should need no tool at all ---")
    print(run_router("What is the capital of France?"))
