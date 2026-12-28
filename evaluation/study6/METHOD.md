# Study 6: does any real bug need the time rule? A falsification attempt (pre-registered method)

Keerthikumar Sampathkumar, Independent Researcher, Chengalpattu, India
(ORCID 0009-0005-5615-015X). Written 28 December 2026.

**This file is committed before any source in section 4 is cloned, downloaded or searched for this
study.** The commit date is the registration date. Changes after that are listed under
"Amendments", with dates and reasons; the registered version stays the one this study is judged
against.

---

## 1. Why this study

Five pre-registered studies (73 real bugs) found that the time rule, the rule that a freshness
proof decays after a wait so that a check made before a slow call, an `await` or a loop iteration
may not cover the use after it, **never changed a verdict** (T-M1 = 0, including study 5's fair
test with 8 check-then-wait cases). Staleness was almost always by identity or version, and the
code almost never checked the stale value at all. The project is parked on that basis
(`docs/PARKED.md`).

Those studies searched for stale state in general. This study searches **where the time rule is
most likely to be needed**: caches with a time-to-live, leases, tokens, sessions, certificates and
other values whose validity ends with elapsed time. It is designed as an attempt to **falsify** the
current conclusion "the time rule is never needed on real bugs". If it fails to find such bugs
here, the negative result stands more firmly; if it finds them, the time rule earns a place.

## 2. Questions and decision rules

**Q1 (main).** In real bugs and advisories about time-limited values, does the frozen v0.1 checker
need its time rule to flag the buggy version? Measure **T-M1**: the number of qualifying cases whose
v0.1 verdict on the buggy version is weaker when the time rule is removed (option `no_time`),
exactly as defined in study 4's `evaluate.py`.

Decision rules, fixed now:

| Outcome | Reading |
|---|---|
| T-M1 ≥ 3 | **The negative result is falsified**: real bugs exist that need the time rule. |
| T-M1 = 1 or 2 | Such bugs exist but are rare; no rate is claimed from fewer than 3 cases. |
| T-M1 = 0 with at least 5 qualifying cases | **The negative result is confirmed** in its most favourable setting. |
| fewer than 5 qualifying cases | Inconclusive. |

**Q2 (secondary, by reading, not by a checker).** For each qualifying case, two labels from the
buggy code and the fix:

- **Fix class.**
  - **E1, elapsed time required:** the correct fix bounds the value's age (TTL, lease, expiry,
    max-age, deadline), and no identity or version check, re-read or invalidation alone would be
    correct, because the source supplies no version or because expiry is the value's meaning.
  - **E2, time-related but solved otherwise:** the fix re-reads, invalidates on an event, compares
    a version or identity, or otherwise does not rely on elapsed time.
  - **E3, other:** the fix concerns the time value itself (a wrong unit, a wrong default, clock
    choice) rather than whether a stale value is used.
- **Check pattern.**
  - **CW, checked then waited:** the buggy code did check the value's age or validity, then waited
    or did something slow, then acted on it. This is the pattern the time rule exists for.
  - **NC, never checked:** the buggy code used the value without any age or validity check on that
    path.
  - **OT, other.**

Q2 is reported as counts with every case listed. It does not decide Q1.

## 3. Frozen checkers

- **v0.1** (contains the time rule): `evaluation/real-bugs/FROZEN_CHECKER.sha256`, unchanged.
- **v0.3**, for completeness: `evaluation/study5/FROZEN_CHECKER_V03.sha256`, unchanged.

No checker is changed during the study. The scoring script refuses to run if any hash does not
match.

## 4. Where candidates come from

Two parts, screened in this order.

### Part A: commit histories of projects built around time-limited values

Projects chosen **before searching**, by the author's judgement, for heavy use of TTL caches,
leases, tokens or certificate expiry, and not used in studies 1 to 5:

| Id | Repository | Why |
|---|---|---|
| A1 | coredns/coredns | DNS caching with TTLs |
| A2 | ben-manes/caffeine | Java cache library with time-based expiry |
| A3 | cockroachdb/cockroach | range leases, liveness, timestamp caches |
| A4 | envoyproxy/envoy | DNS TTLs, certificate and token expiry, xDS caches |
| A5 | grpc/grpc-go | keepalives, connection age, name-resolution and xDS caches |
| A6 | apache/cassandra | hints with TTL, gossip, leases, caches |

The choice is a judgement, not a mechanical rule (a threat to validity, section 8). Each is cloned
with `--filter=blob:none` at its default branch head on the day of phase 1a; the heads are recorded
in `SOURCES.md`.

**Search:** commit subjects and bodies, case-insensitive, with the regular expression

```
\b(ttl|time[- ]?to[- ]?live|expir(e|ed|es|y|ing|ation)|lease[sd]?|max[-_ ]?age|stale|outdated|out[- ]of[- ]date|deadline|valid[-_ ]?until|not[-_ ]?after|refresh(ed|es)?)\b
```

restricted to commits that change non-test source files (study 5's classifier). Matches are
ordered newest first within each project and screened **10 per project in turns** (A1, A2, …, A6,
A1, …), as in study 5.

### Part B: security advisories about expiry

The GitHub Advisory Database (repository `github/advisory-database`, cloned at its head on the day
of phase 1a, head recorded), **reviewed** advisories only, whose CWE list contains any of:

| CWE | Name |
|---|---|
| CWE-613 | Insufficient Session Expiration |
| CWE-324 | Use of a Key Past its Expiration Date |
| CWE-298 | Improper Validation of Certificate Expiration |
| CWE-672 | Operation on a Resource after Expiration or Release, **only if** the advisory text matches the regular expression above (to leave out use-after-free) |

in the ecosystems Go, Maven, npm, PyPI, crates.io. Ordered newest first by publication date. An
advisory qualifies only if it links a public fix commit or pull request that can be read; otherwise
it is recorded as "no readable fix".

Considered and **left out**: CWE-367 (time-of-check time-of-use). Its races are about a value
changing, not about elapsed time; studies 1 to 5 already cover that kind of staleness.

### Caps and stopping

- Part A: at most **400** matches screened; part B: at most **200** advisories screened.
- At most **3 qualifying cases per project** (part A) or **per package** (part B), counted in
  screening order; later ones are recorded as "qualifies, over cap".
- Each part stops at **12 qualifying cases**, or at its screening cap, whichever comes first.
- At most **24 cases** are converted and scored.

## 5. Rules

### 5.1 Screening

A match qualifies if all of these hold (study 4's conditions, narrowed to time):

1. The commit or advisory fixes a wrong behaviour (not a feature, refactor, test or documentation).
2. The wrong behaviour is that code **acted on (or reported) a value whose validity had ended with
   elapsed time** (expired TTL, lease, token, session, certificate, deadline, max-age), or acted on
   a cached value past the age it was meant to be used for.
3. That value is held outside the code that acts on it (another process or server, a store, a
   cache, a file, a token issuer), or is a cached copy of such a value (study 4 point 3).
4. The logic is small enough to convert into the model language.

Study 3's rules 1 to 3 and study 4's points of application 1 to 7 apply. Every code-changing
message is read in full; the diff is read whenever the message describes or could describe such a
case; linked issues are read when the commit does not show the mechanism. Every match is recorded
in `candidates.csv` with a decision and a reason. Bugs used in studies 1 to 5 are excluded.

Rejections expected to be common and named now so they are applied the same way each time:
- a timeout added to a call that could hang (study 3's rule: no earlier observation is acted on);
- a wrong time unit or wrong default value (E3; recorded, not converted, unless conditions 1 to 4
  also hold);
- expiry that is merely reported or logged with no action;
- clean-up of expired entries for memory reasons, with no wrong use of them.

### 5.2 Conversion

As study 5 (`evaluation/study5/cases/CONVERSION.md`, common choices), with two points made explicit
because they matter for Q1:

- **Bounds come from the project.** A TTL, lease duration, token lifetime or max-age stated in
  code, configuration defaults or documentation is the sink's `require_ms`; only when none is
  stated is the default 0 used, and that case is marked.
- **Waits are written where the code waits.** A sleep, a retry back-off, a network call, an
  `await`, a loop iteration or a queue between the check and the use is written as `sleep` with the
  project's value when it has one, otherwise `await None`. The converter does not add or remove a
  wait to make the time rule matter or not matter.

Each case gets a v0.1 form (`before`, `after`) and a v0.3 form, as in study 5. Q2 labels are
written in `cases.py` next to each case **before** any checker runs.

### 5.3 Freeze and scoring

`cases.py` and `CONVERSION.md` are hashed in `CASES.sha256` and committed before any checker or
simulator runs on any case. Scoring uses study 5's `evaluate.py` rules (copied, with only the paths
changed, and hashed before its first run). A conversion error found after the freeze is not
changed; it is reported with a corrected verdict shown separately.

## 6. Phases and what is uploaded when

1. **Phase 0:** this file (registration).
2. **Phase 1a:** clone the sources, run the search, commit `SOURCES.md` and `matches.csv` (heads,
   counts, ordered matches) before reading any match.
3. **Phase 1b:** screening; commit `candidates.csv` and `SCREENING.md`, including a blind sample of
   5 cases drawn with a recorded seed.
4. **Phase 2:** conversion; commit `cases/cases.py`, `cases/CONVERSION.md`, `CASES.sha256`.
5. **Phase 3:** scoring; commit `evaluate.py`, `results.json`, `RESULTS.md`, review files, and the
   workflow steps that re-run them.

## 7. Written expectations (before any search)

| Expectation | Rough probability |
|---|---|
| At least 5 qualifying cases in all | 80% |
| At least 10 qualifying cases in all | 55% |
| At least 5 cases labelled E1 (elapsed time required) | 55% |
| At least 3 cases labelled CW (checked then waited) | 25% |
| **T-M1 ≥ 3** (falsified) | **15%** |
| T-M1 = 1 or 2 | 25% |
| **T-M1 = 0** | **60%** |
| Part B (advisories) gives fewer qualifying cases than part A | 70% |
| Every buggy version is flagged by v0.1 | 85% |

The author expects the negative result to hold. The study is worth running because this is the
setting where it is most likely to fail.

## 8. Threats to validity

- **Same hands.** The author and an AI assistant designed the checkers, chose the projects, and
  will screen, convert and score. The blind sample (5 cases) is set aside for an independent
  converter, as in studies 4 and 5; none has been done yet.
- **Project choice is a judgement.** Part A's projects were picked for time-limited values, not
  by a mechanical rule; part B is mechanical.
- **Conversion decides Q1 in part.** Whether a wait is written between a check and a use is a
  conversion choice; section 5.2 fixes how it is made, and every case records the code it follows.
- **Prior knowledge.** No source in section 4 has been cloned or searched for this project. The AI
  assistant has general background knowledge of these projects from its training data; no specific
  bug in them was looked up for this study.
- **Model, not system.** Every verdict is about the model program.

## 9. What was already seen

- Studies 1 to 5 and their 73 cases, including the time-based cases of study 5 (#421 and #422
  Vitess topology cache age, #480 Istio token) and study 4 (#110 Consul staleness bound).
- Study 3's source T1 (Dai et al.) and its three retry bugs.
- Nothing from the six projects in part A or from the advisory database.

## 10. Reporting

`RESULTS.md` states Q1 against the decision rules in section 2 and every expectation in section 7,
held or not, including misses. Conduct: no maintainer is contacted, no exploit is reproduced, and
advisories are used only through their public text and fix commits.

## Acknowledgements

Planned with the help of Claude (Anthropic), an AI assistant, under the author's direction. The
author directs the work and reviews the results.

## Amendments

None.
