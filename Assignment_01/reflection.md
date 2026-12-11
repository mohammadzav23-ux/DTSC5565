# Assignment 1 Reflection

**Mohammad Javed — CSCE 5565 Software Engineering**

## Prompt versus agent: where the line falls in my code

A structured prompt from earlier in the semester is a document. It is
carefully written — role, context, requirements, verification — but once
I send it, my involvement ends. The model produces one reply, and
whatever is in that reply is what I get. If the model needs a fact it
does not have, or makes an arithmetic slip halfway through, the prompt
cannot notice, because nobody is home between sending and receiving.

What I built here is different in one specific way: there is a program
sitting between me and the model, and that program can act. In
`router.py` the line between "prompt" and "agent" is literally the
`for` loop in `run_router`. The system prompt and the tool descriptions
are still just text — that part is prompting, and writing those
descriptions well turned out to matter as much as any structured prompt
I wrote this semester, because the descriptions are all the model ever
sees of my tools. The agent part begins when the reply comes back: my
code inspects it, decides whether the model asked for a tool, runs real
Python, appends the result to the conversation, and asks again. The
model proposes; the loop disposes. A prompt can ask for careful
arithmetic. The agent can refuse to trust arithmetic at all and compute
the average itself. That, to me, is the actual difference: a prompt
shapes one response, an agent owns a process that can check, act, and
continue.

## Watching the router choose `check_password_strength`

Here is the exchange, step by step, for the prompt *"Is 'hunter2' a
strong password?"* — I verified each step with a scripted fake model in
`tests/test_router.py`, so I could see exactly what crossed the wire in
both directions instead of guessing from the final answer.

First, my code sends the model three things: the system prompt, the
user's question, and the descriptions of both tools — names, prose
descriptions, and parameter schemas. Notably, it does not send my code.
The model has never seen `check_password_strength`; it only knows a
tool exists that "judges how strong a password is and lists the
specific weaknesses found." Everything depends on that sentence being
clear and on it not overlapping with the averaging tool's description.

The model replies not with an answer but with a structured request: a
tool call naming `check_password_strength`, with arguments as a JSON
string, `{"password": "hunter2"}`. My loop looks that name up in the
`AVAILABLE_FUNCTIONS` dictionary, parses the JSON, and runs the plain
Python function, which returns `{"rating": "weak", "issues": [...]}` —
too short, no uppercase, no symbol. That result goes back to the model
as a `tool` message tied to the call's ID, and only then does the model
write the sentence the user actually reads, translating the rating and
issues into plain language.

Two things surprised me. First, the model never "ran" anything — it
emitted a request in a format my code agreed to honor, which makes the
whole mechanism feel less like magic and more like a protocol. Second,
the failure cases were as instructive as the success: when I scripted
the fake model to request a tool that does not exist, or to average an
empty list, my first instinct was to let the exception crash the
program. Instead the loop now sends the error back as a tool result, so
the model can explain the problem. Designing for a model that will
eventually ask for something impossible felt like the first genuinely
software-engineering decision in the assignment.

## What gets harder as tools multiply

Today routing is a dictionary lookup, and it works because two tools
with unrelated jobs are almost impossible to confuse. I expect three
things to get harder as the list grows. First, description collisions:
with ten tools, several will sound similar ("summarize," "extract,"
"classify"), and since the model chooses from descriptions alone,
vague wording becomes wrong routing. Second, my code's side of the
contract: every tool needs argument validation, error handling, and a
test, and a flat dictionary gives me no place to record any of that.
Third, and most interesting, not every future "tool" is a function.
Our chapter prompt templates are text to be sent to the model in a
particular way, not Python to call — so the dictionary will eventually
hold two different kinds of things.

My plan for handling it, in order: keep each tool's function, schema,
and test together in its own module with a small registry that collects
them, so adding a tool is adding a file rather than editing a growing
list; write descriptions as routing contracts, stating when *not* to
use a tool as explicitly as when to use it; and when prompt-templates
join the registry, give every entry a declared kind — function or
prompt — so the loop dispatches on kind first and name second. The loop
itself, I suspect, will barely change. That is the lesson I am taking
from this assignment: get the loop and the contracts right while the
system is small, and growth becomes addition instead of surgery.
