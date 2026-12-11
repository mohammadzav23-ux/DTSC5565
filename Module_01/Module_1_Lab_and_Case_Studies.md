# Module 1 — Fork It, Run It, Question It: Lab Log and Case-Study Field Notebook

**Mohammad Javed — CSCE 5565**

---

## Part A — Lab 1: what I did, and what it made me notice

### My run log

I worked through the lab on my own GitHub account, **mohammadzav23-ux**:

1. Forked `gitmystuff/iris-classifier` into my account:
   <https://github.com/mohammadzav23-ux/iris-classifier>
2. Turned on GitHub Pages for the fork (Settings → Pages → Deploy from a branch →
   branch `main`, folder `/docs`), which published the in-browser runner at:
   <https://mohammadzav23-ux.github.io/iris-classifier/>
3. Pointed the runner page at my fork by entering my username and loading the repo,
   so it was executing *my* copy of the code, not the instructor's original.
4. Ran **main.py** from the page — the modular classifier trained and reported its
   results in the browser, no local Python install involved.
5. Ran **pytest** from the same page — the suite against the `iris_classifier/`
   modules passed.
6. Opened `exploration.ipynb` side by side with `iris_classifier/` (`data.py`,
   `model.py`, `evaluate.py`, `predict.py`) and `tests/` to compare the two shapes
   of the same logic before answering the reflection questions below.

The part that stuck with me was step 3. Until I pointed the page at my fork, I was
just watching someone else's software run. The moment it loaded my copy, every
result on that page became *my* responsibility — if it broke, it broke in code I
owned. That small switch is basically the whole course in miniature.

### Reflection 1 — Changing the data split: notebook vs. modules

In the notebook, changing how the data is split is a treasure hunt. The split ratio,
the random seed, and the shuffling might be set in one cell, but cells below it
quietly depend on the *shape* of what came out — a feature matrix with a certain
number of rows, a test set a later cell assumes is stratified, an accuracy number
printed three cells down that only makes sense for the old split. Nothing in a
notebook tells you which cells are downstream of your change, and because cells can
be run out of order, the notebook can even show you results that no longer
correspond to any single consistent run. I would have to re-read essentially the
whole notebook and re-run it top to bottom, then eyeball every output to convince
myself nothing silently shifted.

In the modular version, the split lives in one place — `data.py` — behind a
function with a name and a return value. Changing the split means editing that
function and then asking two precise questions: does anything that *calls* this
function care about the change (the interface), and do the tests for `data.py`
still pass? The blast radius of the change is drawn for me by the module
boundaries instead of being something I have to reconstruct from memory. That is
the difference between "I hope I checked everything" and "here is the list of
things that could possibly be affected."

### Reflection 2 — What `tests/test_model.py` buys that re-running the notebook doesn't

Re-running a notebook top to bottom proves one thing: the notebook didn't crash
*this time, in this order, with this data*. It says nothing about whether the
model code is correct, because in the notebook the model is tangled up with data
loading, plotting, and whatever state earlier cells left behind. If the accuracy
number changes after my edit, I can't tell whether I improved the model, broke
the split, or just got a luckier shuffle.

`test_model.py` checks `model.py` *in isolation*: it feeds the model code known
inputs and asserts known outputs, with no notebook state, no file reading, and no
randomness I didn't control. That buys three things. First, **localization** — a
failure points at the model, not at "something in the last forty cells." Second,
**repeatability** — the test gives the same verdict every run, in seconds, so I
can run it after every small change instead of saving up changes and dreading the
big re-run. Third, **permission to refactor** — I can rewrite the inside of
`model.py` freely, and as long as the isolated tests stay green, I have evidence
the behavior other code depends on didn't move. A notebook re-run is a smoke
signal; an isolated test is a contract.

### Reflection 3 — Generic vs. customized: who owns "done"?

This iris repo is a **generic product**. The instructor (the developer) built it
once, for a whole class of users — every student who forks it — and the developer
decides what it does, what counts as a bug, and when a new version is finished. I
can fork it and change my copy, but the product itself answers to its maker, not
to me; nobody asked me for requirements before writing `model.py`.

Our semester project is the opposite: a **customized product**, built for a
specific customer with specific needs, where the customer owns the definition of
the problem. That flips who decides "done." For a generic product, "done" is a
developer's judgment call — the features we planned are in, quality is acceptable,
ship it. For a customized product, "done" is the *customer's* verdict: the system
does what they needed, in their environment, well enough that they'll accept it.
We don't get to declare victory because our code is elegant; if the customer
can't use it, it isn't done. Practically, that means requirements and acceptance
criteria have to be negotiated with the customer up front, and "finished" is
something we demonstrate to them, not announce to ourselves.

---

## Part B — Case-study field notebook

I treated each Sommerville case study like a site visit: what data would actually
be lying around, what would be broken about it, and what question could I honestly
answer with it. Notes below, one entry per system.

### Entry 1 — Insulin Pump Control System

A safety-critical embedded system: a blood-sugar sensor feeds a controller that
calculates insulin doses and drives a micro-pump. If this system is wrong, a
person is harmed, so every data decision here is conservative.

- **Data Used.** Timestamped glucose readings from the sensor (roughly every few
  minutes), the dose history the pump actually delivered (basal rate changes and
  bolus amounts), reservoir level, battery state, sensor calibration events, meal
  announcements and carbohydrate estimates entered by the user, exercise/activity
  flags, and alarm/override events where the user or the safety limits intervened.
  I'd also want device metadata: sensor age (hours since insertion), firmware
  version, and error codes from the pump motor.
- **Data Cleaning.** The dangerous dirt here is not missing values in a spreadsheet
  sense — it's *plausible-looking wrong values*. Sensors drift as they age, drop
  out during compression (sleeping on the sensor), and produce spikes that are
  physically impossible (glucose cannot jump 150 mg/dL in five minutes). I'd apply
  physiological rate-of-change limits to flag impossible jumps, mark dropout gaps
  explicitly rather than interpolating across them (interpolating invents a
  patient state that never existed), align sensor timestamps with dose timestamps
  after clock drift, and quarantine readings taken during the sensor warm-up
  window. Anything I remove gets logged, because in a medical device "we deleted
  some readings" is a statement someone may have to defend.
- **EDA.** First look: glucose traces plotted against delivered doses over full
  days, to see whether the controller's behavior even *looks* sane. Then
  distributions of glucose by time of day (dawn phenomenon shows up as a morning
  rise), sensor-vs-reference error as a function of sensor age, and how often the
  safety limits clamped a calculated dose — a controller that is constantly being
  overruled by its own guardrails is telling you something.
- **Feature Engineering.** Rate of change of glucose (mg/dL per minute) and its
  recent acceleration; insulin-on-board (active insulin remaining from previous
  doses, decaying over ~4 hours); time since last meal announcement and estimated
  carbs still absorbing; rolling variability (coefficient of variation over the
  last 6 hours); sensor age; and a binary "in the danger corridor" flag for
  glucose below 90 and falling.
- **Target Variables.** *Continuous:* glucose value 30 minutes ahead — the
  forecast the controller implicitly needs. *Discrete:* will a hypoglycemic event
  (glucose < 70 mg/dL) occur in the next 60 minutes, yes/no.
- **Modeling & Evaluation.** For the forecast, a regularized regression or
  gradient-boosted model on the engineered features, judged by RMSE *weighted
  asymmetrically*: under-predicting a fall toward hypoglycemia is far worse than
  over-predicting one, so errors on the low side get multiplied in the loss. For
  the hypo alarm, a classifier judged by recall at a fixed false-alarm budget —
  say, sensitivity at no more than one false alarm per patient-day — because an
  alarm that cries wolf gets disabled by the user, and a disabled alarm protects
  nobody. Plain accuracy would be a dishonest metric here: hypos are rare, so a
  model that never alarms looks "accurate" while being useless.

### Entry 2 — Mentcare (Mental Health Patient Management System)

A records system used across hospitals, clinics, and community centers to manage
mental-health patient care and produce management reports. The data is sensitive,
the users are busy clinicians, and the records were written by many hands.

- **Data Used.** Patient demographics (age band, gender, region — handled under
  strict privacy rules), referral source and date, diagnosis codes, appointment
  history (booked, attended, cancelled, no-show), care-team assignments,
  medication records, risk assessments, crisis/episode events, discharge and
  readmission dates, and the free-text clinical notes that accompany most of it.
  Operationally I'd also capture which site and which clinician created each
  record, because data quality in Mentcare is a *site* property as much as a
  patient property.
- **Data Cleaning.** Expect duplicate patient records when someone is referred to
  two clinics, inconsistent diagnosis coding between sites (same condition, three
  code spellings), dates entered in mixed formats, and appointments recorded as
  "attended" by default when nobody updated them. I'd deduplicate on
  privacy-preserving record linkage rather than raw identifiers, map diagnosis
  codes to one canonical list with an audit table of every mapping, and treat
  suspiciously perfect attendance at a site as a data-entry artifact to
  investigate, not a success story. Free text needs de-identification before any
  analysis touches it.
- **EDA.** Patient flow first: referral → first appointment wait times by site,
  no-show rates by clinic and appointment type, caseload per clinician over time.
  Then record completeness: which fields are blank, where, and since when — a
  field that went blank at one site in March usually means a form changed, not
  that patients changed.
- **Feature Engineering.** Days since referral; number of previous no-shows;
  time since last contact with any service; number of distinct sites involved in
  the patient's care (fragmentation is itself a risk signal); recent crisis-event
  count in a rolling 90-day window; medication change in the last 30 days;
  distance/travel burden from patient's region to clinic.
- **Target Variables.** *Continuous:* days from referral to first attended
  appointment (a service-quality number managers actually argue about).
  *Discrete:* will this patient disengage — no attended contact in the next 90
  days despite an open care plan?
- **Modeling & Evaluation.** For wait time, a quantile regression (predict the
  median and the 90th percentile, because the tail is where harm lives) judged by
  pinball loss and calibration of the 90th percentile. For disengagement, a
  classifier judged by precision at a fixed outreach capacity: the care team can
  only chase, say, the 50 highest-risk patients a week, so what matters is how
  many of *those 50* truly would have disengaged. I would also audit both models
  for fairness across sites and demographic groups before anyone acts on them —
  a model that quietly deprioritizes one clinic's patients is a policy decision
  disguised as math.

### Entry 3 — Wilderness Weather Station

Remote, solar-powered sensor stations reporting temperature, pressure, wind, and
rainfall, managing their own power and reporting their own health. Nobody visits
these stations often, so the data has to confess its own problems.

- **Data Used.** Per-station time series: air temperature, barometric pressure,
  wind speed and direction, rainfall accumulation, humidity; plus the station's
  self-report — battery voltage, solar panel output, internal enclosure
  temperature, transmission success/failure, and sensor error flags. Station
  metadata matters too: altitude, coordinates, installation date, sensor model,
  and last maintenance visit.
- **Data Cleaning.** Classic field-instrument dirt: stuck sensors reporting the
  same value for days, spikes from electrical interference, rain gauges clogged
  with debris reporting zero through a storm, clocks drifting between
  transmissions, and gaps when the battery died in a dark week. My rules: range
  checks per variable (pressure has physical limits), step-change checks
  (temperature doesn't move 20 °C in ten minutes), flatline detection, and
  cross-station comparison — if five neighboring stations saw rain and one
  reported exactly zero, the zero is the suspicious one. Gaps stay gaps; I would
  not interpolate across a multi-day outage and pretend the station was watching.
- **EDA.** Diurnal cycles first (does temperature peak when it should?), then
  battery voltage against solar input to find stations slowly dying, agreement
  between neighboring stations, and a missingness map — which stations go silent,
  in which months, for how long. The health data gets as much attention as the
  weather data, because a dead station produces a very convincing record of
  nothing happening.
- **Feature Engineering.** Pressure tendency (change over 3 and 6 hours — the
  classic storm signal); dew-point spread; wind run (accumulated wind over 24h);
  rainfall intensity vs. accumulation; battery charge trend and days-of-power
  remaining estimate; time since last successful transmission; deviation of each
  station's reading from its neighbors' median.
- **Target Variables.** *Continuous:* temperature (or rainfall amount) at a
  station 6 hours ahead. *Discrete:* will this station go silent in the next
  14 days (a maintenance-dispatch decision)?
- **Modeling & Evaluation.** For weather, I would benchmark any model against two
  dumb baselines first — persistence ("same as now") and climatology ("average
  for this date and hour") — and only keep a model that beats both, judged by MAE
  per station so one easy valley station can't hide failure on the ridge. For
  station failure, a classifier on the health features judged by recall at a
  dispatch budget: a maintenance trip is expensive, so the question is how many
  of the stations we *do* visit were actually about to die, and how many deaths
  we missed entirely.

### Entry 4 — iLearn (Digital Learning Environment)

A learning platform where students access materials, submit work, and get
feedback, and instructors track progress. The data is abundant, clicky, and very
easy to misread as "learning."

- **Data Used.** Enrollment and course structure (modules, deadlines, assessment
  weights); student activity events (resource views, video play/pause/completion,
  quiz attempts with per-question responses and timestamps); submission records
  (on time, late, resubmitted); grades and feedback turnaround; discussion forum
  posts; and support-ticket/help requests. Session metadata (device type, time of
  day) is useful operationally but should be handled carefully — it describes
  students' lives, not just their studying.
- **Data Cleaning.** Clickstream data lies by volume: a video "watched" at 2×
  speed in a background tab, a resource opened twelve times because the link was
  broken, timestamps in three time zones, test accounts and instructor previews
  mixed into student events. I'd sessionize events with an inactivity gap, cap
  implausible watch durations at the video's actual length, remove staff/test
  accounts, normalize all timestamps to the course time zone, and treat
  zero-activity weeks during holidays as calendar, not disengagement.
- **EDA.** Engagement curves across the term (the week-3 cliff is real), which
  resources get re-opened right before assessments, quiz question difficulty and
  discrimination (a question everyone gets wrong is usually a bad question, not a
  bad cohort), and the relationship between *timing* of study (spaced vs.
  all-the-night-before) and outcomes.
- **Feature Engineering.** Days since last meaningful activity; proportion of
  released materials opened; quiz attempt trajectory (improving/flat/declining);
  submission lateness pattern; forum participation (posts vs. lurking); spacing
  index — how distributed study sessions are across days; help-seeking latency
  (time between getting stuck on a quiz and asking for help).
- **Target Variables.** *Continuous:* final course grade (or next assessment
  score). *Discrete:* at-risk flag — will this student fail or withdraw by end
  of term?
- **Modeling & Evaluation.** Grade prediction with a regularized regression,
  judged by MAE *and* by whether errors are symmetric across student groups.
  At-risk classification judged by recall at an intervention capacity (advisors
  can only contact so many students), with an explicit false-positive cost:
  telling a thriving student they're "at risk" is not a neutral act. I'd also
  insist on a leakage audit — features must only use data available at prediction
  time, because a model that "predicts" failure using the final exam score is a
  magic trick, not a tool.

### Takeaway — where data work meets Chapter 1

Working through these four systems, the pattern I keep seeing is that the data
problems *are* software engineering problems wearing different clothes. The
insulin pump's sensor drift is a dependability problem; Mentcare's duplicate
records are a maintainability problem that will outlive every clinician who
created them; the weather station's silent failures are an efficiency-and-trust
problem (data you can't trust is worse than no data); iLearn's clickstream is an
acceptability problem, because a system students experience as surveillance will
be gamed or abandoned. Chapter 1's attributes of good software —
maintainability, dependability and security, efficiency, acceptability — turn out
to be exactly the questions I should ask about a dataset before I model it: Can
someone else maintain this pipeline? Can we depend on these numbers? Are we
wasting resources collecting what we don't use? Will the people inside this
system accept what we're doing with their data? A model is only as good as the
engineering discipline around the data feeding it, and that discipline is what
this course is really teaching.
