# Module 1 Case Study Worksheet — Data Science Meets Software Engineering

Mohammad Javed — CSCE 5565

Companion to Sommerville, *Software Engineering*, Chapter 1 (Introduction). For each of the four course case studies, this worksheet works through the system the way a data scientist assigned to the project would: what data exists, what is wrong with it, what to look at first, what features to build, what could be predicted, and how success would be measured.

---

## Case Study 1: Insulin Pump Control System

An embedded, safety-critical system: a blood-glucose sensor feeds readings to a controller, which calculates an insulin dose and signals a micro-pump to deliver it. The patient sets safety limits (maximum single dose, maximum daily dose) that the controller must never exceed.

**Data Used — what raw data would this system generate or collect?**
The core stream is timestamped blood-glucose readings from the sensor (typically every 5–10 minutes), together with every dose the pump delivers: basal rate over time, bolus amounts, and the time of each delivery. Around that stream sit the inputs to the dose calculation — the patient's safety limits, insulin sensitivity factor, carbohydrate ratio, and any manually entered carbohydrate intake or exercise notes. The system also generates its own health data: sensor calibration events, battery level, reservoir volume remaining, alarm events, and error codes when a reading is rejected as implausible. Finally, the clinical record provides context: HbA1c results, hypoglycaemic episodes, hospital visits, and demographic factors such as age and weight.

**Data Cleaning — what problems would you expect, and how would you address them?**
Sensor data is noisy: expect spikes from sensor compression or interference, dropouts when the sensor loses contact, and drift as the sensor ages. Readings must be range-checked against physiologically possible glucose values and rate-checked, because real glucose cannot change faster than a known bound; violations are flagged, not silently deleted, since in a safety-critical system a discarded reading is itself evidence. Timestamps need care — clock drift, duplicate records after a reconnect, and out-of-order delivery when the pump syncs. Dose records must be reconciled against reservoir volume so a commanded dose that was not actually delivered (occlusion, empty reservoir) is not treated as given. Every cleaning rule would be logged and versioned, because a regulator may ask exactly why any reading was excluded.

**Exploratory Data Analysis — what would you look at first?**
First, simple integrity checks: reading frequency over time, gap lengths, and the proportion of rejected readings per patient and per sensor age. Then the glucose distribution itself — time in range (70–180 mg/dL), time below range, and how those vary by time of day, which reveals the dawn phenomenon and post-meal excursions. I would plot glucose traces against dose events to see the lag between delivery and effect, and check autocorrelation to understand how far ahead the signal is predictable. Alarm frequency and false-alarm patterns matter too, because alarm fatigue is a known safety risk.

**Feature Engineering & Selection — what derived features might be predictive?**
Rate of change of glucose over the last 15, 30, and 60 minutes is more predictive than the level alone. Insulin on board (active insulin remaining from previous doses, using a decay curve) is essential context for any dose decision. Other strong candidates: time since last bolus, cumulative dose in the last 4 hours, carbohydrate intake in the last 2 hours, time-of-day cyclical features, recent glucose variability (standard deviation over a rolling window), and sensor age as a data-quality feature. Feature selection would favour a small, physiologically interpretable set — in this domain a feature nobody can explain is a liability.

**Potential Target Variables**
- *Continuous:* blood glucose 30 minutes ahead (mg/dL) — the forecast the controller effectively needs.
- *Discrete:* whether a hypoglycaemic event (glucose below 70 mg/dL) will occur within the next hour — a yes/no alarm decision.

**Data Modeling & Evaluation — what models, what metric, and why?**
For the forecast, I would start with a physiological/ARIMA-style time-series baseline and compare against gradient-boosted trees or a small recurrent model, always per-patient or with patient-level calibration because insulin sensitivity varies enormously. The metric cannot be plain RMSE: under-predicting a fall into hypoglycaemia is far more dangerous than over-predicting one, so errors should be weighted asymmetrically, penalising predictions that miss low-glucose excursions most heavily. For the event classifier, recall at a fixed false-alarm rate is the honest metric — a missed hypo can kill, but an alarm every hour will be switched off. Evaluation must use time-based splits (train on the past, test on the future) and patient-level splits, never random row splits, which would leak the future into training.

---

## Case Study 2: Mentcare (Mental Health Patient Management System)

A distributed information system used across hospitals, clinics, and community centres to maintain records for patients receiving treatment for mental-health problems, generate management reports, and monitor patients who may be a danger to themselves or others.

**Data Used — what raw data would this system generate or collect?**
The record for each patient includes demographics, diagnosis history, treatment plans, prescribed medication with dosage and changes, appointment attendance, clinical notes from consultations, risk assessments, and referrals between services. The system also records who accessed or edited each record (an audit trail, essential for confidentiality), which clinic or team is responsible for the patient, and management data such as caseloads per clinician and waiting times. Because care is delivered in several places, the same patient may have partial records created at different sites that must be reconciled into one view.

**Data Cleaning — what problems would you expect, and how would you address them?**
Expect inconsistent coding: the same diagnosis recorded with different codes or free-text variants at different clinics, medication names spelled several ways, and dates entered in different formats. Duplicate patient records are a serious problem — the same person registered twice at two sites — so record linkage (matching on name, date of birth, and identifiers, with human review of uncertain matches) is required before any analysis. Clinical notes are unstructured text with abbreviations and typos; they need normalisation and careful handling because they contain the most sensitive information in the system. Missing data is rarely random: a patient who stops attending generates no new records precisely when risk may be rising, so missingness itself must be modelled rather than imputed away. All cleaning must respect access controls — a data scientist should work on de-identified extracts, with re-identification possible only through authorised clinical channels.

**Exploratory Data Analysis — what would you look at first?**
Data completeness first: which fields are populated, by site, and how that changes over time — a site that stops recording risk assessments is a finding in itself. Then patient flow: referral sources, time from referral to first appointment, attendance and dropout patterns, and how caseload is distributed across clinicians. I would examine medication change frequency, the interval between appointments by diagnosis group, and how often risk flags are raised and later cleared. Any breakdown by demographic group must be handled carefully to detect unequal treatment without exposing small, identifiable subgroups.

**Feature Engineering & Selection — what derived features might be predictive?**
Time since last contact and change in appointment frequency are strong behavioural signals. Others: number of missed appointments in the last 90 days, recent medication changes, number of distinct services involved in a patient's care, days since last risk assessment, trend in standardised outcome scores where recorded, and whether the responsible clinician has changed recently. Features drawn from free-text notes (for example, sentiment or keyword indicators) are possible but ethically fraught and hard to validate; I would prefer structured, explainable features that a clinician can sanity-check. Features that act as proxies for protected characteristics should be excluded even if predictive.

**Potential Target Variables**
- *Continuous:* days until the patient's next attended appointment (or length of the current episode of care).
- *Discrete:* whether the patient disengages from treatment (no contact for a defined period, e.g. 90 days) within the next quarter.

**Data Modeling & Evaluation — what models, what metric, and why?**
For disengagement, an interpretable model first — logistic regression or a shallow decision tree — because clinicians must understand and trust any flag attached to a patient; gradient boosting can be a challenger but must justify its opacity. The metric should reflect the intervention: precision at a manageable caseload (if the team can follow up 20 patients a week, how many of the top 20 flagged actually disengage?) matters more than overall accuracy on an imbalanced outcome, and calibration matters because a risk score will be read as a probability. Fairness checks across demographic groups are part of evaluation, not an afterthought: a model that systematically under-flags one group will misdirect care. Above all, the model supports clinical judgement; it must never automatically trigger coercive action, and its errors must be reviewable by the responsible clinician.

---

## Case Study 3: Wilderness Weather Station

A network of remote, solar-powered stations that collect temperature, pressure, wind, and rainfall data, manage their own power budget, and report equipment health back to a base station. Stations may be unreachable for months and communicate over low-bandwidth links.

**Data Used — what raw data would this system generate or collect?**
Each station produces timestamped sensor readings: air temperature, barometric pressure, wind speed and direction, rainfall accumulation, humidity, and possibly solar radiation and soil temperature. Just as important is the engineering telemetry: battery voltage, charge current, solar panel output, internal enclosure temperature, transmission success/failure, and sensor self-test results. Metadata completes the picture — station location, altitude, sensor types and calibration dates, firmware version — without which readings from different stations cannot be compared.

**Data Cleaning — what problems would you expect, and how would you address them?**
Remote sensors fail in characteristic ways: stuck-at values when a sensor freezes or a cable breaks, spikes from electrical interference, slow drift as calibration ages, and physically impossible values (negative rainfall, wind direction outside 0–360°). Gaps are normal — power saving, failed transmissions, winter darkness — and must be represented as gaps, not zeros. Cleaning therefore combines range checks, rate-of-change checks, cross-sensor consistency (pressure and temperature should move plausibly together), and comparison with neighbouring stations. Because bandwidth is scarce, some cleaning happens on the station itself (rejecting impossible readings before transmission) and the rest at the base; the rules must be consistent in both places and every rejection counted, since a rising rejection rate is an early warning of hardware failure.

**Exploratory Data Analysis — what would you look at first?**
Availability and data-quality dashboards first: uptime per station, gap patterns against season and battery voltage, and rejection rates per sensor. Then the weather itself: diurnal and seasonal cycles, distributions per station, and spatial correlation between stations — how far apart can two stations be before their readings decorrelate? I would look at extremes specifically (storm events, pressure drops) because those are both the most valuable data and the most likely to contain sensor artefacts. Power data deserves its own look: does battery voltage predict next-day data loss?

**Feature Engineering & Selection — what derived features might be predictive?**
Pressure tendency (change over 3 and 6 hours) is the classic storm predictor. Rolling means and variances over several windows, wind-chill and dew-point calculations, rainfall accumulation over 1/6/24 hours, and lagged values from neighbouring (upwind) stations all carry signal. For equipment health, features such as battery voltage trend, charge efficiency, and sensor disagreement with neighbours predict failure. Cyclical encoding of hour and day-of-year, plus altitude-adjusted pressure, make stations comparable. Feature selection can be aggressive here: transmission and storage are cheap at the base station, but every feature computed on-station costs power.

**Potential Target Variables**
- *Continuous:* air temperature (or rainfall amount) at a station 6 hours ahead.
- *Discrete:* whether a station will fail to report (hardware or power failure) within the next 7 days.

**Data Modeling & Evaluation — what models, what metric, and why?**
For weather forecasting, baselines matter: persistence (tomorrow equals today) and climatology (seasonal average) are hard to beat at some horizons, and any model — ARIMA, gradient boosting with lag features, or a spatial model borrowing strength from neighbours — must beat them to justify itself. RMSE and MAE are reasonable for temperature, but for rainfall, which is mostly zeros with occasional large values, a metric that rewards detecting rain events (and penalises missed storms) is more meaningful. For failure prediction, recall at a fixed alert budget fits the operational reality: a maintenance trip is expensive, so the question is how many real failures appear in the top-k alerts. Evaluation must respect time order and station identity — testing on a station the model trained on, in the same season, flatters the results.

---

## Case Study 4: Digital Learning Environment (iLearn)

A web-based learning environment through which students access course materials, submit assignments, take quizzes, join discussions, and receive feedback, while instructors track progress and intervene when a student is struggling. (Sommerville's digital learning environment case study; referred to here as iLearn.)

**Data Used — what raw data would this system generate or collect?**
The richest source is the clickstream: logins, page views, resource downloads, video play/pause events, time on task, and search queries, all timestamped per student and course. Assessment data includes quiz attempts with per-question responses, assignment submissions and grades, late/missing flags, and feedback given. Discussion forums contribute posts, replies, and instructor responses. Enrolment and profile data (programme, prior attainment where legitimately available, course combinations) provide context, and system data — response times, errors, device types — describes the platform itself. Much of this data concerns identifiable students, so consent, purpose limitation, and retention rules shape what may be collected at all.

**Data Cleaning — what problems would you expect, and how would you address them?**
Clickstream data is messy: sessions left open overnight inflate time-on-task, bots and prefetching generate fake views, and the same student appears under different identifiers across subsystems. Event definitions drift when the platform is updated, so a "view" this year may not mean what it meant last year. Grades need harmonising across courses with different scales and marking practices, and late submissions, extensions, and resits must be represented consistently. A subtle problem is survivorship: students who withdraw stop generating data, so any dataset built only from completers is biased. Cleaning rules — session timeouts, bot filters, identity resolution — must be documented, because learning-analytics findings are often challenged by the students they describe.

**Exploratory Data Analysis — what would you look at first?**
Engagement rhythms first: activity by week of term, by day and hour, and the shape of the drop-off after each assessment deadline. Then the relationship between engagement and outcomes — but carefully, since correlation here is heavily confounded (strong students may need fewer resources). I would examine quiz item difficulty and discrimination, forum participation concentration (usually a few students post most), and where students abandon multi-step tasks such as submission flows. Comparing courses is instructive only after accounting for cohort and assessment differences.

**Feature Engineering & Selection — what derived features might be predictive?**
Regularity of study (variance of inter-session gaps) usually beats raw click counts. Other candidates: days since last login, proportion of resources accessed before the related deadline, quiz attempt patterns (first-attempt score, improvement between attempts), submission timeliness trend, forum reads versus posts, and change in activity relative to the student's own baseline — a sudden drop from personal normal is a stronger signal than a low absolute level. Features must be computable at prediction time (no peeking at end-of-term data), and features that merely encode prior advantage should be used cautiously, since acting on them can entrench inequality.

**Potential Target Variables**
- *Continuous:* final course grade (or percentage mark) for a student.
- *Discrete:* whether a student is at risk of failing or withdrawing, flagged early enough (e.g. by week 4) for an intervention to help.

**Data Modeling & Evaluation — what models, what metric, and why?**
Interpretable models again earn their place: logistic regression or a small decision tree whose reasons can be shown to a tutor ("no login for 10 days; two missed quizzes") will be acted on, while a black-box score will be ignored or resented. Gradient boosting can benchmark the achievable performance. Because interventions are limited by tutor time, precision/recall at a realistic flagging capacity is the operational metric, with AUC as a secondary summary; calibration matters if scores are communicated as risks. Evaluation must split by cohort/term, not randomly, because the model will be applied to future students. Finally, the real evaluation is not predictive accuracy but whether flagged-and-supported students do better — which requires tracking interventions and outcomes, and watching for the self-fulfilling prophecy where a label itself harms the student.

---

## Reflection: Four Cases, One Discipline

These four systems could hardly differ more — a safety-critical embedded controller, a confidential multi-site information system, a power-starved sensor network, and a consumer-facing web platform — yet the data-science work in each one succeeds or fails on the same software-engineering attributes Sommerville names in Chapter 1. Dependability and security dominate the insulin pump and Mentcare, where a wrong prediction or a leaked record harms people, and they dictate conservative metrics, audit trails, and human oversight. Efficiency is the binding constraint for the weather station, where every computation and transmission spends a finite power budget, and it shapes what data is even collected. Acceptability decides whether iLearn analytics are used or resented: a model tutors cannot understand will not change any student's outcome. And maintainability runs through all four — cleaning rules, feature definitions, and evaluation protocols must be documented, versioned, and reproducible, because each system will be operated, audited, and extended by people other than its original builders. The lesson of the chapter is that writing the model is the easy part; engineering the system around it so that it stays trustworthy over years of change is the discipline.
