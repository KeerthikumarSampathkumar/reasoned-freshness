# Study 4: stale-state fixes found in commit histories (pre-registered method)

Keerthikumar Sampathkumar, Independent Researcher, Chengalpattu, India
(ORCID 0009-0005-5615-015X). Written 21 December 2026.

**This file is committed before any repository named in section 4 is cloned or searched.** The
commit date of this file is the registration date. Changes after that are listed under
"Amendments" at the end, with dates and reasons; the registered version stays the one this study
is judged against.

---

## 1. Why this study

Three studies (32 real bugs) have left two questions open:

- **The time rule** has never changed a verdict. Study 3 found only 3 check-then-wait bugs in a
  list of 70 retry issues, too few to count as a test (fewer than 5).
- **The v0.2 rules** (identity, version, conditional writes) have not been tested on any bug they
  were not designed from. Study 3's two operator-bug lists held no qualifying case among 124
  distinct bugs.

The published bug lists used so far were built by tools and studies looking for other kinds of
bug. This study takes candidates from the commit histories of projects that act on remote,
versioned or leased state, using fixed search terms that describe the **symptom** (stale, old,
expired data), in a fixed order, with fixed caps.

The study has two parts, scored separately and named as in study 3:

- **Part T, check then wait:** the time rule (v0.1, unchanged in v0.2).
- **Part V, identity and version:** the v0.2 rules (R1–R10 of `docs/DESIGN-v0.2.md` with its
  amendments).

## 2. Departure from study 3, and how its risk is handled

Study 3 (METHOD section 4) ruled out finding bugs by searching for a **fix pattern** (such as
"UID precondition" or "resourceVersion"), because that selects bugs the checker already handles.
This study also searches, so the difference is stated here:

1. **Search terms name the symptom, never the fix.** No term names a construct the checkers
   have or a fix technique: no "precondition", "resourceVersion", "UID", "compare-and-swap",
   "CAS", "If-Match", "ETag", "optimistic", "lock", "retry", "recheck", "re-check", "refresh",
   "requeue". The full list is in section 4.2 and cannot be extended during the study.
2. **Every match is screened in a fixed order** (section 4.3), so the screener does not choose
   which matches to read.
3. **The fix technique is recorded for every qualifying case** (section 5.1), and the report
   gives the share of fixes per technique. V-M2 is read against that share: if most qualifying
   fixes are conditional writes, a high acceptance rate says little beyond "v0.2 accepts
   conditional writes", which the design-data study already showed.
4. **Repositories were chosen before any search, by the rule in section 4.1.** The list comes
   from knowing which projects act on versioned, leased or cached remote state, not from knowing
   any of their bugs. This choice is still the author's and is a threat to validity (section 8).

## 3. Questions and outcome measures

All measures and their definitions are those of study 3 (METHOD section 2 there):
**T-M1 to T-M7** for part T and **V-M1 to V-M6** for part V, plus baseline **B0** (section 6).
In addition:

- **S-M1:** the number of matches screened, qualifying per part, rejected, unreadable, and the
  qualifying share per repository.
- **S-M2:** for each qualifying case, the fix technique, in exactly one of: *conditional write*
  (precondition on version or identity checked by the server); *re-read before acting*; *check
  added or tightened* (age, version or identity compared in the client); *refresh on rejection*
  (act, observe a refusal, re-read, act again); *wait or ordering* (wait for a cache or watch to
  catch up); *other* (described).

**Interpretation, fixed now (unchanged from study 3).**
- T-M1 ≥ 1: the time rule caught at least one real bug the rest of the checker missed.
- T-M1 = 0 with at least 5 qualifying T cases: a clear negative result for the time rule. It is
  reported as such, and v0.3 should consider dropping or simplifying the rule.
- T-M1 = 0 with fewer than 5 qualifying T cases: still untested, a fourth inconclusive result.
- Part V: as study 3. With fewer than 5 qualifying V cases, V-M2 is reported case by case and
  no rate is claimed.

**Expectations, stated in advance.**
- **Yield:** commit messages with these words are often about something else (stale branches,
  expired certificates in tests, outdated documentation). We expect **fewer than 15% of screened
  matches to qualify** for either part, and **at least 5 qualifying V cases** before the
  candidate cap.
- **Part T:** we expect **fewer than 5 qualifying T cases** (the pattern has been rare in every
  source so far). If at least 5 qualify, we expect **T-M1 ≥ 1**, as in study 3.
- **Part V:** we expect all buggy versions flagged by v0.2, and **between 20% and 60% of fixes
  accepted** (with or without assumptions), as registered in study 3. We also expect
  **refresh on rejection** to be among the two most common fix techniques (S-M2), because two of
  the three study-3 fixes used it. Those fixes are not expressible in v0.2 and count as such.

## 4. Where candidates come from

### 4.1 Repositories

Chosen by this rule: well-known open-source projects in Go or Java whose main job includes acting
on state held elsewhere that has versions, owners, leases or tokens, and whose commit messages
usually describe the bug fixed. Listed in the order they are used:

| # | Repository | Why it fits the rule |
|---|---|---|
| R1 | `kubernetes/kubernetes` | controllers act on cached objects with versions and UIDs |
| R2 | `kubernetes-sigs/controller-runtime` | client cache and reconcile loop used by most operators |
| R3 | `etcd-io/etcd` | revisions, leases, watch caches |
| R4 | `hashicorp/consul` | catalog with modify indexes, sessions, blocking queries |
| R5 | `hashicorp/nomad` | scheduler acting on cached allocations with indexes |
| R6 | `hashicorp/vault` | leases and tokens with lifetimes |
| R7 | `apache/zookeeper` | znode versions, sessions |
| R8 | `apache/kafka` | leader epochs, coordinators, metadata caches |

R8 was also the source of one study-3 case (KAFKA-8341); that bug and every other bug used in
studies 1–3 are excluded.

Each repository is cloned from GitHub without file contents
(`git clone --filter=blob:none --no-checkout`), and only the **default branch** as it stands at
clone time is searched. The commit hash of the branch head is recorded in `SOURCES.md` before
any search runs. A repository that cannot be cloned is recorded and skipped.

### 4.2 Search

Commits on the default branch with an author date from **1 January 2019 to 30 November 2026**,
merges excluded (`--no-merges`), whose **full commit message** matches this case-insensitive
extended regular expression (`git log -i -E --grep`):

```
\bstale\b|\boutdated\b|out[- ]of[- ]date|\bold (resource )?versions?\b|\bold revisions?\b|\bolder (versions?|revisions?)\b|\bobsolete (object|state|data|cache|value|version|entry|entries)\b|\bexpired (token|lease|session|credential|credentials|cache|entry|entries|data|state)\b|\bpreviously (observed|cached|read)\b|\balready (deleted|gone|recreated)\b|\bre-?created\b|lost update|\btoctou\b|time[- ]of[- ]check
```

Commits that change only tests, documentation, generated code, vendored code or dependency
versions are recorded as rejected (reason "not a code fix") without further reading.

### 4.3 Order and caps

- Within a repository, matches are screened **newest first**.
- Repositories are screened **in turns**: 10 matches from R1, then 10 from R2, and so on to R8,
  then the next 10 from R1. A repository with no matches left is skipped.
- **At most 3 qualifying cases per repository** per part (as study 3). Once a repository has 3
  qualifying cases in both parts, its remaining matches are not screened.
- Screening stops when **both parts have 15 qualifying cases**, or after **600 matches** in
  total, whichever comes first. The stopping point is recorded.
- Cherry-picks and backports of one fix count once (the first one screened); later copies are
  recorded as duplicates.

## 5. Rules

### 5.1 Screening (phase 1)

Every match screened is recorded in `evaluation/study4/candidates.csv` with: repository, commit,
date, subject line, linked issue or pull request (if any), decision, label (T, V or U), fix
technique (S-M2, for qualifying cases) and a one-line reason.

A candidate qualifies under the three conditions of studies 2 and 3: the commit is the fix (it
changes non-test code to stop a wrong behaviour), staleness causes the bug, and it is small enough
to convert. Labels T, V and U and part membership are as in study 3 (METHOD section 5.1 there),
and the three points of application written down in study 3 (`evaluation/study3/SCREENING.md`)
are part of this method from the start:

1. the stale observation must be held by the code the fix changes;
2. there must be an explicit earlier observation (a missing check is not a stale check);
3. superseded attempts or incarnations with no wait are label V, not T.

A match is decided from the commit message and diff, and from the linked issue or pull request
when the commit alone does not show the wrong behaviour. If it still cannot be decided, it is
**unreadable**.

### 5.2 Conversion (phase 2)

As in study 3 (METHOD section 5.2 there): v0.1 form under the study-1 rules and study-2 Kubernetes
defaults, v0.2 form under DESIGN section 10 with its amendments, the non-Kubernetes rules for
blocking calls, retries and leases, every choice cited, and `before` not tidied beyond removing
unrelated code. **Blind sample:** before conversion starts, 5 qualifying cases (all if fewer than
5) are drawn with a seed recorded in `candidates.csv`, and set aside for independent conversion by
someone blind to the verdicts.

### 5.3 Freeze, fixes not expressible, scoring

Exactly as study 3, sections 5.3 to 5.5: case files hashed into `evaluation/study4/CASES.sha256`
and uploaded before any checker runs on any case; a case found to be wrongly converted afterwards
is not changed but reported with the corrected verdict shown separately; fixes needing a missing
construct are **not expressible** and not counted as false alarms; scoring with the study-2
categories, the weakenings, 10× sensitivity, the v0.2 classes, 300 seeded simulator runs, the
3,000-run search for each fix v0.2 rejects, and B0.

## 6. What is tested

- **v0.1 checker:** as frozen in `evaluation/real-bugs/FROZEN_CHECKER.sha256`.
- **v0.2 checker:** as frozen in `evaluation/study3/FROZEN_CHECKER_V02.sha256` (released as
  0.2.0, DOI 10.5281/zenodo.25490572).
- **Baseline B0:** as defined in study 3, section 6.
- The scoring script refuses to run if any hash file does not match. **No change to either checker
  is made during this study.** Ideas are written down for v0.3, not applied.

## 7. Phases and what is uploaded when

| Phase | Done | Uploaded before the next phase starts |
|---|---|---|
| 0 | This method; no repository cloned | `evaluation/study4/METHOD.md` |
| 1a | Clone, record branch heads, run the search, list matches in screening order (no match read) | `SOURCES.md`, `matches.csv` |
| 1b | Screening | `candidates.csv` (with the seed for the blind sample), `SCREENING.md` |
| 2 | Conversion of every qualifying case | `cases/` and `CASES.sha256` |
| 3 | Scoring and review | `evaluate.py`, `results.json`, `review.json`, `RESULTS.md` |

Phase 1a lists every match (commit, date, subject line) in the order of section 4.3, so the
screening order is fixed and public before any match is read beyond its subject line.

## 8. Threats to validity

- **Repository choice:** made by the author from general knowledge of the projects. Other
  projects could give other results.
- **Search terms:** commits that fix stale-state bugs without using these words are missed; the
  study counts what the words find, not all such bugs. The terms name symptoms, not fixes, but a
  project may describe its fixes in its own consistent words, which could favour some techniques.
- **Commit messages are not bug reports.** Some fixes will be decided from short messages and
  diffs; the reason column says what was read.
- **Same hands:** the rules, the checkers and the conversions come from the same author and AI
  assistant. The commit order and the blind sample reduce, but do not remove, this risk.
- **Small numbers:** results are counts from a search, not rates for a population.
- **Model, not system:** simulator interleavings show what can happen in the model, under its
  assumptions, not in the real system.

## 9. Reporting

Every result is reported, including negative ones and conversion errors, with all matches and
reasons. `RESULTS.md` states first whether each expectation in section 3 held.

## Acknowledgements

This method was drafted with the help of Claude (Anthropic), an AI assistant, under the author's
direction. The author directs the work and reviews the results.

## Amendments

None yet.
