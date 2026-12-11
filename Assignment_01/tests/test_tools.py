"""Tests for the two tool functions as plain functions.

Mohammad Javed — CSCE 5565

No model, no network, no API key: if a tool computes the wrong answer,
these tests say so in milliseconds. Whether the *model* picks the right
tool is a separate question, covered in test_router.py with a fake.
"""

import pytest

from tools import calculate_average, check_password_strength


# --- calculate_average ----------------------------------------------------


def test_average_of_exam_scores():
    assert calculate_average([80, 90, 70, 100]) == 85.0


def test_average_rounds_to_one_decimal():
    assert calculate_average([72, 85, 91, 64]) == 78.0
    assert calculate_average([1, 2, 2]) == 1.7


def test_average_of_one_score_is_itself():
    assert calculate_average([42]) == 42.0


def test_average_rejects_empty_list():
    with pytest.raises(ValueError):
        calculate_average([])


def test_average_rejects_non_numbers():
    with pytest.raises(TypeError):
        calculate_average([80, "ninety", 70])


# --- check_password_strength ----------------------------------------------


def test_hunter2_is_weak():
    result = check_password_strength("hunter2")
    assert result["rating"] == "weak"
    assert "fewer than 8 characters" in result["issues"]


def test_strong_password_has_no_issues():
    result = check_password_strength("Tr0ub4dor!X9")
    assert result["rating"] == "strong"
    assert result["issues"] == []


def test_moderate_password_names_its_gaps():
    result = check_password_strength("Password1")  # long enough, no symbol
    assert result["rating"] == "moderate"
    assert result["issues"] == ["no symbol or punctuation"]


def test_password_must_be_a_string():
    with pytest.raises(TypeError):
        check_password_strength(12345678)
