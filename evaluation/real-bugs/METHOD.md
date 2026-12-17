# Real-bug study: method (fixed before any case was converted)

Version under test: **Reasoned Freshness 0.1.0**, the model-language checker in `rf/`, frozen
before the study. File hashes are in [FROZEN_CHECKER.sha256](FROZEN_CHECKER.sha256); the
checker was not changed during the study. Ideas for changes that came up are recorded in
RESULTS.md as proposals, not applied.

## Bug selection

Candidates come from `git log --grep` over the full histories of twelve projects chosen
before reading any diff, because they handle time-sensitive outside data: google-auth
(Python), botocore (Python), cachecontrol (Python), requests-cache (Python), aiohttp (Python),
SWR (TypeScript), TanStack Query (TypeScript), PyJWT (Python), ArduPilot (C++), PX4 (C++),
Home Assistant (Python), Kubernetes client-go (Go). Search terms: stale, expir*, monoton*,
clock skew, outdated, age, ttl, old data, data age.

A fixed commit qualifies if all of these hold:

1. It fixes wrong behaviour caused by **using data as if it were current when it was too old,
   of unknown age, superseded, or timed on the wrong clock** (wrong output, a wrong action,
   a rejected request, a crash).
2. The fix is local (one or two functions) and the buggy code ran (not only tests or docs).
3. "Stale" in the commit message refers to time or versions of outside data, not to stale
   configuration entries, stale devices in a registry, stale comments, stale build symbols,
   or stale references to UI state (React refs).

Candidates are reviewed in `git log` order per project; the first qualifying ones are taken,
at most three per project, so no single project dominates. Rejected candidates are listed with
the reason.

## Conversion

Each case is written twice in the model language, in `cases/<id>.py`:

* `before`: the buggy logic, read from the parent of the fix commit. Outside inputs become
  `read`s from sources whose declarations (clock, skew, missing timestamps, versions, read
  duration) follow what the project's code and documentation say about them. The action the
  bug got wrong becomes a `sink`, with the freshness the project's own fix or documentation
  implies (for example the token lifetime, the poll interval, the cache max-age).
* `after`: the same, with the project's fix applied as the project wrote it, then expressed
  with the checker's constructs where the project used ad-hoc code (for example a manual
  `now - ts < ttl` test becomes a `check`). If the project's fix cannot be expressed so that the
  checker accepts it, that is reported.

Conversion rules:

1. Values from outside the program are `read`s; values the program computes are `derive`s.
2. Time-consuming steps keep their bounds: network calls use the timeout the code sets, or
   are unbounded (`max_ms=None`) if none is set; `await` without a timeout is unbounded.
3. Manual age tests in the code are kept as manual tests (`now`, `ts`, `sub`, `if`) in
   `before`; the checker gets no credit for them.
4. Nothing in `before` is fixed or tidied beyond removing unrelated code.

## Scoring

* **Caught:** the checker reports an error at the statement that corresponds to the buggy
  line, and the error's reason matches the bug (for example "check ... then unbounded step"
  for a time-of-check/time-of-use bug).
* **Caught, other reason:** an error at the right place for a different reason.
* **Missed:** no error at the bug line.
* **After accepted:** the fixed version passes the checker (a test of false alarms on the fix).

Each case is also run in the simulator (300 seeded runs of `before` and `after`) to confirm
that the model reproduces the misbehaviour and that the fix removes it.

## Ablation

Every case is also scored with the checker's planted weakenings (`no_time`: proofs never
expire; `no_pc`: decisions ignored; `min_derive`), to show which rule each catch depends on.

## Baselines

No existing Python, TypeScript, C++ or Go type checker or common linter has a notion of data
age, so the baseline for every case is "no warning". This is stated, not measured.

## Threats to validity

The conversions are made by the same party that built the checker, and the source and sink
declarations are judgment calls. To limit this, every declaration cites the line of the
project's code or documentation it comes from, and `before` and `after` share every
declaration.

## Amendment 1 (made after selecting cases, before converting or scoring any)

While reading the selected diffs it became clear that in most of these bugs the faulty line
(for example a misplaced timeout test) and the place where the stale value is used are
different statements. "Caught" is therefore split in two, and the reason must match:

* **Caught at the faulty line:** an error at the statement the project's fix changed, for the
  reason the bug happened (wrong clock, missing timestamp, re-stamping, unchecked use).
* **Caught at the stale use:** an error at the statement that consumes the stale value, saying
  the value is not proven fresh, where the bug is precisely that this value was stale there.
* **Caught, other reason:** an error at either place whose reason is not the bug (for example a
  value that was just fetched and is wrong for another reason).

Each case also records whether the fix, written with `check`, is accepted, and whether a
developer using the discipline could still write the same bug (residual risk), with reasons in
`review.json`.

Rejected candidates after reading the diff (in log order): google-auth 01d3770, 9fc7b1c
(type of `expires_in`), 032fb8d (schema), 738611b (refresh threshold tuning); botocore
f141cc2b (race on a missing value: absence, not age), 61b29023 (date type parsing);
cachecontrol 85ac9a5 (float/int TTL), eb28322 (feature); requests-cache 28c4802, 917e3f9
(parsing), 33a6a03 (premature expiry), 999a7a6, e28aebe (request flags), a300510 (on closer
reading the effect is entries not being deleted, not stale data served), 940930e (too strict,
not stale); aiohttp 6a07c17 (host-only flag), 1a389a5 (performance), 45f99f6 (overflow);
SWR c712631 (too many refreshes, not stale); TanStack Query example-only commits, a05df6a
(performance); client-go a35bc8f (type of tombstone object); PX4 70c74cb7 (internal target
not reset: lifecycle, not data age); ArduPilot 73ca41da8 (performance), 9771a00e7 and
0b7a56e2f (fresh data wrongly reported stale, not stale data used); Home Assistant
7f3a60b18 (notification ordering inside a library), d62952920 (missing key: absence).
