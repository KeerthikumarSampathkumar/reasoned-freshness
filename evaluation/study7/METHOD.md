# Study 7: do credential consumers need the time rule? (pre-registered method)

Keerthikumar Sampathkumar, Independent Researcher, Chengalpattu, India
(ORCID 0009-0005-5615-015X). Written 31 December 2026.

**This file is committed before any commit message, diff or advisory from the sources in section 4
is read or searched for this study.** The commit date is the registration date. Changes after that
are listed under "Amendments", with dates and reasons; the registered version stays the one this
study is judged against. What was looked at before writing it is listed in section 9.

---

## 1. Why this study

Study 6 (`evaluation/study6/RESULTS.md`) found the time rule needed by real bugs for the first time:
T-M1 = 5 of 23 by its registered rule, 2 to 4 distinct bugs read conservatively. The clearest were
AWS credentials that expired while a request was in flight (CockroachDB) and a cache reload that
outlived its entry (Caffeine). The simple baseline B0 missed 9 of 23 buggy versions.

Study 6 searched TTL caches, credentials and tokens together. This study asks the narrower
question raised by its clearest case: **in code that obtains, caches and renews credentials (cloud
SDK credential providers, workload identity rotation, secret synchronisation, certificate renewal),
how often does a real bug need the time rule?** It tests whether study 6's finding holds in a new
set of projects, chosen in the setting it came from.

## 2. Questions and decision rules

**Q1 (main).** T-M1, defined exactly as in studies 4 to 6: the number of qualifying cases whose
frozen v0.1 verdict on the buggy version is weaker with the time rule removed (`no_time`).

| Outcome | Reading |
|---|---|
| T-M1 ≥ 3 | **Reproduced:** credential-consumer bugs that need the time rule exist in a new set of projects. |
| T-M1 = 1 or 2 | Such bugs exist here but are rare; no rate is claimed from fewer than 3 cases. |
| T-M1 = 0 with at least 5 qualifying cases | **Not reproduced:** study 6's finding does not extend to these projects. |
| fewer than 5 qualifying cases | Inconclusive. |

Sensitivity, reported next to Q1 whatever the outcome: T-M1 without the cases whose wait between
check and use was written by a conversion choice rather than read from a wait in the code
(section 5.2), and T-M1 counting cases that share buggy code once.

**Q2 (by reading).** Study 6's labels, unchanged: fix class E1 (elapsed time required), E2
(time-related but solved otherwise), E3 (the time value itself); check pattern CW (checked then
waited), NC (never checked), OT (other).

**Q3.** How many buggy versions does the baseline B0 (flag a use of outside data not checked on the
same path) miss, and how many does v0.1 miss?

## 3. Frozen checkers

v0.1 (`evaluation/real-bugs/FROZEN_CHECKER.sha256`) and v0.3
(`evaluation/study5/FROZEN_CHECKER_V03.sha256`), unchanged. The scoring script refuses to run if any
hash does not match.

## 4. Where candidates come from

One part: commit histories. Projects chosen **before searching**, by the author's judgement, for
code whose job is to obtain, cache and renew credentials, and not used in studies 1 to 6:

| Id | Repository | Paths a commit must change |
|---|---|---|
| C1 | aws/aws-sdk-go-v2 | `credentials/`, `config/`, `aws/credential_cache.go`, `aws/credentials.go` |
| C2 | Azure/azure-sdk-for-go | `sdk/azidentity/`, `sdk/azcore/` |
| C3 | googleapis/google-cloud-go | `auth/` |
| C4 | spiffe/go-spiffe | whole repository |
| C5 | external-secrets/external-secrets | whole repository |
| C6 | cert-manager/cert-manager | whole repository |

Each is cloned with `--filter=blob:none` at its default branch head on the day of phase 1a; heads
are recorded in `SOURCES.md`.

**Search:** study 6's regular expression, unchanged, on commit subjects and bodies,
case-insensitive:

```
\b(ttl|time[- ]?to[- ]?live|expir(e|ed|es|y|ing|ation)|lease[sd]?|max[-_ ]?age|stale|outdated|out[- ]of[- ]date|deadline|valid[-_ ]?until|not[-_ ]?after|refresh(ed|es)?)\b
```

restricted to non-merge commits that change at least one non-test source file inside the paths
listed for that project (study 5's classifier, file lists taken with `--no-renames`). Matches are
ordered newest first within each project and screened **10 per project in turns** (C1, C2, …, C6,
C1, …), as in studies 5 and 6.

No advisory part. Study 6 already screened the expiry advisories, and session-expiry advisories
belong to another project of the author's (section 5.4).

**Caps and stopping.** At most **400** matches screened; at most **3 qualifying cases per
project**, counted in screening order (later ones are recorded as "qualifies, over cap"); screening
stops at **12 qualifying cases** or at the cap, whichever comes first.

## 5. Rules

### 5.1 Screening

A match qualifies if all of these hold:

1. The commit fixes a wrong behaviour (not a feature, refactor, test or documentation).
2. The wrong behaviour is that code **acted on (or handed out) a credential, token, certificate,
   secret or identity document whose validity had ended, or was about to end before the action
   completed, with elapsed time** (lifetime, expiry, lease, refresh interval) **or with a scheduled
   rotation**.
3. That value is held outside the code that acts on it (an issuer, a metadata service, a store, a
   file, a cache), or is a cached copy of such a value.
4. The logic is small enough to convert into the model language.

Study 3's rules 1 to 3, study 4's points of application 1 to 7, and study 6's reading rules and
named rejections (a timeout added to a call that could hang; a wrong unit or default; expiry only
logged; clean-up for memory reasons) apply unchanged. Every match is recorded in `candidates.csv`
with a decision and a reason.

### 5.2 Conversion

As study 6 (`evaluation/study6/cases/CONVERSION.md` and METHOD section 5.2): bounds come from the
project (stated lifetime, expiry, refresh window or timeout; otherwise the default 0, marked); waits
are written where the code waits (a sleep, back-off, network call, `await`, loop iteration or queue
between a check and a use), with the project's value when it has one, otherwise `await None`. The
converter does not add or remove a wait to make the time rule matter or not matter. A wait written
for a gap the code does not show as a wait (for example a preemption point, as study 6's choice C3)
is marked in `cases.py` and counted in the Q1 sensitivity. Each case gets a v0.1 form and a v0.3
form; Q2 labels are written in `cases.py` before any checker runs.

### 5.3 Freeze and scoring

`cases.py` and `CONVERSION.md` are hashed in `CASES.sha256` and committed before any checker or
simulator runs on any case. Scoring copies study 6's `evaluate.py` with only the paths changed (and
the study-7 summary added), hashed before its first run. A conversion error found after the freeze
is not changed; it is reported with a corrected verdict shown separately.

### 5.4 Not overlapping the author's other projects

The author's other projects study neighbouring kinds of bug. To keep each claim on its own evidence:

| Project | Its subject | Rule here |
|---|---|---|
| Reasoned Absence | why a value is missing (TypeScript) | no overlap expected |
| Keyed Values (`keyed-values`) | a cached value reused under a key that leaves out an input it depends on (user, tenant, header, credential scope) | a bug whose defect is **who** receives a cached credential, not **how old** it is, does not meet condition 2 |
| Witness testing (`witness-testing-review`) | an **event** between check and use: a password change, a revocation, a permission grant | a bug whose validity ends by such an event, rather than by elapsed time or a scheduled rotation, does not meet condition 2 |
| Reasoned Freshness studies 1 to 6 | stale data in general; TTL caches, credentials, tokens | projects already used are not used |

**Mechanical exclusion.** On the day of phase 1a, the public repositories `keyed-values` and
`witness-testing-review` (both under github.com/KeerthikumarSampathkumar) and this repository's
`evaluation/` folder are cloned at their heads (heads recorded). A match whose commit hash (its
first 9 characters) appears in any of them is excluded before screening, recorded as "used by
another study". Hardcoded or leaked secrets are out of scope: this study is about valid credentials
used too long, not exposed ones.

## 6. Phases and what is uploaded when

1. **Phase 0:** this file (registration).
2. **Phase 1a:** clone, search, apply the mechanical exclusion; commit `SOURCES.md`, `matches.csv`
   and the search script before reading any match.
3. **Phase 1b:** screening; commit `candidates.csv` and `SCREENING.md`, including a **blind sample
   of 3 cases** drawn with `random.Random(20261231)` from the sorted list of qualifying cases before
   any conversion, and added to `evaluation/blind/`.
4. **Phase 2:** conversion; commit `cases/cases.py`, `cases/CONVERSION.md`, `CASES.sha256`.
5. **Phase 3:** scoring; commit `evaluate.py`, `results.json`, `RESULTS.md`, review files, and the
   workflow steps that re-run them.

## 7. Written expectations (before any search)

| Expectation | Rough probability |
|---|---|
| At least 5 qualifying cases | 70% |
| At least 10 qualifying cases | 40% |
| At least 3 cases labelled CW (checked then waited) | 40% |
| At least 5 cases labelled E1 | 50% |
| **T-M1 ≥ 3** (reproduced) | **25%** |
| T-M1 = 1 or 2 | 30% |
| **T-M1 = 0** | **45%** |
| Most fixes refresh before expiry with a margin (a "pre-refresh window") | 60% |
| v0.1 rejects at least one fix because its margin is shorter than the use that follows (as study 6's A#148) | 30% |
| B0 misses at least 1 buggy version | 60% |
| Every buggy version is flagged by v0.1 | 85% |

The author expects the time rule to be needed at most rarely here, and a shortfall of qualifying
cases is a real possibility: credential code is a narrower target than study 6's.

## 8. Threats to validity

- **Same hands.** The author and an AI assistant designed the checkers, chose the projects, and will
  screen, convert and score. The independent conversion set aside in `evaluation/blind/` has not
  been done yet.
- **Knowing study 6's result.** The screeners know that check-then-wait credential bugs were found
  before. The risk is reading a wait into code that has none; section 5.2's rule, the sensitivity
  in section 2 and the blind sample are the guards.
- **Project choice is a judgement,** and the path restrictions for C1 to C3 were set by the author.
- **Small numbers.** At most 12 cases from six projects: any proportion is indicative only.
- **Prior knowledge.** The AI assistant has general background knowledge of these projects from its
  training data; no specific bug in them was looked up for this study.
- **Model, not system.** Every verdict is about the model program.

## 9. What was already seen

- Studies 1 to 6 and their cases, including study 6's credential cases (CockroachDB A#148 and
  A#149, AWS credentials) and its advisories.
- The public repositories `keyed-values` and `witness-testing-review` were read on 31 December 2026
  to write section 5.4 (their subjects and some case titles, for example a share-token scope bug
  and a password change that must revoke API tokens).
- For the six projects in section 4: only whether each repository exists, and, for C1 to C3, the
  directory names at the head of the default branch (a tree listing, to set the paths in section
  4), on 31 December 2026. No commit message, diff, issue or advisory from them has been read.

## 10. Reporting

`RESULTS.md` states Q1 against the decision rules and every expectation in section 7, held or not,
with the sensitivity in section 2. Conduct: no maintainer is contacted, no credential or service is
probed, and only public commits are read. A bug that appears to be still present in current code is
reported privately to the project, not published, before any write-up mentions it.

## Acknowledgements

Planned with the help of Claude (Anthropic), an AI assistant, under the author's direction. The
author directs the work and reviews the results.

## Amendments

None.
