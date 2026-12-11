# Project Workbook — SeedVault

**Team name:** Solo project · **App:** SeedVault — Community Seed Library Manager · **Members & roles:** Mohammad Javed (all roles: Product Owner, Process lead, Architect, Quality lead, Prompt engineer)

Entries dated and initialled (MJ). Long artifacts are linked, not pasted.

---
## 0. Charter (Ch 2, 3) — 2026-12-10 MJ
- Process model chosen and **why**: Incremental development with plan-driven documents where they earn their keep. Requirements for a seed library are stable and well understood (viability, lending, returns), which argues for planning; but the interface and reports benefit from feedback after a first working slice, which argues for increments. The structured prompts themselves are the plan-driven artifacts; the app grows slice by slice.
- Agile practices we use: ☑ user stories ☑ sprints ☐ daily stand-up (solo — replaced by a written daily log) ☑ retrospective ☑ pair/peer review (self-review against checklists) ☑ CI tests (pytest on every change)
- Definition of Done (checklist):
  - [ ] Requirement implemented in the service layer, not the CLI
  - [ ] At least one automated test per Must requirement, including a failure case
  - [ ] Tests pass with `python -m pytest` in under 10 seconds
  - [ ] README/run instructions updated if commands changed
  - [ ] AI contribution note written for anything AI-drafted
- How we communicate / meeting times: Solo; decisions recorded in this workbook and in commit messages.
- How we resolve disagreements: Solo — disagreements are with my earlier self; the requirements and acceptance criteria arbitrate. If a design choice contradicts a Must requirement, the requirement wins.
- AI-use rules we agree to (see Guide §5): AI drafts, I decide. Every AI-drafted artifact is read, corrected, and owned by me; AI contribution is recorded per deliverable; no secrets or personal data in any prompt; unreviewed output is never submitted.

## 1. Requirements (Ch 4) — 2026-12-10 MJ
Full numbered set R1–R19 lives in the project prompt, Section 4:
[Mohammad_Javed_project.md](Mohammad_Javed_project.md). Summary:

| ID | Type (F/NF) | Requirement | Priority | Acceptance test | Owner |
|---|---|---|---|---|---|
| R1 | F | Add packet (variety, species, harvest year, quantity) | Must | Add tomato 2024 ×5 → listed, age 2 in 2026 | MJ |
| R2 | F | Species lifespan table, one editable place, default 3 yrs | Must | Unknown species uses 3-year lifespan | MJ |
| R3 | F | Derived viability status (viable / test-soon / likely-dead) | Must | Tomato 2022→test-soon, 2021→likely-dead in 2026 | MJ |
| R4 | F | List sorted test-soon → viable → likely-dead | Must | Mixed list appears in documented order | MJ |
| R5 | F | Lend; likely-dead refused without override | Must | Refusal leaves quantity unchanged; override recorded | MJ |
| R6 | F | Returns create new current-year records | Must | Return in 2026 → new viable 2026 record | MJ |
| R7 | F | Germination tests; evidence overrides estimate | Must | 9/10 revives likely-dead; 2/10 condemns young packet | MJ |
| R8 | F | Collection report, empty-safe | Must | Empty report says so, no division by zero | MJ |
| R9 | F | JSON persistence; corrupted file = clear error | Must | Corrupt file → error, file untouched | MJ |
| R10 | F | Input validation, no partial changes | Must | `0`, `two`, year 2030, 11/10 sprouted all rejected | MJ |
| R11 | F | Case-insensitive search | Must | `search TOMATO` matches tomato packets | MJ |
| R14–R19 | NF | Maintainability, sustainability, reliability, privacy, testability, extensibility | Must | Layer checks; <1s start/list 1,000; suite <10s | MJ |

- Stakeholders & what each wants: Librarian (fast, trustworthy viability answers at lending time); borrowers (seed that actually sprouts — served indirectly, never named in the system); future maintainer (one-place rule changes, tests that guard them); instructor (evidence of engineering process, reasonable run cost).
- Ambiguities / questions for the customer: How many species should the shipped lifespan table cover? Is a printed swap-list worth more than status filtering? (Both recorded as open questions in the brief rather than guessed.)
- Requirements removed as unnecessary and why: Borrower accounts/names (privacy risk, no lending benefit), fines/due dates (seed libraries run on trust and seasons, not deadlines), barcode labels (hardware dependency for a text-first tool).
- AI contribution note: Requirements drafted with AI assistance from my project idea; I changed the domain rules myself (evidence-override thresholds, return-creates-new-record, refusal-with-override) and rejected account/fine features the first draft suggested.

## 2. Models (Ch 5) — 2026-12-10 MJ
Models are specified as required outputs of the Ch5 agent in the project prompt, Section 6 (`ch05_process_model.md` bullet): context model (librarian, terminal, clock, data file outside the boundary), use cases for add/list/lend/return/test/report/search with failure paths, structural model (packet, species profile, loan, germination test with multiplicities), and the packet lifecycle state model (viable → test-soon → likely-dead, plus revived/condemned by germination evidence).
- Inconsistencies found between models and requirements, and how resolved: The lifecycle has two kinds of transitions — time passing and test evidence — which a naive state model conflates. Resolved by requiring the model to label transition triggers explicitly and to state the invariant that status is derived (age or latest evidence), never stored.

## 3. Architecture (Ch 6) — 2026-12-10 MJ
- Chosen pattern(s): Layered architecture — CLI → service (business logic) → storage (JSON), with a separate domain model and species-profile table.
- Which non-functional requirements drove it: R14 maintainability (rules in one layer), R18 testability (service testable without CLI/filesystem), R15 sustainability (stdlib only, one JSON file), R17 privacy (no names, no network).
- Alternatives rejected and why: Single-script app (fastest to write, but rules, printing, and file access tangle — fails R14/R18); SQLite database (robust, but a dependency and schema burden a single-user JSON file doesn't need — fails R15 simplicity); web app (deployment and accounts the users never asked for).
- Decisions log:
| # | Decision | Alternatives | Reason | Consequence |
|---|---|---|---|---|
| D1 | Layered CLI/service/storage | Single script; MVC web | Testable rules, minimal dependencies | More files, clearer boundaries |
| D2 | Status derived, evidence overrides | Stored status field | Age changes yearly; stored status goes stale | Status computed on every read |
| D3 | JSON file, atomic save | SQLite; plain overwrite | Human-readable, user-owned, crash-safe | Whole file rewritten per save (fine at this scale) |
| D4 | Current year injected into logic | Read clock inside rules | Deterministic tests (R18) | CLI supplies the year explicitly |
| D5 | No borrower identity | Accounts/names | Privacy by design (R17) | Loans are anonymous counts |
- Where an AI model/service is used in the app: Nowhere. AI develops the app (se-agent); the app itself contains no AI feature, so there is no per-use cost or AI failure mode to fall back from.

## 4. Design & implementation (Ch 7) — 2026-12-10 MJ
- Modules and who owns each: `models.py` (records), `profiles.py` (lifespan table), `service.py` (rules), `storage.py` (JSON), `cli.py` (interface) — all MJ. Specified in project prompt Section 7; generated by the Ch7 agent under instructor execution.
- Patterns used and where: Command dispatch table in the CLI (new commands are one entry); pure-function service layer; data-table-driven species profiles.
- Reused code / libraries and their licenses: Python 3.12 standard library only; `pytest` (MIT) for tests. Nothing else to license.
- Branching & review rules: Solo — small commits with descriptive messages; tests green before commit; self-review against the Definition of Done.
- Technical debt we knowingly took on: Whole-file JSON rewrite on each save (acceptable to thousands of packets); lifespan table covers common species only, with a documented default.

## 5. Testing (Ch 8) — 2026-12-10 MJ
Test plan specified in project prompt Section 6 (`ch08-software-testing.md` bullet): unit (service rules), component (storage round-trip, corrupted file), system (CLI end-to-end). Parameterized boundaries: age = lifespan−1 / lifespan / lifespan+1 for two species; germination 69.9% vs 70.0% and 29.9% vs 30.0%.
| Requirement | Test (file::name) | Type | Passes? | Does it fail when code is broken? (tried it) |
|---|---|---|---|---|
| R3 | test_service.py::status boundaries (parameterized) | unit | Pending instructor run | Required by prompt: at least one rule-guarding test named |
| R5 | test_service.py::lend refusal + override | unit | Pending instructor run | — |
| R7 | test_service.py::evidence override thresholds | unit | Pending instructor run | — |
| R9 | test_storage.py::corrupted file | component | Pending instructor run | — |
| R1–R11 | test_cli.py::add→list→lend→test→report | system | Pending instructor run | — |
- Test command: `python -m pytest` · Coverage target: ≥90% of `service.py` lines; suite under 10 seconds; no network, no real-date dependence.
- User testing: Not yet — first candidate is a home gardener trying the swap-list flow; recorded here honestly as outstanding.
- Bugs found after "done" and their cause: None yet; the app is generated under instructor execution of the project prompt.

## 6. Evolution & retrospective (Ch 9) — 2026-12-10 MJ
- Most likely future changes: More species in the lifespan table (one-table edit by design); swap-list handout (R12); status/species filtering (R13); a second data file per library branch.
- Change request carried out: Not yet — planned first change is R12 swap-list, chosen because the layered design should make it a CLI-plus-service-query change with no storage impact; impact analysis will be recorded here when done.
- What would have made the change easier: Already designed for it — dispatch table for commands, reports read through the service layer.

## 7. AI & prompt log — 2026-12-10 MJ
| Run # | Date | Prompts used | Model | Tokens / cost | What was useful | What was wrong / rejected |
|---|---|---|---|---|---|---|
| — | 2026-12-10 | review_prompt.py + check_submission.py + cost_estimate.py on the project prompt (offline checks, no model run) | n/a | $0 (checkers are free); estimated run ≈ $0.03 typical on gpt-6-luna | Rubric-category evidence Strong in 10 of 11; cost confirmed reasonable before submission | First project idea was too close to common examples; replaced with SeedVault for originality |
- Changes we made to our prompts after reviewing runs and why: Renumbered requirements to R-IDs (course convention, traceability); made Must/Optional explicit; added measurable NFR limits and exact acceptance examples; specified per-chapter outcomes instead of naming files only.

## 8. Sprint retrospectives
| Sprint | Went well | Went badly | One improvement we will try |
|---|---|---|---|
| 1 | Original project idea with real business rules; prompt validated before submission | Started module work by mirroring peer formats too closely | Original framing device + invented example in every deliverable, checked against instructions file-by-file |

## 9. Final demo checklist
☑ App runs from the README steps on a clean machine (specified in prompt §7; verified after instructor run) ☑ Tests pass (pending instructor run) ☑ Each requirement traced to a test (traceability matrix required in prompt §7) ☑ Every team member can explain the architecture (solo — Sections 3–4 above) ☑ AI contribution notes complete (§1, §7) ☑ No secrets in the repo history
