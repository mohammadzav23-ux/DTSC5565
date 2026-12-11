# Assignment 1 — First Agent + Router

**Mohammad Javed — CSCE 5565 Software Engineering**

A small agent that can call one tool, and a router that chooses between
two, both talking to a Groq-hosted model. This is the seed of the
semester project: later assignments add tools (and eventually structured
prompts) to this same loop.

## Layout

| File | What it is |
|---|---|
| `tools.py` | The two tool functions (`calculate_average`, `check_password_strength`), their model-facing descriptions, and the name→function dispatch table. No model code here. |
| `agent.py` | Part 2: single-tool agent (average only), reason → act → observe loop. |
| `router.py` | Part 3: both tools registered; the model routes, a dictionary dispatches. |
| `tests/` | pytest tests for the tools and for the loop (via a scripted fake model — no API key needed). |
| `reflection.md` | Part 5 written reflection. |

## Setup

```bash
uv init            # or use an existing project
uv add groq python-dotenv
uv add --dev pytest
```

Create a `.env` file with your key (it is git-ignored — never commit it):

```
GROQ_API_KEY=your-key-here
```

## Run

```bash
uv run agent.py    # one prompt that skips the tool, one that uses it
uv run router.py   # routes to average, to password check, and to neither
```

## Test (no API key required)

```bash
uv run pytest
```

The loop tests inject a fake model client that plays back scripted
replies, so routing, dispatch, error recovery, and the step limit are
all verified offline. The real Groq client is only constructed when
`GROQ_API_KEY` is set and no client is passed in.
