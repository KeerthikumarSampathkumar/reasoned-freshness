# Study 5: the first test of v0.3 on bugs it was not designed from (pre-registered method)

Keerthikumar Sampathkumar, Independent Researcher, Chengalpattu, India
(ORCID 0009-0005-5615-015X). Written 22 December 2026.

**This file and `FROZEN_CHECKER_V03.sha256` are committed before any match in section 4 is read
beyond what is stated there, and before any repository new to this project is cloned or searched.**
The commit date is the registration date. Changes after that are listed under "Amendments", with
dates and reasons; the registered version stays the one this study is judged against.

---

## 1. Why this study

v0.3 (`docs/DESIGN-v0.3.md`, `docs/FORMAL-v0.3.md`) was designed from the 50 cases of studies
1–4 and tested only on random programs and on those cases. Its new rules (R11–R15) remove three
precision limits and let fixes be written that refuse, refresh and retry, or create only if absent.
Whether any of that matters for **real bugs not read while designing it** is unknown. Four studies
have shown that a rule can be sound, well tested and still never decide a verdict on a real bug (the
time rule: 0 of 50). This study asks the same question of v0.3's new rules.

## 2. Frozen checkers

- **v0.1**: `evaluation/real-bugs/FROZEN_CHECKER.sha256` (unchanged).
- **v0.2**: `evaluation/study3/FROZEN_CHECKER_V02.sha256` (unchanged).
- **v0.3**: `evaluation/study5/FROZEN_CHECKER_V03.sha256`, committed with this file. It hashes
  every file v0.3 depends on (`rf/ir.py`, `rf/runtime.py`, `rf/ir2.py`, `rf/checker2.py`,
  `rf/runtime2.py`, `rf/ir3.py`, `rf/checker3.py`, `rf/runtime3.py`).

The scoring script refuses to run if any hash does not match. **No checker is changed during the
study.** Ideas go to the next version.

## 3. Questions and measures

All measures of study 4 (METHOD section 3 there: T-M1 to T-M7, V-M1 to V-M6, S-M1, S-M2, B0) are
kept, computed with v0.1 and v0.2 as before. New measures for v0.3:

- **N-M1 (new rules decide a verdict).** For each qualifying case, compare v0.3's verdict on its
  v0.3 form with v0.2's verdict on its v0.2 form, separately for the buggy version and for the fix
  (accepted, accepted under assumptions, rejected, not expressible). N-M1 = the number of cases
  where they differ, with the direction.
- **N-M2 (which new rules).** For each case, the v0.3 rules recorded by the checker for the buggy
  version and the fix: `R11-threshold`, `R12-merge`, `I-fresh-pre`, `A9`, `I-absent`.
- **N-M3 (fixes).** Fixes accepted by v0.1, v0.2 and v0.3, and fixes not expressible in each.
- **N-M4 (limit L4).** Fixes rejected by v0.3 in which every error is a "decision taken under a
  branch" error (a stale condition that may only filter an attempt; FORMAL-v0.3 section 7).
- **N-M5 (soundness on real cases).** For every v0.3 fix accepted, 300 seeded runs of the v0.3
  simulator; every violating run is reported (a violation would contradict Theorem 1′ in the model
  or show a conversion error).

**Interpretation, fixed now.**
- With at least 5 qualifying cases in all: N-M1 = 0 is a **negative result for v0.3's new rules**
  on fresh bugs and is reported as such; N-M1 ≥ 1 means the new rules changed the verdict on that
  many real bugs not used to design them. Direction matters: a fix newly accepted is the intended
  effect; a buggy version newly accepted would be a miss and is reported first.
- With fewer than 5 qualifying cases in all: v0.3's new rules are **still untested**.
- The time rule is judged as in studies 3 and 4 (T-M1, at least 5 part-T cases for a fair test).

**Expectations, stated in advance.**
- **Yield:** fewer than 15% of screened matches qualify, as in study 4.
- **At least 5 qualifying cases** in all (both parts).
- **N-M1 between 1 and 4.** Most fixes in study 4 re-read or added a check, which v0.2 already
  handles; v0.3's rules mattered there mainly for retries, loops and creates.
- **At least one fix of the shape "act, observe the refusal, refresh, retry"** (studies 3 and 4
  had 3 in 21 cases).
- **At least one fix hit by L4** (N-M4 ≥ 1).
- **No buggy version newly accepted** by v0.3, and **no violating run** for any v0.3-accepted fix.

## 4. Where candidates come from

### S1. The unscreened end of study 4's list

Matches **601 to 805** of `evaluation/study4/matches.csv` (registered 21 December 2026, before
v0.3 existed): 205 commits, 116 from `kubernetes/kubernetes` and 89 from `apache/kafka`, in the
order recorded there. **What has been seen of them:** the file was written by script in study 4's
phase 1a; during study 4 only counts per project were shown, plus the subject line of match 805
(one line printed as a format check). No message, diff or decision for matches 601–805 has been
read. The clones made for study 4 (heads recorded in `evaluation/study4/SOURCES.md`) are used, so
these commits are the ones listed.

### S2. Projects new to this project

Chosen by study 4's rule (well-known open-source projects in Go or Java whose main job includes
acting on state held elsewhere that has versions, owners, leases or tokens, and whose commit
messages usually describe the bug fixed), from general knowledge of what the projects do, not of
any of their bugs. None has been cloned or searched by this project. In the order used:

| # | Repository | Why it fits the rule |
|---|---|---|
| N1 | `argoproj/argo-cd` | Kubernetes controller acting on cached application state and live objects |
| N2 | `istio/istio` | control plane pushing configuration built from Kubernetes caches |
| N3 | `temporalio/temporal` | workflow state with versions, task queues, shard ownership leases |
| N4 | `apache/pulsar` | topic ownership, leader election, metadata caches |
| N5 | `apache/hbase` | region assignment, leases, meta caches |
| N6 | `vitessio/vitess` | topology server caches, tablet roles, leader changes |

Each is cloned without file contents (`git clone --filter=blob:none --no-checkout`), only the
default branch is searched, and its head commit is recorded in `SOURCES.md` before any search
runs. A repository that cannot be cloned is recorded and skipped.

**Search:** exactly study 4's (METHOD section 4.2 there): the same regular expression of symptom
words (no fix words), `git log -i -E --grep`, merges excluded, author dates 1 January 2019 to
30 November 2026. Commits that change only tests, documentation, generated code, vendored code or
dependency versions are rejected as "not a code fix".

### Order, caps and stopping

- **S1 first**, in its recorded order (601 to 805); then **S2**, newest first within a project,
  10 matches from N1, then 10 from N2, and so on to N6, repeating.
- **At most 3 qualifying cases per project per part.** S1's two projects start this study with
  no cases (study 4's cases do not count against them).
- **Each part stops at 15 qualifying cases**, in screening order (study 4's point of application
  1, now registered). Screening stops when both parts have 15, or after **600 matches in total**
  (S1 and S2 together), whichever comes first.
- Cherry-picks and backports count once; bugs used in studies 1–4 are excluded.

## 5. Rules

### 5.1 Screening

Exactly study 4's (METHOD 5.1 and `SCREENING.md` there), including its points of application
1–7 and the three rules of study 3. Every screened match is recorded in `candidates.csv` with its
decision, label (T, V or U), fix technique (S-M2) and a one-line reason. **Every match whose code
changes are not limited to tests, documentation, generated code or dependencies has its full
message read, and its diff read whenever the message describes or could describe a stale
observation** (study 4's correction, applied from the start).

### 5.2 Conversion

Three forms per case, all written before any checker runs on any case:
- **v0.1 form** and **v0.2 form**: as in study 4 (`evaluation/study4/cases/CONVERSION.md`,
  including choices C1, C2, C4, C5; C3 is replaced by R15 in the v0.3 form only).
- **v0.3 form**: the v0.2 form, except where the fix (or the buggy code) relies on a receiver that
  refuses and reports (written with `sink_try` / `act_try`, **only when the refusal is documented
  by the project or protocol, cited**), or creates only if absent (`effect="create"`, `pre absent`,
  R15). DESIGN-v0.3 section 10 applies.

Every choice is cited in `cases/CONVERSION.md`. **Blind sample:** before conversion, 5 qualifying
cases (all, if fewer than 5) are drawn with a recorded seed and set aside for independent
conversion.

### 5.3 Freeze and scoring

As study 4 (sections 5.3 and 6 there): cases hashed into `CASES.sha256` and uploaded before any
checker runs; a case found wrongly converted afterwards is not changed but reported, with the
corrected verdict shown separately; fixes needing a missing construct are "not expressible";
scoring script rules written into the script before its first run.

## 6. Phases and what is uploaded when

| Phase | Done | Uploaded before the next phase starts |
|---|---|---|
| 0 | This method; v0.3 frozen | `METHOD.md`, `FROZEN_CHECKER_V03.sha256` |
| 1a | Clone S2, record heads, run the search, list S1 then S2 in screening order | `SOURCES.md`, `matches.csv` |
| 1b | Screening | `candidates.csv` (with the blind seed), `SCREENING.md` |
| 2 | Conversion (three forms) | `cases/`, `CASES.sha256` |
| 3 | Scoring and review | `evaluate.py`, `results.json`, `review.json`, `RESULTS.md` |

## 7. Threats to validity

- **Same hands**: the author and the AI assistant designed v0.3, chose these projects, and will
  screen and convert. The commit order, the frozen checker and the blind sample reduce this risk;
  they do not remove it.
- **The v0.3 form is the most open conversion step**: whether a receiver's refusal is documented
  decides whether `sink_try` may be used, and that can decide a verdict. Every such citation is
  recorded and is a target for the blind conversion.
- **S1 is two projects** and their caps limit what it can give; S2 was added for that reason.
- **Search terms and project choice** as in study 4.
- **Model, not system**: verdicts and simulator runs are about the model under its assumptions.

## 8. Reporting

Every result is reported, including negative ones and conversion errors. `RESULTS.md` states first
whether each expectation in section 3 held.

## Acknowledgements

This method was drafted with the help of Claude (Anthropic), an AI assistant, under the author's
direction. The author directs the work and reviews the results.

## Amendments

None yet.
