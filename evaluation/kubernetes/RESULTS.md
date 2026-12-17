# Kubernetes controller study: results

Scored on 17 December 2026 with the frozen Reasoned Freshness 0.1.0 checker (hashes in
`evaluation/real-bugs/FROZEN_CHECKER.sha256`) on the 11 cases frozen in `CASES.sha256`
(uploaded at 20:24 IST, commit `e51ccd5`, before any case was scored). Method: [METHOD.md](METHOD.md),
registered at commit `6e5eddf`. Screening: [SCREENING.md](SCREENING.md). Conversion choices:
[CONVERSION.md](CONVERSION.md). Per-case output: `results.json`; per-case review: `review.json`.

```
python3 evaluation/kubernetes/evaluate.py
```

## Headline

**The time rule caught nothing (M1 = 0), as predicted before the bug list was opened.** All 11
bugs are staleness by version: a controller restarts, reads from an API server whose cache is
behind, and acts at once on an older version of an object. None involves a wait between a check
and an action, so the rule that a freshness proof wears off over time has nothing to act on.

**The checker flagged all 11 buggy versions, but this says little,** because it would flag any
code that acts on cache data without a check, stale or not. And **it rejected every one of the 7
project fixes it could be given; the other 4 cannot be written in v0.1 at all.** v0.1 accepts
none of the 11 real fixes. For Kubernetes controllers, the v0.1 discipline is satisfiable only by
never acting on cached data, which no working controller can do.

This is a negative result for v0.1 on this kind of bug, and it is the main thing the study shows.

## Results by measure

| Measure | Result |
| --- | --- |
| **M1** time rule needed (caught with it, worse without it) | **0 of 11** |
| **M2** verdicts on the buggy versions | 11 caught at the faulty line; 0 at the stale use only; 0 other reason; 0 missed |
| **M3** project fixes | 0 accepted; 7 rejected (6 stand-ins, 1 written as the project wrote it); 4 not expressible (METHOD 5.4) |
| **M4** weakenings `no_time`, `no_pc`, `min_derive` | No verdict changes under any of them |
| **M5** simulator reproduces the bug (violations before, none after) | 0 of the 7 written fixes; 4 cannot be assessed (no `after`). Violations appear before in 11 of 11, but for the wrong reason (below) |
| **M6** sink bounds ×10 | No change (every bound is the 0 ms default, and 10 × 0 = 0; noted in CONVERSION.md before scoring) |

| Case | Before | After (fix) | Fix group | Note |
| --- | --- | --- | --- | --- |
| CO-402 | caught at faulty line | rejected | 2, stand-in | |
| CO-407 | caught at faulty line | rejected | 2, stand-in | |
| CK-316 | caught at faulty line | rejected | 2, stand-in | project reverted its own fix |
| ECK-5249 | caught at faulty line | not expressible | 1, precondition | |
| PSMDB-430 | caught at faulty line | rejected | 2, stand-in | |
| RMQ-648 | caught at faulty line | not expressible | 1, precondition | |
| RMQ-653 | caught at faulty line | rejected | 3, monotonicity | written as the project wrote it |
| PXC-716 | caught at faulty line | not expressible | 1, precondition | |
| PXC-725 (+763) | caught at faulty line | not expressible | 1, precondition | |
| ZK-312 | caught at faulty line | rejected | 2, stand-in | |
| ZK-314 | caught at faulty line | rejected | 2, stand-in | |

Excluding CK-316 (whose fix the project withdrew) changes no conclusion: 10 caught, 0 fixes
accepted.

## What the numbers mean, and how strong each claim is

1. **The time rule is still untested on real bugs.** (Strong for this source: 11 of 11 cases
   are version staleness with no wait, confirmed from each bug's issue page or Sieve's test plan.)
   The only check-then-wait bug in Sieve's list, PSMDB-590, had no fix that could be found and was
   rejected at screening. Across both studies, 29 real bugs, the time rule has changed no verdict.
2. **The catches come from the discipline, not from finding these bugs.** (Strong.) Each error
   names the stale value of the real bug, but the same error appears on any unchecked use of cache
   data. This repeats weakness 4 of the first study.
3. **v0.1 cannot express how these projects fixed staleness.** (Strong.) The fixes bind an
   action to an object's identity or version (UID label selectors, ownership tests, UID
   preconditions on delete, resource-version comparison) or use a monotonicity argument (PVCs
   only grow). v0.1 has only time bounds and a `Superseded` reason, no identity, no conditional
   write, and no ordering of versions.
4. **The discipline is unworkable for cached controller data.** (Moderate: shown on these 11
   cases plus one exploratory test below, not in general.) Informer objects carry no observation
   time, so a `check` can only report `Unknown`. Acting in the `Unknown` arm is flagged, so the
   only accepted code never acts.

## Exploratory test (after scoring; not part of the registered results)

To see why the stand-in fixes were rejected, CO-402's stand-in was changed in memory so that
the child objects (the PVC list) are also checked at 0 ms before the delete. The checker then
accepts it. So v0.1 can be satisfied, but only by checking every cache value at 0 ms, which a
real informer cache can never pass. The frozen case files were not changed.

## Simulator (M5)

The simulator reports violations in all 11 buggy versions, but they come from the model's random
source lag (up to 6 s) against a 0 ms bound, not from the version staleness of the real bugs: the
simulator records the source's current version at each read and cannot serve an outdated one.
The stand-in fixes still show violations (21 of 300 runs for the deletion cases, 94 for ZK-314)
for the same reason. M5 therefore gives no evidence either way for this study. CONVERSION.md
predicted this before scoring.

## What this means for v0.2

The study points to what a freshness discipline needs for this kind of code, which is most of
what proposal P2 (version requirements) left open:

* **Version and identity as first-class requirements.** A sink should be able to require "the
  same object incarnation (UID) as observed" or "at least version V", independently of time.
* **Conditional writes as a way to discharge a requirement.** A delete or update with a UID or
  resource-version precondition should count as safe on old data, because the server rejects it
  if the object changed. This is also the AWS October 2025 lesson.
* **Sources that are versioned but have no age.** Informer caches give a resource version and no
  timestamp; checks on them should be about versions, not `Unknown` age.
* **Monotone quantities.** A value that would move a monotone quantity backwards (a smaller PVC
  size) is evidence of staleness.

These are proposals. The frozen v0.1 checker was not changed.

## Threats to validity

* The same party built the checker, converted the cases and scored them. The freeze (cases
  uploaded before scoring) stops verdicts from shaping conversions, but the conversion choices in
  CONVERSION.md are judgment calls; an independent conversion of a sample is still planned.
* The 0 ms default bound (METHOD 5.2) is strict. Every conclusion above holds for any finite
  bound, because informer data has no timestamp, but M6 could not show this, since 10 × 0 = 0.
* Sieve's bugs are those its method finds (by pausing an API server), so they over-represent
  version staleness. This study says nothing about how common check-then-wait bugs are.

## Acknowledgements

Screening, conversion, scoring and this report were done with the assistance of Claude
(Anthropic), directed and reviewed by the author.
