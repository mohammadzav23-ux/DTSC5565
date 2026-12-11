"""Plain tool functions for Assignment 1.

Mohammad Javed — CSCE 5565

These two functions know nothing about language models, APIs, or chat
messages. They take ordinary Python values and return ordinary Python
values, which is exactly why they can be unit-tested directly. The agent
and router modules are the only places that know a model exists.
"""

from __future__ import annotations


def calculate_average(scores):
    """Return the mean of *scores*, rounded to one decimal place.

    Raises ValueError for an empty list (an average of nothing is not
    zero, it is undefined) and TypeError if any entry is not a number.
    Booleans are rejected even though bool is a subclass of int, because
    True/False sneaking into a score list is almost certainly a bug.
    """
    if not scores:
        raise ValueError("calculate_average needs at least one score")
    for value in scores:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise TypeError(f"score {value!r} is not a number")
    return round(sum(scores) / len(scores), 1)


def check_password_strength(password):
    """Rate *password* as weak, moderate, or strong and explain why.

    Returns {"rating": ..., "issues": [...]}. The checks are the usual
    composition rules; they are a floor, not a guarantee — a long
    passphrase of common words can pass every rule here and still be
    guessable, which the reflection discusses.
    """
    if not isinstance(password, str):
        raise TypeError("password must be a string")

    issues = []
    if len(password) < 8:
        issues.append("fewer than 8 characters")
    if not any(ch.islower() for ch in password):
        issues.append("no lowercase letter")
    if not any(ch.isupper() for ch in password):
        issues.append("no uppercase letter")
    if not any(ch.isdigit() for ch in password):
        issues.append("no digit")
    if password.isalnum():
        issues.append("no symbol or punctuation")

    if not issues:
        rating = "strong"
    elif len(issues) <= 2:
        rating = "moderate"
    else:
        rating = "weak"
    return {"rating": rating, "issues": issues}


# --- Tool descriptions the model sees -------------------------------------
# The model never reads the functions above. It reads these descriptions
# and decides, from the wording alone, whether a tool fits the request.
# Keeping the schemas next to the functions means a signature change and
# its description change land in the same edit.

AVERAGE_TOOL = {
    "type": "function",
    "function": {
        "name": "calculate_average",
        "description": (
            "Compute the arithmetic mean of a list of numeric scores, "
            "rounded to one decimal place. Use this whenever the user "
            "asks for an average of numbers instead of estimating it."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "scores": {
                    "type": "array",
                    "items": {"type": "number"},
                    "description": "The numbers to average, e.g. [80, 90, 70].",
                }
            },
            "required": ["scores"],
        },
    },
}

PASSWORD_TOOL = {
    "type": "function",
    "function": {
        "name": "check_password_strength",
        "description": (
            "Judge how strong a password is (weak, moderate, or strong) "
            "and list the specific weaknesses found, such as being too "
            "short or missing a digit. Use this when the user asks "
            "whether a password is good enough."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "password": {
                    "type": "string",
                    "description": "The exact password to evaluate.",
                }
            },
            "required": ["password"],
        },
    },
}

# Name -> function, for dispatching whatever the model asks for.
AVAILABLE_FUNCTIONS = {
    "calculate_average": calculate_average,
    "check_password_strength": check_password_strength,
}
