"""Tests for the agent/router loop using a scripted fake model.

Mohammad Javed — CSCE 5565

The fake client plays back a fixed script of model replies, so we can
verify the loop itself — dispatch, result hand-back, step limit, error
recovery — without a real API key or a nondeterministic model. It does
not prove a real model will choose well; it proves that when a model
chooses, our code does the right thing with the choice.
"""

import json
from types import SimpleNamespace

from agent import run_agent
from router import run_router


def tool_call(name, arguments, call_id="call-1"):
    return SimpleNamespace(
        id=call_id,
        function=SimpleNamespace(name=name, arguments=json.dumps(arguments)),
    )


def reply(content=None, tool_calls=None):
    message = SimpleNamespace(content=content, tool_calls=tool_calls)
    return SimpleNamespace(choices=[SimpleNamespace(message=message)])


class FakeClient:
    """Stands in for the Groq client; records every request it receives."""

    def __init__(self, script):
        self._script = list(script)
        self.requests = []
        self.chat = SimpleNamespace(
            completions=SimpleNamespace(create=self._create)
        )

    def _create(self, **kwargs):
        self.requests.append(kwargs)
        if not self._script:
            raise AssertionError("fake model ran out of scripted replies")
        return self._script.pop(0)


def last_tool_result(fake):
    """The tool message our code sent back on the most recent request."""
    messages = fake.requests[-1]["messages"]
    tool_messages = [m for m in messages if m["role"] == "tool"]
    return json.loads(tool_messages[-1]["content"])


# --- agent.py: single tool -------------------------------------------------


def test_agent_answers_directly_without_tool():
    fake = FakeClient([reply(content="Scattered sunlight looks blue.")])
    assert run_agent("Why is the sky blue?", client=fake) == (
        "Scattered sunlight looks blue."
    )
    assert len(fake.requests) == 1


def test_agent_runs_average_tool_and_reports_result():
    fake = FakeClient(
        [
            reply(tool_calls=[tool_call("calculate_average", {"scores": [72, 85, 91, 64]})]),
            reply(content="Your average is 78.0."),
        ]
    )
    assert run_agent("Average of 72, 85, 91, 64?", client=fake) == (
        "Your average is 78.0."
    )
    assert last_tool_result(fake) == {"average": 78.0}


# --- router.py: two tools --------------------------------------------------


def test_router_dispatches_to_average():
    fake = FakeClient(
        [
            reply(tool_calls=[tool_call("calculate_average", {"scores": [80, 90, 70, 100]})]),
            reply(content="The average is 85.0."),
        ]
    )
    answer = run_router("Average of 80, 90, 70, 100?", client=fake)
    assert answer == "The average is 85.0."
    assert last_tool_result(fake) == {"result": 85.0}
    # Both tools were on the menu the model chose from.
    offered = [t["function"]["name"] for t in fake.requests[0]["tools"]]
    assert offered == ["calculate_average", "check_password_strength"]


def test_router_dispatches_to_password_check():
    fake = FakeClient(
        [
            reply(tool_calls=[tool_call("check_password_strength", {"password": "hunter2"})]),
            reply(content="No — that password is weak."),
        ]
    )
    answer = run_router("Is 'hunter2' a strong password?", client=fake)
    assert answer == "No — that password is weak."
    result = last_tool_result(fake)["result"]
    assert result["rating"] == "weak"
    assert len(result["issues"]) >= 3


def test_router_answers_without_any_tool():
    fake = FakeClient([reply(content="Paris.")])
    assert run_router("Capital of France?", client=fake) == "Paris."
    assert len(fake.requests) == 1


def test_router_survives_unknown_tool_name():
    fake = FakeClient(
        [
            reply(tool_calls=[tool_call("delete_everything", {})]),
            reply(content="I don't have a tool for that."),
        ]
    )
    answer = run_router("Delete everything", client=fake)
    assert answer == "I don't have a tool for that."
    assert "error" in last_tool_result(fake)


def test_router_reports_tool_input_errors_instead_of_crashing():
    fake = FakeClient(
        [
            reply(tool_calls=[tool_call("calculate_average", {"scores": []})]),
            reply(content="I need at least one score to average."),
        ]
    )
    answer = run_router("Average of nothing?", client=fake)
    assert answer == "I need at least one score to average."
    assert "at least one score" in last_tool_result(fake)["error"]


def test_router_stops_at_step_limit():
    looping = [
        reply(tool_calls=[tool_call("calculate_average", {"scores": [1, 2]})])
        for _ in range(10)
    ]
    fake = FakeClient(looping)
    answer = run_router("Loop forever", client=fake)
    assert "step limit" in answer
    assert len(fake.requests) == 5  # MAX_STEPS, not 10
