# Study 4: results

22 December 2026. Scored by `evaluate.py` on the frozen checkers and the frozen cases (commit
`c70354f`, 22 December 2026 13:14 IST), with figures in `results.json` and a per-case review in
`review.json`. The method was registered (`METHOD.md`, 21 December 2026 19:59 IST) before any
repository was searched. `sensitivity.py` was written after the first scoring run; its variants
are labelled as such and are not results.

## The registered expectations, first (METHOD section 3)

| Expectation | Result | Held? |
|---|---|---|
| Fewer than 15% of screened matches qualify | 18 used of 600 (3%); 29 qualifying in all (4.8%) | yes |
| At least 5 qualifying part-V cases before the cap | 15 (reached at match #158) | yes |
| Fewer than 5 qualifying part-T cases | 3 | yes |
| If at least 5 T cases: T-M1 ≥ 1 | not applicable (3 cases) | — |
| All part-V buggy versions flagged by v0.2 | 15 of 15 | yes |
| 20% to 60% of part-V fixes accepted (with or without assumptions) | 9 of 15 (60%); 9 of the 12 expressible (75%) | at the edge; see below |
| "Refresh on rejection" among the two most common fix techniques | 1 of 18 (tied last of five techniques) | **no** |

## Headline

- **The time rule is still untested.** T-M1 = 0 on 3 part-T cases (fewer than 5, so the
  registered reading is "still untested", a fourth inconclusive result). Across all 18 cases the
  time rule changed no verdict, with either checker. Over four studies and 50 real bugs it has
  never changed one.
- **Every buggy version was flagged**: 18 of 18 by v0.1, 18 of 18 by v0.2, and 18 of 18 by the
  naive baseline B0. As in every earlier study, the catches come from "outside data must be
  checked before it is used", which B0 matches.
- **v0.2 on fresh bugs: 1 of the 4 fixes its own constructs apply to was accepted.** Only 5 of the
  18 cases could use v0.2's objects (C1 in `cases/CONVERSION.md`); in the other 13, v0.2 runs the
  v0.1 program and gave the same verdicts as v0.1, as its conservative-extension theorem says it
  must. The 9 accepted fixes are mostly those 13 (8 of the 9), and there the accepted fix is
  usually the `check` the conversion rules write for a re-read.
- **Three limits of the checkers' precision were found** (section "What the fixes show"), each
  of which rejects a correct pattern.

## Part T, per case

| Case | v0.1 (before) | Time rule needed | v0.1 fix | v0.2 (before) | v0.2 fix | Simulator before (300 runs) |
|---|---|---|---|---|---|---|
| #110 Consul | caught at faulty line | no | rejected | caught at faulty line | rejected | 0 |
| #190 Vault | caught at faulty line | no | rejected | caught at faulty line | rejected | 0 |
| #511 kubectl | caught at stale use | no | rejected | caught at faulty line | rejected (model limit) | 259 |

- **#190 Vault** is the clearest real example of the problem in four studies: the watcher
  re-stamped a lease served by a cache with the time of arrival, hiding that it was already
  5 seconds old. v0.1 flags the re-stamp itself (rule 4: never re-stamp a value with the current
  time), not through the time rule.
- **#110 Consul**: the stored state is loaded and used after an unbounded gap; it is flagged
  because the proof is lost on storage, with or without the time rule.
- **#511 kubectl**: the pod list is never checked, so every eviction is flagged as "never
  checked", again with or without the time rule.
- **Why the time rule never decides:** in all 18 cases the buggy code never checks the stale value
  at all. A rule about how a proof decays cannot matter when there is no proof. Real code in these
  four studies forgets to check; it does not check and then wait too long.
- **Simulator:** #110 and #190 show 0 violations in 300 runs: the simulator's unbounded waits are
  capped at 20 s (study 3 found the same), below Consul's 7-day bound, and it does not model a
  cache's Age. #511 is reproduced (259 of 300).
- **T-M4 to T-M6:** no weakening and no 10× scaling changed any part-T verdict.

## Part V

| Measure | Result |
|---|---|
| V-M1: buggy versions flagged by v0.2 | 15 of 15 (10 at the faulty line, 5 at the stale use) |
| V-M2: fixes, v0.2 | 9 accepted (none needed an assumption), 3 rejected (all Inc), 3 not expressible |
| V-M2 on the cases with v0.2 objects | #3 accepted; #5, #6, #76 rejected (Inc) |
| V-M3: simulator search on the 3 rejected fixes (3,000 runs) | #5 244, #6 205, #76 811 violating runs |
| V-M4: v0.1 on the same cases | 15 of 15 flagged; fixes 9 accepted, 2 rejected, 4 not expressible |
| V-M5: B0 | flags all 15 buggy versions; flags 6 of the 11 fixes v0.1 can express |
| V-M6: simulator before, 300 runs (v0.2 runtime) | violations in 15 of 15 cases (16 to 297 runs) |

**Reading V-M2 against the expectation.** 9 of 15 is 60%, the top of the registered range; 9 of
the 12 expressible fixes is 75%, above it, which the registered reading would call "looser than
intended". But that figure mostly measures the conversion: in 8 of the 9 accepted fixes the
fix re-reads or tests a value, and the conversion rules write that as a `check`, which both
checkers accept by construction. On the 4 cases where v0.2's own constructs apply, 1 fix of 4 was
accepted (25%), inside the range. The honest summary is that study 4 gives v0.2 four real tests,
not fifteen.

**What v0.2 changed relative to v0.1**, on the 4 object cases:
- **#3**: v0.2 accepts the create-only fix that v0.1 cannot express. This rests on choice C3
  (a create-only write written as `pre ver`), which favours v0.2 and is the first thing a blind
  converter should test.
- **#5**: v0.1 accepts the fix (read the in-memory nomination, then check); v0.2 rejects it,
  because the victims are deleted by name. v0.2's rule is that when a delete relies on a value
  that is not an object observation, the target itself must be freshly read; the scheduler's
  victims come from its snapshot.
- **#6, #76**: both checkers reject the fix: neither fix checks the fact the bug is about (the
  pod's extra resources come from a cache in both versions; the topic's partitions are still
  taken from the assignment by name).
- The **V-M3 search** found violating interleavings for all three rejected fixes in the model.
  For #76 these are plausible in the real system (an assignment that names a re-created topic can
  still keep partition numbers that exist in the new topic, which the fix allows by design). For
  #5 and #6 they depend on victims or bindings changing between the scheduler's snapshot and the
  call. All are hypotheses about the real systems, not confirmed bugs.

## What the fixes show

**Fixes accepted.** v0.1: 9 of 18 (all in part V); v0.2: 9 of 18. None in part T.

**Why the part-T fixes are rejected**, from the error messages and the sensitivity variants:
- **#110 Consul**: the fix still lets a server rejoin when its last-seen file is missing (written
  by versions before the fix) or when the recorded time is in the future (after a clock step
  back). Both are real paths in the fix; with them changed to refuse, the fix is accepted
  (sensitivity S1).
- **#190 Vault**: the first renewal is sent before any test (a real path in the fix). But even
  with it guarded, v0.1 rejects the loop (S2), which leads to the first limit below.
- **#511 kubectl**: the first eviction uses the pod list with no check (unchanged by the fix), the
  fix keeps the old pod when the re-read fails, and the decision to retry is taken on the
  previous attempt's pod. With the first two removed, the third remains (S3): the 0 ms default
  bound applies to the retry decision, which in the real code is made 5 s before the eviction.

**Three limits of the checkers found here** (none was known before this study):
1. **v0.1 loses a proof carried around a loop.** In a loop that checks, sleeps and uses the value
   at the top of the next iteration, the loop analysis widens the growing age to "unbounded", so
   even a correctly guarded periodic renewal (Vault, S2) is rejected. This is exactly the
   check-then-wait pattern the time rule was designed for: the checker as built cannot accept the
   correct version of the pattern it was meant to police.
2. **v0.2 loses object identity when a variable may hold one of two observations of the same
   view**: after an `if` that re-reads an object on one path (kubectl's "keep the old pod on
   error"), or at the head of a loop that re-reads it (S4). The fix is then rejected as "not an
   object" rather than judged.
3. **v0.2's rule for non-object inputs is strict**: an action that relies on a value that is not
   an object observation needs both that value and the target freshly read (0 ms), even with a
   UID precondition on the target (#5, S5).

**Not expressible: 4 of 18** (v0.1), 3 of 18 (v0.2): a lock (#13), a check the operating system
makes at the time of use (#43), refresh after the server's rejection (#158), and a create-only
write (#3, v0.1 only). Study 3's "act, observe the rejection, refresh, retry" shape appears once.

**B0.** B0 flags the same 18 buggy versions as both checkers. On the 14 fixes v0.1 can express,
B0 flags 9 and v0.1 rejects 5; B0 agrees with all 5 rejections, and its other 4 flags are false
alarms on values computed from checked data (#5, #17, #77, #119). So the checkers' measurable
advantage over B0 in this study is fewer false alarms on correct fixes, not more catches.

## Threats to validity (METHOD section 8), as they turned out

- **Same hands.** The rules, the checkers, the conversions and the scoring script come from the
  same author and AI assistant. Choice C3 favours v0.2; choices for constants (#190) and for
  modelling project signals as `Superseded` (#26, #73, #77, #103, #107) are mine. The 5 blind
  cases (#5, #6, #76, #119, #511) are the check on this; it has not been done.
- **Conversion stand-ins dominate part V.** Most accepted fixes are accepted because the
  conversion rules turn "re-read" or "test the value" into a `check`. A measure of acceptance on
  such cases says more about the rules than about the checker.
- **Errors found after freezing**, reported and not changed: #511's frozen fix in v0.1 includes an
  unchecked first eviction that the fix did not touch, so part of its rejection is not about the
  fix. Its v0.2 rejection is caused by limit 2 above, not by a conversion error (first described
  as a conversion error in conversation; on reading the checker it is not).
- **Scoring-script rules** (markers that match several statements; B0 walking into loops) were
  fixed before the first run and are written in `evaluate.py`.
- **Simulator.** It does not reproduce #110 or #190, so the time-related bugs are confirmed only
  by reading the projects' code and tests.
- **Repository and search-term choice** (METHOD section 8) stand as registered.

## What this means for the project

1. **The time rule.** Four studies, 50 real bugs, no verdict changed, and now a precision limit
   that rejects the correct form of the pattern it targets. The evidence does not support the time
   rule as the project's main contribution. The registered rule for a fair test (at least 5 T cases)
   has not been met, so this is still not a clear negative result; but the next version should
   either fix limit 1 and seek a dedicated test, or demote the time rule to a secondary feature.
2. **v0.2.** It had four real tests on fresh bugs and accepted one fix, on a choice that favours
   it. Its constructs fit Kubernetes and almost nothing else in this sample (C1). Limits 2 and 3
   are concrete things to fix.
3. **Re-stamping (#190)** and **storage that drops proofs (#110)** caught real bugs in this study
   without the time rule. These simple rules, plus "check before use", are what the evidence
   supports so far.
4. **Blind conversion** of the 5 set-aside cases is the most useful next check, because the
   biggest uncertainty in part V is the conversion.

## Acknowledgements

This study was carried out with the help of Claude (Anthropic), an AI assistant, under the
author's direction. The author directs the work and reviews the results.
