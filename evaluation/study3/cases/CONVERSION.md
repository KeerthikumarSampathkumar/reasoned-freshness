# Study 3, part T: how the 3 cases were converted

21 December 2026. Written with `cases.py` before either checker or the simulator was run on any
case. The rules are those of METHOD section 5.2 (study 1's conversion rules, and the non-Kubernetes
rules of study 3), applied as follows.

## Choices common to all three

- **Outside values** are `read`s. Each source's declaration cites the project's code or
  configuration: no time kept with the value means `may_lack_ts=True`; a value that can be
  replaced by a newer one (a segment location, a coordinator) means `versioned=True`; a call's
  timeout is `max_ms`, or unbounded where the code sets none.
- **The action** is a `sink`. Its freshness bound comes from the project where it gives one (the
  7-day delegation-token lifetime for SPARK-27515). Where the project gives none (HIVE-20349,
  KAFKA-8341), the bound is 0 ms, the default of study 2.
- **Gaps with no bound** (a split run later by a task scheduler; an application running for days
  before an AM attempt fails) are `await None`.
- **Nothing in `before` is fixed or tidied.**

## Fixes that cannot be expressed (METHOD 5.4)

The fixes of HIVE-20349 and KAFKA-8341 have the same shape. They **act on the old value, let the
server reject the action, then look the value up again and retry**: the next replica and finally
the broker for Hive; a new FindCoordinator request after `NOT_COORDINATOR` for Kafka.

- v0.1 has no action whose failure the program can observe and handle.
- v0.2's conditional writes (R4) are the closest construct: the server's rejection is what makes
  acting on an old value safe. But a refused `act` has no effect and no result the program can
  branch on, so the retry with a fresh look-up cannot be written either.

Both fixes are therefore recorded as **not expressible**, not as false alarms. This is reported as
a finding for v0.3: "act optimistically, observe the rejection, refresh, retry" is the fix pattern
in two of the three cases.

## SPARK-27515

The fix (SPARK-23361) makes a new AM attempt obtain new delegation tokens before using them. Under
study 1's rule, the project's fix is "expressed with the checker's constructs": the fresh tokens
are a new `read`, and their use is guarded by a `check` against the 7-day lifetime, which a token
just obtained passes. The fix applies only when a principal and keytab are given; without them the
AM still uses the submission tokens. That is outside the fix's scope and is not modelled.

## v0.2 form

The v0.2 form of each case is the same program. DESIGN-v0.2.md section 10 registers conversion
rules only for Kubernetes, and v0.2 gives v0.1 programs the same meaning (FORMAL-v0.2.md,
Theorem 2). T-M7 compares the two checkers on these programs.

## Markers

| Case | faulty (statement the fix changed or replaces) | use (stale value acted on) |
|---|---|---|
| HIVE-20349 | `sink query_host loc` | `sink query_host loc` |
| KAFKA-8341 | `sink group_request coord` | `sink group_request coord` |
| SPARK-27515 | `load t launch_context` | `sink hdfs_access t` |

## Blind sample

All three cases are set aside for independent conversion by someone blind to the verdicts
(SCREENING.md, "Outcome of phase 1").

## Acknowledgements

Converted with the help of Claude (Anthropic), an AI assistant, under the author's direction. The
author directs the work and reviews the results.
