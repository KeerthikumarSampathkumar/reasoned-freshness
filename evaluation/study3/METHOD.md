# Study 3: check-then-wait bugs and fresh identity and version bugs (pre-registered method)

Keerthikumar Sampathkumar, Independent Researcher, Chengalpattu, India
(ORCID 0009-0005-5615-015X). Written 18 December 2026.

**This file is committed before any bug list named in section 4 is opened** and before the v0.2
checker exists. Locating a list (its address and its size, from the paper that published it) is
allowed and was done; reading any entry of a list is not. The commit date of this file is the
registration date. Changes after that are listed under "Amendments" at the end, with dates and
reasons; the registered version stays the one this study is judged against.

---

## 1. Why this study

Across studies 1 and 2 (29 real bugs), the time rule never changed a verdict. Study 2 found only
one check-then-wait bug in Sieve's list, and it could not be used. So the time rule has still
not had a fair test. This study gives it one, from bug lists chosen for timeouts, retries and
delays.

It also gives v0.2 its first test on bugs it was not designed from. The v0.2 rules were
registered on 18 December 2026 (`docs/DESIGN-v0.2.md`, `docs/FORMAL-v0.2.md`, commits `685eac0`
and `676f753`) after reading the 29 earlier bugs. Under the method rule "rules designed from one
set of bugs are tested on a fresh set", only bugs from this study count as evidence for v0.2.

The study has two parts, scored separately:

- **Part T, check then wait:** the time rule (v0.1, unchanged in v0.2).
- **Part V, identity and version:** the new v0.2 rules (R1–R9).

## 2. Questions and outcome measures

### Part T

**Primary question.** Does the time rule catch real bugs that the checker would otherwise miss?

- **T-M1 (primary):** as M1 in study 2. It is the number of qualifying T cases where the full
  v0.1 checker's verdict is *caught at the faulty line* or *caught at the stale use*, and the
  verdict with `no_time` is worse. Reported as a count with case IDs.
- **T-M2 to T-M6:** as M2–M6 in study 2 (verdict categories, fixes accepted, other weakenings,
  simulator reproduction over 300 seeded runs, 10× sensitivity).
- **T-M7:** the same measures with the v0.2 checker, which must agree with v0.1 on these cases
  apart from the stated clock-after-storage exception (DESIGN section 8, step 5).

**Interpretation, fixed now.**
- T-M1 ≥ 1: the time rule caught at least one real bug the rest of the checker missed.
- T-M1 = 0 with **at least 5** qualifying T cases: a clear negative result for the time rule. It
  is reported as such, and v0.3 should reconsider whether the rule is worth its cost.
- T-M1 = 0 with fewer than 5 qualifying T cases: still untested, reported as a third
  inconclusive result.

**Expectation, stated in advance.** Most timeout bugs in published studies are hangs (a missing
timeout) or badly chosen timeout values, which are not staleness. So we expect **few qualifying
T cases: fewer than 20% of T candidates screened**. Among qualifying T cases the code checks and
then waits by definition, so we expect **T-M1 ≥ 1 if at least 5 T cases qualify**. Both
predictions are recorded so that neither outcome can be explained away afterwards.

### Part V

**Primary question.** Do the v0.2 rules, registered before these bugs were seen, accept correct
fixes and reject buggy code on fresh identity and version bugs?

- **V-M1:** buggy (`before`) versions flagged by v0.2, in the categories of study 2.
- **V-M2 (primary):** project fixes (`after`), each in exactly one class:
  **accepted**; **accepted under an assumption** (which one: A7 snapshot, A6 ordered versions,
  or another declared assumption); **rejected** (with the rule that fails); **not expressible in
  v0.2**.
- **V-M3:** for each fix that v0.2 rejects, whether a seeded simulator search (3,000 runs) finds
  a concrete interleaving that breaks the sink's requirement. This separates "v0.2 cannot prove
  it" from "the fix is unsafe in the model". Found interleavings are reported as hypotheses about
  the real system, not as confirmed bugs, unless confirmed by the project.
- **V-M4:** the same cases under v0.1, to show what v0.2 changes.
- **V-M5:** the naive baseline (section 6) on the same cases.
- **V-M6:** simulator reproduction over 300 seeded runs, as in study 2.

**Expectation, stated in advance.** On the 11 design-data fixes, v0.2 predicts 2 accepted,
2 accepted under the snapshot assumption, and 7 rejected (DESIGN section 8). We expect a similar
pattern on fresh bugs: **all buggy versions flagged, and between 20% and 60% of fixes accepted
(with or without assumptions)**. A result above 60% would suggest the rules are looser than
intended; below 20% would suggest they are too strict to be useful, or that real fixes often
leave the gaps described in DESIGN section 2. Either is reported as found.

## 3. What is tested

- **v0.1 checker:** exactly as frozen in `evaluation/real-bugs/FROZEN_CHECKER.sha256` (Reasoned
  Freshness 0.1.0 checker files, unchanged in 0.1.1). No change during the study.
- **v0.2 checker:** built only from the registered design. Before phase 1 starts, its files are
  hashed into `evaluation/study3/FROZEN_CHECKER_V02.sha256` and uploaded. That upload must also
  include, as already finished work:
  - the randomised soundness test and the planted checker bugs W1–W7;
  - the conservative-extension check (24 example programs, 18 study-1 cases);
  - the re-scoring of the 11 study-2 cases, labelled as design data.

  The scoring script refuses to run if either hash file does not match. **No change to either
  checker is made after phase 1 starts.** Ideas are written down for v0.3, not applied.
- **Scoring code:** the `score` function and categories of `evaluation/real-bugs/evaluate.py`,
  imported unchanged. The new `evaluation/study3/evaluate.py` only adds the case list, the v0.2
  verdict classes, the simulator search of V-M3 and the baseline.

## 4. Where bugs come from

Lists are used in this order, and each list's entries in the order the list gives them. Every
list must be a **published list of bugs**. Bugs are never found by searching for a fix pattern
(such as "UID precondition", "re-check after timeout" or "resourceVersion"), because that would
select bugs the checker already handles.

**Part T sources:**

1. **T1:** the timeout bugs studied in Dai, He, Gu and Lu, "Understanding Real-World Timeout
   Problems in Cloud Server Systems", IC2E 2018 (156 bugs in 11 cloud server systems, from
   Apache JIRA).
2. **T2:** the timeout bugs studied in He, Dai and Gu, "TFix+: Self-configuring Hybrid Timeout Bug
   Fixing for Cloud Systems", IEEE TDSC (arXiv 2110.04101), 91 bugs. Duplicates of T1 count
   once.
3. **T3:** the distributed concurrency bugs of TaxDC (Leesatapornwongsa et al., ASPLOS 2016).

**Part V sources:**

1. **V1:** the bugs found by Acto (Gu et al., SOSP 2023), as listed in the Acto repository
   (`xlab-uiuc/acto`). The paper reports 56 new bugs in 11 Kubernetes operators.
2. **V2:** the bugs found by OAT (NSDI 2026), as listed in the same repository (86 bugs in 6
   operators).

**Excluded:** every bug in Sieve's list (used in study 2); every bug already converted in
study 1; any bug not on a list above.

**Where a list cannot be obtained** (no table of bug IDs in the paper, no artifact): this is
recorded with the date and what was tried, and the next list is used. **Where a bug's report or
fix cannot be read** (for example a tracker that needs JavaScript): the candidate is recorded as
"unreadable" and skipped, and the count is reported.

A candidate qualifying for one part is also scored for the other: a T case is scored by v0.2 and
a V case by v0.1. The primary measures (T-M1, V-M2) use only the part the case qualified for.

## 5. Rules

### 5.1 Screening (phase 1)

**Every candidate screened is recorded** in `evaluation/study3/candidates.csv`. Each row gives:
source, bug ID, link, fix link, decision, mechanism label (if it qualifies), and a one-line reason.

A candidate qualifies under the three conditions of study 2 (section 5.1 there): a fix is
public, staleness causes the bug, and it is small enough to convert. Labels T, V and U have the
same meaning as in study 2. In addition:

- **Part T needs label T:** the code observed or checked state, then waited or did something slow
  (timeout, retry or back-off, requeue, sleep, blocking call, queued or delayed apply), then acted
  on the earlier observation.
- **Rejected for part T, fixed now:** a hang from a missing timeout; a timeout value that is too
  small or too large, where no earlier observation is acted on; retry storms or overload with no
  stale observation; a lost message never observed at all.
- **Part V needs label V or U:** the code acted on an object version or incarnation older than
  the current one, or used cached state with no check of its version or identity.

**Caps.** At most 3 cases per project. Within a part, a list is screened in order until that part
has **15 qualifying cases**, or the list ends; then the next list is used. The stopping point
(source and entry) is recorded. Screening of a part stops after **400 candidates** in total if
15 have not qualified; the count is reported.

### 5.2 Conversion (phase 2)

- **v0.1 form:** the conversion rules of study 1 and the Kubernetes defaults of study 2
  (section 5.2 there).
- **v0.2 form:** the conversion rules registered in DESIGN section 10. Requirement kinds,
  stable, monotone and ordered fields, links and snapshots are each declared with a citation to
  the project's code or documentation, or to the Kubernetes documentation.
- **Systems that are not Kubernetes** (most of part T): a blocking call or RPC with a timeout `t`
  becomes a slow call with `max_ms = t`; with no timeout, `await None`. A retry or back-off
  loop becomes `loop`. A lease, session or token check becomes `check` against the lease length
  given in the code or configuration. Each choice is cited.
- Each qualifying case gets both forms, in `evaluation/study3/cases/`. The `before` version is not
  tidied beyond removing unrelated code.
- **Who converts:** the AI assistant, under the author's direction, as in studies 1 and 2. A
  random sample of 5 cases, drawn with a seed recorded in `candidates.csv` before conversion, is
  set aside for independent conversion by someone blind to the verdicts (next steps, item 4).

### 5.3 Freeze before scoring

When every qualifying case is converted, the case files are hashed into
`evaluation/study3/CASES.sha256` and uploaded **before** either checker is run on any case. A
case found to be converted wrongly afterwards is not changed. It is reported as a conversion
error, with the corrected verdict shown separately.

### 5.4 Fixes not expressible

As in study 2: a fix that needs a construct the checker does not have is recorded as
**not expressible** for that version (v0.1 or v0.2), counted separately, and not counted as a
false alarm.

### 5.5 Scoring (phase 3)

- the study-2 categories for `before`, under v0.1 and v0.2;
- the weakenings `no_time`, `no_pc`, `min_derive`, and the 10× sensitivity run;
- the v0.2 classes for `after` (V-M2), with every assumption a verdict depends on;
- 300 seeded simulator runs of `before` and `after`; for each `after` rejected by v0.2, a
  3,000-run seeded search for a breaking interleaving (V-M3);
- the baseline (section 6).

Verdicts, messages and a short review of each case go into `results.json` and `review.json`, as
in studies 1 and 2.

## 6. Baselines

- **B0, naive rule:** flag every sink that receives data from a read without a check on the
  same path, with no time rule, no identity rule and no preconditions. Study 2 showed that its
  11 catches came from exactly this. Comparing v0.2 with B0 shows what the discipline adds
  beyond "every use needs a check".
- **v0.1 against v0.2** on every case (T-M7, V-M4).

## 7. Phases and what is uploaded when

| Phase | Done | Uploaded before the next phase starts |
|---|---|---|
| 0 | This method; no list opened | `evaluation/study3/METHOD.md` |
| 0b | v0.2 checker built from the registered design and tested | v0.2 files, test results, design-data re-scoring, `FROZEN_CHECKER_V02.sha256` |
| 1 | Screening | `candidates.csv` (with the seed for the blind sample) |
| 2 | Conversion of every qualifying case | `cases/` and `CASES.sha256` |
| 3 | Scoring and review | `evaluate.py`, `results.json`, `review.json`, `RESULTS.md` |

## 8. Threats to validity

- **Same hands:** the rules, the checker and the conversions all come from the same author and
  AI assistant. The commit order (rules, then checker, then bugs) and the blind sample reduce,
  but do not remove, this risk.
- **Source bias:** T1–T3 are mostly Java systems from Apache JIRA and are older (bugs up to about
  2018); V1–V2 come from the same research group as Sieve and share its testing style.
  Results may not carry over to other kinds of code.
- **Readability:** trackers that need JavaScript may hide some bugs. The count of unreadable
  candidates is reported.
- **Small numbers:** results are counts from lists that are not random samples, not rates for a
  population.
- **Model, not system:** simulator interleavings (V-M3) show what can happen in the model, under
  its assumptions, not in the real system.

## 9. Reporting

Every result is reported, including negative ones and conversion errors, with all candidates and
reasons. `RESULTS.md` states first whether each expectation in section 2 held.

## Acknowledgements

This method was drafted with the help of Claude (Anthropic), an AI assistant, under the author's
direction. The author directs the work and reviews the results.

## Amendments

### Amendment 1 (18 December 2026): part T sources replaced; list versions pinned

Made at the start of phase 1, after the v0.2 checker was frozen and **before any entry of any
bug list was read**. Only list availability, sizes and column headings were looked at. Details
of every attempt are in `SOURCES.md`.

1. **T1, T2 and T3 cannot be obtained.** Section 4 says to record this and use the next list.
   - T1: the IC2E 2018 paper gives only per-system counts and about 30 example IDs, and has no
     artifact.
   - T2: the TFix+ paper says its 91 bugs come from T1, and lists only the 16 it reproduced.
   - T3: the TaxDC database page says the database could not be restored, and neither the paper
     nor the first author's dissertation lists the 104 bugs.

   No registered part-T list is left, so the author added one (decision of 18 December 2026).
2. **New source T4:** the retry-related issues studied in Stoica et al., "If At First You Don't
   Succeed, Try, Try, Again...? Insights and LLM-informed Tooling for Detecting Retry Bugs in
   Software Systems", SOSP 2024. The list used is the sheet "Issue set" of
   `wasabi-static/retry_issue_set_artifact.xlsx` in `github.com/bastoica/wasabi` at commit
   `e64238cf632b04a80c9a7c42f233538e16b829aa`: 70 issues from 8 Java systems, screened in the
   sheet's row order. Reasons: it is the only published list found whose subject (retry,
   back-off and re-execution after failure) matches check-then-wait; and it was chosen on that
   ground alone, before any entry was read. The list's own labels (category, subcategory) are
   not used for screening decisions; each decision rests on the issue report and its fix, under
   section 5.1.
3. **Part V lists pinned:** V1 is `bugs.md` in `github.com/xlab-uiuc/acto` at commit
   `a0d0fb7bb8404023af9d2e42da4c494d6bd0ab8d`. V2 (OAT) will be pinned the same way when it is
   located, before it is read.
4. **Unchanged:** the qualification rules, caps (15 qualifying per part, 400 candidates), measures,
   interpretation and expectations in section 2 (including "fewer than 20% of T candidates
   qualify"). Because T4 is a retry list rather than a timeout list, the report will say which
   expectations were registered for a different source.
