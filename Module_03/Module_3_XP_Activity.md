# Module 3 — XP Activity: Greenhouse Raised-Bed Watering Advisor

**Mohammad Javed — CSCE 5565**

---

Story, task cards, tests first, then code — following the Module 3 XP follow-along.

### The story

> **As a gardener, I want to know how many liters of water to give each raised
> bed based on its area and how dry its soil is, and be warned if any bed's
> share — or the whole garden's share — exceeds my rain tank's daily limit, so I
> don't promise the plants water the tank doesn't have.**

I picked this story because it is small enough to finish in one sitting but has
real arithmetic, a real edge case (the tank), and a judgment call hiding inside
it (how dry is "dry," and how much water does dry soil actually need?) — exactly
the kind of story XP's practices are built to expose early.

### Story analysis

- **Who the user is:** one gardener with a few raised beds and a rain tank with a
  daily draw limit. Not a farm, not an irrigation company — no accounts, no
  scheduling, no weather API.
- **Normal case:** beds of a few square meters, dryness between 0 (just rained)
  and 1 (bone dry), total water comfortably inside the tank limit. The answer is
  a per-bed liter amount and no warnings.
- **Edge cases:** one huge thirsty bed that alone exceeds the tank; several
  modest beds that each fit but together exceed it; dryness values outside
  0–1 (a sensor or a typo saying 1.4); zero or negative bed area; a tank limit
  of zero.
- **The hidden judgment call:** the conversion from dryness to liters. I encoded
  a rule of thumb — a fully dry bed needs 5 liters per square meter, scaling
  linearly with dryness — as a named constant, so when a real gardener tells me
  the number is wrong, it changes in exactly one place. The story doesn't
  specify this number; XP would surface that in conversation with the customer
  rather than letting me bury it in arithmetic.

### Task cards

**Task 1 — Per-bed allocation.**
Given a list of beds (name, area in m², dryness 0–1), compute liters per bed as
`area × dryness × 5.0`, rounded to two decimals. *Done when:* a 4 m² bed at
dryness 0.5 gets 10.0 L and a 2 m² bed at dryness 1.0 also gets 10.0 L.

**Task 2 — Tank-limit warnings.**
Compare each bed's allocation, and the total, against the tank's daily limit.
Warn by name if a single bed exceeds it; warn about the total if the sum exceeds
it even when no single bed does. *Done when:* both warning situations are
produced and the comfortable case produces no warnings.

**Task 3 — Reject nonsense input.**
Dryness outside 0–1, non-positive area, or a non-positive tank limit raise
`ValueError` with a message naming the bed/field. *Done when:* dryness 1.4 is
rejected instead of silently watering at 140%.

### Tests first (written before the implementation)

```python
import pytest
from watering import plan_watering

def test_liters_scale_with_area_and_dryness():
    # Arrange
    beds = [{"name": "Tomatoes", "area_m2": 4.0, "dryness": 0.5},
            {"name": "Herbs", "area_m2": 2.0, "dryness": 1.0}]
    # Act
    plan = plan_watering(beds, tank_limit_liters=100.0)
    # Assert
    assert plan["allocations"] == {"Tomatoes": 10.0, "Herbs": 10.0}
    assert plan["warnings"] == []

def test_warns_when_one_bed_exceeds_tank_limit():
    # Arrange
    beds = [{"name": "Melons", "area_m2": 30.0, "dryness": 1.0}]
    # Act
    plan = plan_watering(beds, tank_limit_liters=100.0)
    # Assert
    assert plan["allocations"]["Melons"] == 150.0
    assert any("Melons" in w and "tank" in w.lower() for w in plan["warnings"])

def test_warns_when_total_exceeds_tank_even_if_no_single_bed_does():
    # Arrange
    beds = [{"name": "A", "area_m2": 12.0, "dryness": 1.0},
            {"name": "B", "area_m2": 12.0, "dryness": 1.0}]
    # Act
    plan = plan_watering(beds, tank_limit_liters=100.0)
    # Assert
    assert plan["total_liters"] == 120.0
    assert any("total" in w.lower() for w in plan["warnings"])

def test_rejects_dryness_outside_zero_to_one():
    # Arrange
    beds = [{"name": "Peppers", "area_m2": 3.0, "dryness": 1.4}]
    # Act / Assert
    with pytest.raises(ValueError):
        plan_watering(beds, tank_limit_liters=50.0)
```

Writing the tests first forced two decisions before any implementation existed:
the return shape (`allocations` / `total_liters` / `warnings`), and the fact that
"exceeds the tank" is really *two* different warnings — one bed hogging the tank
is a different conversation with the gardener than the whole garden being thirsty.
I might not have separated those if I'd coded first and tested after.

### Implementation

```python
"""Greenhouse raised-bed watering planner.

Rule of thumb encoded here: a fully dry bed (dryness = 1.0) needs
5 liters per square meter; the amount scales linearly with dryness.
"""

LITERS_PER_M2_AT_FULL_DRYNESS = 5.0


def plan_watering(beds, tank_limit_liters):
    if tank_limit_liters <= 0:
        raise ValueError("tank_limit_liters must be positive")
    allocations = {}
    warnings = []
    for bed in beds:
        area = bed["area_m2"]
        dryness = bed["dryness"]
        if area <= 0:
            raise ValueError(f"{bed['name']}: area_m2 must be positive")
        if not 0.0 <= dryness <= 1.0:
            raise ValueError(f"{bed['name']}: dryness must be between 0 and 1")
        liters = round(area * dryness * LITERS_PER_M2_AT_FULL_DRYNESS, 2)
        allocations[bed["name"]] = liters
        if liters > tank_limit_liters:
            warnings.append(
                f"{bed['name']} alone needs {liters} L, more than the "
                f"tank's daily limit of {tank_limit_liters} L."
            )
    total = round(sum(allocations.values()), 2)
    if total > tank_limit_liters and not warnings:
        warnings.append(
            f"Total watering {total} L exceeds the tank's daily limit "
            f"of {tank_limit_liters} L."
        )
    return {"allocations": allocations, "total_liters": total, "warnings": warnings}
```

### Actual test run

Run with pytest against the implementation above:

```
....                                                                     [100%]
4 passed in 0.01s
```

All four tests pass. (Honest note: this proves the code matches the tests I
wrote — it does not prove 5 L/m² is the right amount of water for a tomato bed.
That number needs a gardener, not a test suite.)

### Evaluation — the spec-vs-meaning gap

The tests verify the *specification I invented*, and the most important part of
the story — whether the watering amounts are actually good for plants — is
precisely the part no test can check. Test-first development protected me from
coding the arithmetic wrong and forced the two-warning distinction into the
open, but it cannot protect me from solving the wrong problem confidently. That
gap between "passes the tests" and "means what the user needed" is why XP pairs
test-first with an on-site customer: the tests guard the code, the customer
guards the meaning.

### Debrief — why XP here, and where Scrum would (and wouldn't) help

This activity is XP-shaped because the risk was in the *engineering*: unclear
arithmetic, an unexamined edge case, a hidden constant. XP's test-first practice
attacked exactly that risk, in minutes, with no ceremony. Scrum would have added
a backlog, a sprint, and a stand-up around a 30-line function — management
structure solving a coordination problem I didn't have, working solo on one
story. Scrum earns its keep when many people and many stories need ordering and
a shared cadence; XP earns its keep when the code itself is where the uncertainty
lives. Knowing which problem you actually have is the real Module 3 lesson.

---
