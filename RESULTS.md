# Results

All figures from the last run (14 December 2026; re-run unchanged on 17 and 21 December 2026). Raw output in `results/`; real-bug study in [evaluation/real-bugs/RESULTS.md](evaluation/real-bugs/RESULTS.md); Kubernetes controller study in [evaluation/kubernetes/RESULTS.md](evaluation/kubernetes/RESULTS.md).

## Example programs (`tests/run_corpus.py`)

| Id | Description | Expected | Verdict | Runs with violation (of 300) |
| --- | --- | --- | --- | --- |
| F01 | sensor value used without a check | reject | reject | 95 |
| F02 | check, then use at once | accept | accept | 0 |
| F03 | check, then an unbounded await, then use (time-of-check/time-of-use) | reject | reject | 124 |
| F04 | check <= 50 ms, sleep 30 ms, sink needs <= 100 ms: still covered | accept | accept | 0 |
| F05 | check <= 50 ms, sleep 60 ms: proof no longer covers the 100 ms sink | reject | reject | 5 |
| F06 | source can lack timestamps but Unknown is not handled | reject | reject | 67 |
| F07 | Unknown and Expired degrade to a display that shows the age | accept | accept | 0 |
| F08 | a derived value is as old as its oldest input | reject | reject | 2 |
| F09 | a constant sent under a branch on unchecked data (stale decision) | reject | reject | 66 |
| F10 | checked, cached, later loaded and used: the proof does not survive storage | reject | reject | 124 |
| F11 | loaded from cache, then checked, then used | accept | accept | 0 |
| F12 | re-stamping a value with the current time | reject | reject | 27 |
| F13 | manual wall-clock age test instead of check | reject | reject | 17 |
| F14 | checked once before a loop, used on every iteration | reject | reject | 0 |
| F15 | read and checked inside the loop | accept | accept | 0 |
| F16 | freshness contract on a parameter, kept by caller and callee | accept | accept | 0 |
| F17 | callee spends longer than the parameter contract allows | reject | reject | 0 |
| F18 | unchecked legacy call between check and use | reject | reject | 101 |
| F19 | versioned replica: Superseded not handled | reject | reject | 0 |
| F20 | versioned replica: all reasons handled | accept | accept | 0 |
| F21 | repeat 3 x 20 ms after a 30 ms check: 30+60+sink time <= 100 | accept | accept | 0 |
| F22 | repeat 4 x 20 ms after a 30 ms check exceeds 100 ms | reject | reject | 29 |
| F23 | decision under a checked branch condition | accept | accept | 0 |
| F24 | monotonic elapsed time is allowed (and needs no check) | accept | accept | 0 |

24/24 verdicts as expected. Accepted programs: 0 violations. Three rejected programs showed no violation in 300 runs: F14 (the loop rarely ran long enough to exceed 100 ms with 10 ms steps), F17 (the callee breaks its own contract, but this caller passes a younger value than the contract requires) and F19 (an unhandled `Superseded` arm; the simulated replica rarely changed between read and check). These are rejections of real rule violations that the simulator's environment seldom triggers.

## Randomised soundness test (`tests/fuzz_soundness.py`)

| Checker | Programs | Accepted | Runs of accepted | Violating runs | Programs with a violation | Fresh-sink uses |
| --- | --- | --- | --- | --- | --- | --- |
| sound | 50,000 | 17,561 | 351,220 | **0** | 0 | 98,499 |
| planted bug: no_time (proofs never expire) | 50,000 | 21,294 | 425,880 | 2,942 | 642 | 171,130 |
| planted bug: no_pc (decisions ignored) | 50,000 | 18,140 | 362,800 | 675 | 171 | 104,812 |
| planted bug: min_derive (youngest input wins) | 50,000 | 17,647 | 352,940 | 187 | 34 | 99,691 |
| planted bug: no_skew (library ignores clock skew) | 50,000 | 17,561 | 351,220 | 103 | 80 | 111,292 |

Rejected programs (sound checker): 15,909 of 97,317 sampled runs actually misbehave; the rest are rejected for paths or timings the few sampled runs did not hit, or are false alarms (the checker is conservative).

Clock contract broken on purpose (`--contract-breach`, 20,000 programs): 23 violating runs of 141,480 runs of accepted programs. The declared skew is a real assumption; the `Future` reason catches only part of its breaches.

## Run-time library (`tests/test_lib.py`)

15/15 unit tests pass. The library was written after the real-bug study and was not part of it.

## Kubernetes controller study (17 December 2026, added in 0.1.1)

Pre-registered (method committed before the bug list was opened), on Sieve's list of 46
controller bugs: 11 qualified, all staleness by version, none check-then-wait. Frozen v0.1.0
checker, cases frozen before scoring.

| Measure | Result |
| --- | --- |
| M1: time rule needed | 0 of 11 |
| M2: buggy versions | 11 caught at the faulty line (all from the discipline: any unchecked use of cache data is flagged) |
| M3: project fixes | 0 accepted, 7 rejected, 4 not expressible in v0.1 (UID preconditions on delete) |
| M4: weakenings | no verdict changes |
| M5: simulator | no evidence either way (cannot model a lagging API server) |
| M6: bounds ×10 | no change (all bounds are 0 ms) |

Full report: [evaluation/kubernetes/RESULTS.md](evaluation/kubernetes/RESULTS.md).

## Version 0.2 checker (added in 0.2.0, experimental)

Figures in `results/fuzz2_*.json`, `results/corpus2.json`, `results/conservative.json`.

| Test | Result |
| --- | --- |
| 24 v0.2 example programs × 400 simulated runs | All verdicts as expected; 0 violations in accepted programs |
| 50,000 random programs with objects | 0 violations in 96,440 runs of 4,822 accepted programs; every discharge rule used |
| Eight planted checker bugs (W1–W8) | All found (10 to 711 violating runs each, 20,000 programs) |
| Three broken assumptions (A3, A5, A7) | All visible (20 to 85 violating runs) |
| v0.1 programs (78 named, 20,000 random) | Same verdicts and error locations as v0.1; identical simulator runs |
| 11 study-2 cases under v0.2 (design data) | Buggy 11/11 flagged; fixes 1 accepted, 1 accepted under A7, 9 rejected; 9 of 11 predictions held |

Full reports: [evaluation/kubernetes-v02/RESULTS.md](evaluation/kubernetes-v02/RESULTS.md).

## Study 3 (21 December 2026, added in 0.2.0)

Pre-registered; 194 candidates screened (one retry-bug list, the Acto and OAT operator-bug lists).

| Measure | Result |
| --- | --- |
| Part T: qualifying retry bugs | 3 of 70 |
| T-M1: time rule needed | 0 of 3 (fewer than 5 cases: still untested) |
| T-M2: buggy versions | 2 caught at the faulty line, 1 at the stale use |
| T-M3: project fixes | 1 accepted, 2 not expressible (act, observe rejection, refresh, retry) |
| B0 baseline | same verdicts as the checker |
| Part V: qualifying operator bugs | 0 of 124 distinct bugs; v0.2 untested on fresh bugs |

Full report: [evaluation/study3/RESULTS.md](evaluation/study3/RESULTS.md).

## Study 4 (22 December 2026, added in 0.2.1)

Pre-registered; 600 commits matching symptom words in 8 projects screened; 18 cases scored.

| Measure | Result |
| --- | --- |
| Part T: qualifying check-then-wait bugs | 3 (Consul, Vault, kubectl) |
| T-M1: time rule needed | 0 of 3 (fewer than 5 cases: still untested); 0 of all 18 |
| Buggy versions caught | 18 of 18 by v0.1, by v0.2 and by baseline B0 |
| Fixes accepted | v0.1: 9 of 18 (4 not expressible); v0.2: 9 of 18 (3 not expressible); part T: 0 of 3 |
| v0.2 on cases where its constructs apply | 4 cases; 1 fix accepted, 3 rejected (Inc) |
| B0 on expressible fixes | flags 9 of 14 (v0.1 rejects 5; B0's other 4 are false alarms) |
| Precision limits found | 3 (loop widening in v0.1; object merge and non-object inputs in v0.2) |

Full report: [evaluation/study4/RESULTS.md](evaluation/study4/RESULTS.md).

## Version 0.3 checker (22 December 2026, unreleased, experimental)

| Test | Result |
| --- | --- |
| Refinement of v0.2: 170 named + 40,000 random programs | accepts everything v0.2 accepts; errors a subset of v0.2's |
| 50,000 random programs with R11–R15 near-misses | 0 violations in 135,120 runs of 6,756 accepted programs |
| Planted checker bugs W9–W13 (20,000 programs each) | all found (21 to 3,559 violating runs) |
| Broken receiver assumption A9 | visible (4,288 violating runs) |
| Predictions on design data (studies 1–4) | 8 of 10 held; D2 failed as worded (study 1's old miss), D8 failed (limit L4) |

Full report: [evaluation/v03-design-data/RESULTS.md](evaluation/v03-design-data/RESULTS.md).
