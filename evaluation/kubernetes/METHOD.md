# Kubernetes controller study: method (pre-registered)

Written on 17 December 2026, **before the Sieve bug list or any bug in it was opened**. The
date this file first appears in the repository's history is the registration date. Any later
change is added as a numbered amendment at the end, saying when it was made and which phase
the study was in. Nothing above the amendments section is edited after registration.

## 1. Why this study

In the first real-bug study (`evaluation/real-bugs/`), no case needed the rule that a freshness
proof wears off while time passes: removing that rule (the `no_time` weakening) changed no
verdict. That rule is the part of Reasoned Freshness that a null check does not have, so it is
the part most in need of evidence. This study looks for real, already-fixed bugs of the form
*observe or check, then wait or do something slow, then act on what was observed*, in
Kubernetes controllers, where that pattern is common.

## 2. Questions and outcome measures

**Primary question.** Does the time rule catch real bugs that the checker would otherwise miss?

* **M1 (primary):** the number of qualifying cases where the full checker's verdict is
  *caught at the faulty line* or *caught at the stale use*, and the verdict with `no_time` is
  worse (*caught, other reason* or *missed*).
* **Interpretation, fixed now:** M1 ≥ 1 means the time rule caught at least one real bug that the
  rest of the checker missed. M1 = 0 means the time rule is still untested on real bugs, and is
  reported as a second negative result. M1 is reported as a count with the case IDs, not as a
  rate, because the sample is small and not random.

**Secondary measures.**

* **M2:** the number of cases caught at the faulty line, caught at the stale use, caught for
  another reason, and missed (the same categories as the first study, including its Amendment 1).
* **M3:** the number of `after` versions (with the project's fix) that the checker accepts, and
  the number of fixes that v0.1 cannot express (see 5.4).
* **M4:** the verdicts under the other weakenings (`no_pc`, `min_derive`), to show which rule
  each catch depends on.
* **M5:** the number of cases the simulator reproduces (the bug shows up in `before` runs and
  disappears in `after` runs, over 300 seeded runs each).
* **M6 (sensitivity):** the verdicts again with every sink's required freshness multiplied by
  10, to show how much the results depend on the chosen bounds.

**Expectation, stated in advance.** From the Sieve paper's description (not its bug list), much
of what it calls stale state means a controller reading from an API server whose view is
behind, which is staleness by *version* rather than by elapsed time. v0.1 handles versions only
through the `Superseded` reason and long time bounds used as stand-ins (proposal P2). So many
cases may not depend on the time rule, and M1 may well be 0. This prediction is recorded so
that a low result cannot be explained away afterwards, and a high one cannot be presented as
expected.

## 3. What is tested

* **Checker:** Reasoned Freshness **0.1.0** exactly as published: tag `v0.1.0`, commit
  `b3b51e050bbc942a9824dbf297b6284ecb9b784c`, Zenodo DOI 10.5281/zenodo.25330423. The files
  listed in `evaluation/real-bugs/FROZEN_CHECKER.sha256` must match before any scoring; the
  scoring script refuses to run otherwise. **No change to the checker is made during this study.**
  Ideas for changes are written down as proposals for v0.2, not applied.
* **Scoring code:** the `score` function and categories of `evaluation/real-bugs/evaluate.py`,
  imported unchanged. The new script `evaluation/kubernetes/evaluate.py` only adds the case list,
  the extra weakenings (M4) and the sensitivity run (M6).

## 4. Where bugs come from

### 4.1 Main source: Sieve

The bug list of Sieve (Sun et al., *Automatic Reliability Testing For Cluster Management
Controllers*, OSDI 2022, https://www.usenix.org/conference/osdi22/presentation/sun). The paper
reports 46 bugs in ten controllers, of which 22 were fixed at the time, so at most about 22
candidates are expected to pass rule 1 below.

Sieve's code exists in two repositories whose histories have diverged. Both bug lists are
screened, at these commits (the latest on each main branch on 17 December 2026):

* `sieve-project/sieve` at `763cd38e3305e7e3ad2a4bef67e812d141bdf8e8` (last commit 25 September 2024)
* `xlab-uiuc/sieve` at `4cbd99c93ee9f8bf123d1ae6e3f4fe27f6d77885` (last commit 7 November 2023)

The list in `sieve-project/sieve` is screened first, then any bug in the `xlab-uiuc/sieve` list
that is not already in it. A bug that appears in both (same bug report or same fix) counts once.
Every bug is screened, **whatever type Sieve gave it** (not only the ones it labels as stale
state), because the check-then-wait pattern can appear under any label.

### 4.2 Reserve source (used only if needed)

If fewer than **8** cases qualify from Sieve, candidates are added from these repositories, at
the pinned commits, in this order, until 8 qualify or the sources run out:

1. `kubernetes-sigs/controller-runtime` at `4d4ceef57fc970b67deea0019d5d40d4990fe3a4`
2. `kubernetes/kubernetes` at `458600b27d52c542126bacf276a54fd098549c03`, limited to the
   folder `pkg/controller/`

Search: `git log --no-merges -i -E --grep` for `stale|outdated|resourceVersion|requeue|race|
old object|cache`, reviewed newest first. No other source is used. If the reserve is used, its
cases are reported separately from the Sieve cases as well as in the totals.

## 5. Rules

### 5.1 Screening (phase 1)

Candidates are screened in the order they appear in the source. **Every candidate is recorded**
in `candidates.csv` with: source, bug ID, link, fix link, decision, and a one-line reason.
A candidate qualifies if all of these hold:

1. **A fix is public:** there is a merged fix (commit or pull request) that can be read, and the
   buggy code before it can be read.
2. **Staleness causes it:** the wrong behaviour comes from acting on state that was observed
   earlier and was no longer true when acted on (too old, superseded by a newer version, of
   unknown age, or timed on the wrong clock). Bugs caused only by a crash at a bad moment with no
   stale read, by a missing event that was never observed at all, by wrong logic on current data,
   or by configuration are rejected.
3. **Small enough to convert:** the faulty logic and the fix fit in about three functions.

At most **3 cases per controller** (or per reserve repository folder), taken in list order, so no
single project dominates. Duplicates of the same root cause in the same controller count once.

Each qualifying case is also given a **mechanism label**, decided from the bug report and the fix
before conversion, and recorded in `candidates.csv`:

* **T, check then wait:** the code observed or checked state, then did something slow or waited
  (a network call, a requeue, a sleep, a retry loop, a long reconcile), then acted on the earlier
  observation.
* **V, superseded version:** the code acted on an object version older than one that already
  existed (for example a stale API-server view or an out-of-date cache entry), with no
  significant wait in between.
* **U, unchecked use:** the code used cached or stored state with no check of its age or version
  at all.

The labels are recorded so that M1 can be read against them. A case can have more than one label.

### 5.2 Conversion (phase 2)

The same rules as the first study (`evaluation/real-bugs/METHOD.md`, "Conversion"), plus these
defaults for Kubernetes. Each case file cites the line of the project's code or documentation
behind every declaration.

* **Reads from the API server** (direct GET or LIST): `read` from a source with clock `mono`,
  observed when the call returns; `max_ms` is the client timeout set in the code, or `None` if none
  is set.
* **Reads from an informer, lister or controller cache:** `read` from a source with
  `versioned=True` and `may_lack_ts=True`, because the cache gives no observation time.
* **Watch events:** `read` from a `versioned=True` source.
* **Waiting:** a requeue or `RequeueAfter` with a fixed delay becomes `sleep(ms)`; an
  unbounded wait, a retry loop without a limit, or a call with no timeout becomes `await None`.
* **Actions** (create, update, patch, delete, status write, or an outside side effect) become
  `sink`s. Their required freshness comes from the project's code, comments or documentation. If
  none is given, the default is **0 ms** ("must be current when the action runs"), and that choice
  is marked in the case file. M6 shows how much this matters.
* The `before` version is not tidied beyond removing code unrelated to the bug.

### 5.3 Freeze before scoring

When every qualifying case is converted, the files in `evaluation/kubernetes/cases/` are hashed
into `CASES.sha256`, and that file is uploaded to the repository **before** the checker is run on
any case. The scoring script refuses to run if the case files do not match `CASES.sha256`. A case
found to be converted wrongly after that point is not changed: it is reported as a conversion
error, with the corrected verdict shown separately.

### 5.4 Fixes v0.1 cannot express

Many Kubernetes fixes rely on an atomic conditional write: an update that fails if the object's
`resourceVersion` has changed (optimistic concurrency). v0.1 has no construct for that. If a
project's fix depends on one, the `after` version is recorded as **"fix not expressible in
v0.1"**, counted separately in M3, and not counted as a false alarm. The `before` verdict is still
scored normally.

### 5.5 Scoring (phase 3)

The categories are those of the first study, including its Amendment 1:

* **caught at the faulty line**, **caught at the stale use**, **caught, other reason**, **missed**;
* **after accepted**, or after rejected, or fix not expressible (5.4);
* the weakenings `no_time`, `no_pc` and `min_derive`, and the 10× sensitivity run;
* 300 seeded simulator runs of `before` and of `after`.

Each case's verdict, error messages and a short review (whether the catch reflects the bug's real
cause, and whether a developer following the discipline could still write the bug) go into
`results.json` and `review.json`, as in the first study.

## 6. Baselines

No Go type checker or common Go linter tracks how old data is, so the baseline for every case is
"no warning". This is stated, not measured. Where the project's own fix or later tooling (for
example a race detector run or an end-to-end test) would have found the bug, that is noted in the
review.

## 7. Phases and what is uploaded when

| Phase | Done | Uploaded to the repository before the next phase starts |
| --- | --- | --- |
| 0 | This method written; no bug list opened | `evaluation/kubernetes/METHOD.md` |
| 1 | Screening of every candidate | `candidates.csv` |
| 2 | Conversion of every qualifying case | `cases/` and `CASES.sha256` |
| 3 | Scoring and review | `evaluate.py`, `results.json`, `review.json`, `RESULTS.md` |

## 8. Threats to validity

* **The same party built the checker and converts the cases.** The conversions are by an AI
  assistant (Claude, Anthropic), directed and reviewed by the author, who also built the
  checker with the same assistant. The freeze in 5.3 stops verdicts from shaping conversions,
  but the declarations are still judgment calls. A later independent conversion of a sample of
  cases, by someone who has not seen the verdicts, is planned.
* **Go to model language.** Converting loses detail (goroutines, informer resync, API-server
  semantics). Cases the conversion cannot represent faithfully are rejected at screening with
  the reason recorded, not forced through.
* **The source is not random.** Sieve's bugs are those its testing method can find, in the
  controllers it tested. Results say what the checker does on these bugs, not how common the
  bugs are.
* **Knowledge of the pattern.** The checker's time rule was designed with the check-then-wait
  pattern in mind, and the authors knew Sieve's general bug categories from its paper before
  this registration. They had not read any individual bug in its list.

## 9. Reporting

All results are reported as they come out, including M1 = 0, conversion errors, and rejected
candidates with reasons. `RESULTS.md` states, for each claim, how strong the evidence is.

## Amendments

None yet.
