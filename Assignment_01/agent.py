"""Part 2 — a single-tool agent.

Mohammad Javed — CSCE 5565

The agent offers the model exactly one tool (calculate_average) and runs
the reason -> act -> observe loop: ask the model, run any tool it
requests, hand the result back, and repeat until the model answers in
plain text.

The model client is injected rather than built at import time. In real
use it is a Groq client created from the GROQ_API_KEY environment
variable; in tests it is a scripted fake, so the whole loop can be
exercised with no key and no network.
"""

from __future__ import annotations

import json
import os

from tools import AVERAGE_TOOL, calculate_average

MODEL = "openai/gpt-oss-120b"
MAX_STEPS = 5  # hard stop: a confused model must not bill forever

SYSTEM_PROMPT = (
    "You are a careful assistant. When a question needs an average of "
    "numbers, call the calculate_average tool rather than doing the "
    "arithmetic yourself. For anything else, answer directly."
)


def make_groq_client():
    """Build a real Groq client, or explain clearly why we cannot."""
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError(
            "GROQ_API_KEY is not set. Put it in a .env file (never commit "
            "that file) or export it in your shell, then try again."
        )
    # Imported here so that importing this module — and running the
    # tests — never requires the groq package or a key.
    try:
        from dotenv import load_dotenv

        load_dotenv()
        api_key = os.environ.get("GROQ_API_KEY", api_key)
    except ImportError:
        pass
    from groq import Groq

    return Groq(api_key=api_key)


def _assistant_turn(message):
    """Serialize a model message back into the conversation history."""
    turn = {"role": "assistant", "content": message.content}
    if message.tool_calls:
        turn["tool_calls"] = [
            {
                "id": call.id,
                "type": "function",
                "function": {
                    "name": call.function.name,
                    "arguments": call.function.arguments,
                },
            }
            for call in message.tool_calls
        ]
    return turn


def run_agent(user_prompt, client=None):
    """Answer *user_prompt*, using calculate_average when the model asks."""
    if client is None:
        client = make_groq_client()

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_prompt},
    ]

    for _step in range(MAX_STEPS):
        reply = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=[AVERAGE_TOOL],
            tool_choice="auto",
        )
        message = reply.choices[0].message

        if not message.tool_calls:
            return message.content

        messages.append(_assistant_turn(message))
        for call in message.tool_calls:
            if call.function.name != "calculate_average":
                result = {"error": f"unknown tool {call.function.name!r}"}
            else:
                try:
                    arguments = json.loads(call.function.arguments)
                    result = {"average": calculate_average(**arguments)}
                except (ValueError, TypeError) as exc:
                    # A tool failure is information for the model, not a
                    # crash for the user: report it and let the model
                    # explain or retry with better arguments.
                    result = {"error": str(exc)}
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": call.id,
                    "name": call.function.name,
                    "content": json.dumps(result),
                }
            )

    return "I hit my step limit before reaching a final answer."


if __name__ == "__main__":
    print("--- Should NOT trigger the tool ---")
    print(run_agent("In one sentence, why is the sky blue?"))
    print("\n--- SHOULD trigger the tool ---")
    print(run_agent("What is the average of my quiz scores: 72, 85, 91, 64?"))
