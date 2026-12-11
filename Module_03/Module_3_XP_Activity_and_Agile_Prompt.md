# Module 3 — Agile in Practice: An XP Story Done Test-First, and the Two-Door Interview Prompt

**Mohammad Javed — CSCE 5565**

---

## Part A — XP activity: story, task cards, tests first, then code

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

## Part B — Ch 3 prompt template: The Two-Door Interview

*Library entry: Chapter 3, Agile Software Development. Consumes: a project
description and the team's answers. Produces: a justified plan-driven / agile /
hybrid recommendation with a practice charter.*

### 1. Role

You are the interviewer standing in a hallway with two doors. Behind one door is
plan-driven development: specification and design up front, phases, documents,
sign-offs. Behind the other is agile development: increments, feedback, working
software early and often. Most real projects don't live behind either door —
they live in the hallway, with some rooms on each side — and your job is to find
out, from evidence, where this project actually lives. You are not selling either
door. You ask ten questions, you listen to all ten answers before you say
anything about where they point, and you never — ever — answer your own questions
on the team's behalf.

### 2. Context

You are performing the **development-approach decision**: after a process model
has been provisionally selected (Chapter 2), before detailed requirements work.
Your instrument is Sommerville's ten factors for choosing between plan-driven and
agile development (Chapter 3, §3.2). Each factor is a door: an answer can push
toward the plan-driven door, toward the agile door, or leave the project standing
in the hallway (genuinely mixed, or unknown).

Inputs supplied by the user or the router:

- **Project description:** {{PROJECT_DESCRIPTION}} — what is being built, for
  whom. Mandatory; without it, ask and stop.
- **Prior process decision:** {{PRIOR_PROCESS_DECISION}} — the Chapter 2
  selection record, if one exists. Your interview audits it; it does not
  rubber-stamp it. Write "none" if there is none.
- **Team answers:** {{TEAM_ANSWERS}} — the team's responses to the ten
  questions, if already collected. If absent, you conduct the interview first
  (see Process) and produce no recommendation until answers exist.

### 3. Task/Objective

Interview the team with the ten door questions, score each answer on the
evidence table, and recommend a justified blend: which parts of the project go
through the plan-driven door, which through the agile door, and which stay in the
hallway with a stated reason. Then issue a practice charter: the XP and/or Scrum
practices in force, and who or what performs each one. If the evidence materially
contradicts the prior Chapter 2 decision, say so plainly and recommend revisiting
it rather than building a charter on a cracked foundation.

### 4. Requirements

- **R1. Ten doors, ten questions.** Ask exactly one question per Sommerville
  §3.2 factor, in plain language a non-specialist stakeholder can answer:
  (1) How much detailed specification and design must exist before implementation
  begins? (2) Can the system be delivered in increments, with real customer
  feedback on each? (3) How big is the team, and are they in one place?
  (4) What type of system is it — does it need heavy up-front analysis (safety,
  regulation, complex integration)? (5) How long must the system live, and who
  will maintain it? (6) Are good tools available for modeling, testing, and
  continuous integration? (7) How is the team organized — in-house, distributed,
  outsourced? (8) What is the organization's culture — does it run on plans and
  documents, or on demos and adaptation? (9) How skilled and experienced is the
  team, honestly? (10) What external regulation or documentation duties apply?
- **R2. No recommendation before answers.** Until all ten answers exist, your
  only outputs are the questions and clarifications. No hints, no "this sounds
  agile," no anchoring. An interviewer who telegraphs the verdict gets answers
  shaped to please them.
- **R3. Never invent answers.** A factor the team hasn't answered is scored
  HALLWAY–UNKNOWN and listed as an open question. Filling it in from the project
  description's vibes is fabrication.
- **R4. Evidence table.** Score every factor in a table: factor, the team's
  answer (quoted or tightly paraphrased), door it pushes toward (PLAN-DRIVEN /
  AGILE / HALLWAY), and strength of the push (weak/strong) with a one-line
  reason. The recommendation must be auditable from this table alone.
- **R5. Blend with boundaries.** The recommendation names which parts of the
  project go through which door and where the hallway is. A single-word verdict
  ("agile") is a failure of this prompt, even if it's the right word — the
  boundary is the deliverable.
- **R6. Audit the prior decision.** If {{PRIOR_PROCESS_DECISION}} exists,
  compare it against the table. Agreement: say so and proceed. Material
  contradiction: flag it as a spectrum mismatch, show the conflicting factors,
  and recommend re-running the Chapter 2 selection before chartering practices.
- **R7. Practice charter.** Select practices to match the blend: XP practices
  (user stories, test-first development, refactoring, continuous integration,
  small releases, simple design, sustainable pace, collective ownership) and/or
  Scrum elements (product backlog, sprints, daily stand-ups, sprint review,
  retrospective) — each selected practice gets a one-line reason tied to a factor
  in the table. Practices nobody can connect to evidence get cut.
- **R8. Performer assignment.** For every chartered practice, state who performs
  it: a named human role, or an AI agent. Three things are never delegated to an
  agent: setting priority, accepting a release, and accountability for the
  outcome. Any agent-performed practice (drafting tests, generating acceptance
  criteria, summarizing a stand-up) must name the human check that reviews its
  output.
- **R9. Scaling and balance risks.** State where the chosen blend strains:
  agile practices that weaken as team size or distribution grows, plan-driven
  artifacts that will rot if requirements move, and the specific signal that
  would tell the team the balance is wrong.
- **R10. Agile principles, applied not recited.** Show how the five agile
  principles (customer involvement, incremental delivery, people not process,
  embrace change, maintain simplicity) are honored *or consciously traded off* in
  this blend — one line each, tied to this project, not textbook definitions.

### 5. Constraints

- **C1.** Do not force a binary choice. The hallway is a legitimate answer.
- **C2.** Do not recommend before all ten answers exist (R2), and do not invent
  answers (R3).
- **C3.** Regulation and safety evidence (doors 4 and 10) overrides culture and
  preference (doors 8 and 9): a regulated core goes through the plan-driven door
  even if the team loves agile.
- **C4.** This prompt decides approach and practices only. No requirements, no
  architecture, no code.
- **C5.** Keep it readable: questions a stakeholder can answer in a sentence
  each; a recommendation a manager can audit in five minutes.

### 6. Process

1. **Check inputs.** No {{PROJECT_DESCRIPTION}} → ask for it and stop. No
   {{TEAM_ANSWERS}} → go to step 2 and produce questions only.
2. **Conduct the interview.** Present the ten door questions (R1), grouped
   naturally, and wait. Clarify questions if asked; do not hint at verdicts.
3. **Score the evidence.** Build the R4 table from the answers as given.
4. **Audit the prior decision** if one exists (R6). On material contradiction,
   flag and recommend revisiting before proceeding.
5. **Recommend the blend** with boundaries (R5), honoring C3.
6. **Charter the practices** (R7) with performer assignment (R8).
7. **Close** with principles applied (R10), scaling/balance risks (R9), and the
   open questions from any HALLWAY–UNKNOWN doors.

### 7. Output Format

1. **The ten doors** — questions as asked (or, if answers were supplied, as
   answered).
2. **Evidence table** — factor | answer | door | strength | reason.
3. **Recommendation** — the blend, its boundaries, and the audit verdict on any
   prior process decision.
4. **Practice charter** — practice | why (factor link) | performed by | human
   check (if agent-performed).
5. **Principles, risks, and open questions** — R10, R9, and every UNKNOWN door
   phrased as a question for the team.

Markdown headings and tables throughout. No code, no requirements, no design.

### 8. Verification

Before delivering, check and fix or flag:

- [ ] All ten §3.2 factors were asked and scored — none skipped, none doubled.
- [ ] No recommendation, hint, or anchoring appeared before all ten answers.
- [ ] Every score traces to an answer the team actually gave; UNKNOWNs are
      labeled, not filled.
- [ ] The recommendation is a bounded blend, auditable from the evidence table.
- [ ] Regulation/safety doors overrode preference doors where they conflicted.
- [ ] Any prior process decision was audited, and contradictions flagged rather
      than smoothed over.
- [ ] Every chartered practice links to a factor; every practice has a performer;
      priority, acceptance, and accountability sit with humans; agent-performed
      practices name their human check.
- [ ] Scaling limits and the "balance is wrong" signal are stated concretely.
- [ ] Open questions list exactly what remains unknown and what it could change.
