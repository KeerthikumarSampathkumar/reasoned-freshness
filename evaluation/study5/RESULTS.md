# Study 5: results

22 December 2026. Scored by `evaluate.py` on the frozen checkers (v0.1, v0.2, and v0.3 in
`FROZEN_CHECKER_V03.sha256`) and the frozen cases (`CASES.sha256`, commit `1fe3873`, 22 December
2026 18:11 IST). Figures are in `results.json`, a per-case review in `review.json`, and the
conversion errors found while reading the scores, with corrected verdicts, in `review.py` /
`review_corrections.json`. The method was registered (`METHOD.md`, commit `19bb228`, 16:42 IST)
before any study-5 repository was searched. `evaluate.py`'s rules were written into it before its
first run (SHA-256 of the script at that run:
`e80704d668a23ffb4455621cd96bdd4d868efffff98c286159f8e9a7f4c36fc8`; unchanged since).

## The registered expectations, first (METHOD section 3)

| Expectation | Result | Held? |
|---|---|---|
| Fewer than 15% of screened matches qualify | 27 of 600 (4.5%); 23 used | yes |
| At least 5 qualifying cases in all | 23 (8 part T, 15 part V) | yes |
| N-M1 between 1 and 4 | **0** | **no** |
| At least one fix of the shape "act, observe the refusal, refresh, retry" | one (#206), **not expressible** in any form | **no** (none scored) |
| At least one fix hit by L4 (N-M4 ≥ 1) | 2: #8, #239 | yes |
| No buggy version newly accepted by v0.3 | none: 23 of 23 caught by v0.3 | yes |
| No violating run for any v0.3-accepted fix | 0 of 300 for each of the 7 | yes |

## Headline

- **v0.3's new rules changed no verdict (N-M1 = 0).** With 23 cases, the registered reading is a
  **negative result for v0.3's new rules on fresh bugs**. The main reason is visible before any
  score: only 2 of the 23 cases have anything v0.3's new rules apply to (#125 uses `sink_try`;
  #17 uses objects), because most real fixes here re-read or add a staleness test, which v0.1
  already handles (`cases/CONVERSION.md`, C1 and "Known weaknesses"). No v0.3 rule was recorded on
  any case (N-M2: none of R11-threshold, R12-merge, I-fresh-pre, A9, I-absent).
- **The time rule: first fair test, and a negative result.** With 8 part-T cases (at least 5, as
  the method requires for a fair test), T-M1 = 0: removing the time rule weakened no verdict. In
  every part-T case the value was used without any check at all, so the general rule "check
  outside data before using it" catches the bug on its own. Across five studies and 73 real bugs
  the time rule has never changed a verdict.
- **Every buggy version was flagged** by v0.1, v0.2 and v0.3 (23 of 23 each), and by the
  baseline B0 (23 of 23), as in every earlier study.
- **Fixes: 8 of 20 expressible fixes accepted by v0.1, 7 by v0.2 and v0.3.** B0 lets 7 of the 20
  through. So on fixes the checkers do only about as well as the baseline here; they differ on
  which ones (see "Against the baseline").
- **Three conversion errors were found after the freeze** (in #221, #520, #525). They are not
  changed in the frozen cases; corrected verdicts are reported separately below. One of them
  (#221) turns a rejected fix into an accepted one.

## Part T, per case

| Case | v0.1 / v0.2 / v0.3 (before) | Time rule needed | Fix (v0.1 / v0.2 / v0.3) | Simulator before (300) | Simulator v0.1 fix (300) |
|---|---|---|---|---|---|
| #125 Kafka | faulty line (all) | no | accepted / accepted / accepted | 0 | 0 |
| #221 Istio | faulty line (all) | no | rejected (all); **conversion error E1** | 294 | 63 |
| #356 Pulsar | stale use (all) | no | accepted (all) | 294 | 0 |
| #421 Vitess | faulty line (all) | no | accepted (all) | 0 | 0 |
| #422 Vitess | faulty line (all) | no | accepted (all) | 0 | 0 |
| #480 Istio | stale use (all) | no | not expressible | 0 | — |
| #520 Temporal | faulty line (all) | no | rejected (all) | 174 | 174 |
| #525 Pulsar | faulty line (all) | no | rejected (all) | 226 | 225 |

T-M2: 6 caught at the faulty line, 2 at the stale use. T-M3 (v0.1 fixes): 4 accepted, 3 rejected,
1 not expressible. The simulator finds no violating run in four buggy versions the checkers flag
(#125, #421, #422, #480): in 300 runs its schedules did not produce a gap long enough to break
the bound, or (#125) the stale value only matters in an order the runs did not reach. The checkers'
verdicts on these four rest on the proof rules alone.

## Part V, per case

| Case | v0.1 / v0.2 / v0.3 (before) | v0.1 fix | v0.2 / v0.3 fix | Search on rejected v0.2 fix (3,000) |
|---|---|---|---|---|
| #8 Kubernetes | faulty line | rejected (L4 only) | rejected (L4 only) | 0 |
| #12 Kubernetes | stale use | rejected | rejected | 2,729 |
| #31 Kubernetes | stale use | rejected | rejected | 2,645 |
| #17 Kafka | faulty line | **accepted** | **rejected (needs Inc)** | 0 |
| #18 Kafka | faulty line | accepted | accepted | — |
| #24 Kafka | faulty line | rejected | rejected | 2,630 |
| #206 Argo CD | faulty line | not expressible | not expressible | — |
| #209 Argo CD | faulty line | rejected | rejected | 1,976 |
| #211 Argo CD | faulty line | rejected | rejected | 2,632 |
| #216 Istio | faulty line | rejected | rejected | 2,632 |
| #217 Istio | stale use | accepted | accepted | — |
| #218 Istio | faulty line | rejected | rejected | 2,950 |
| #237 Pulsar | faulty line | not expressible | not expressible | — |
| #238 Pulsar | stale use | accepted | accepted | — |
| #239 Pulsar | faulty line | rejected (L4 only) | rejected (L4 only) | 0 |

V-M1/V-M4: 11 caught at the faulty line, 4 at the stale use, by all three checkers. V-M2 (v0.2
fixes): 3 accepted, 10 rejected, 2 not expressible.

## What the rejected fixes show

The 13 fixes v0.3 rejects fall into five groups (per case in `review.json`):

1. **The fix detects only one kind of staleness (#24, #211, #216, #218).** Each fix adds a
   version or generation test and acts as before when the test finds nothing. In the model the
   same value can also be stale in ways the test cannot see, and the search finds violating runs
   in about 88–98% of 3,000. These rejections are correct *in the model*; whether they are false
   alarms for the real systems depends on the 0 ms default bound (study 2's default), which is
   much stricter than what these projects need.
2. **The fix moves to another cache and adds no check (#12, #31).** Also correct in the model
   (violating runs found); in reality #31 relies on the update's resourceVersion conflict, which no
   registered v0.2 requirement covers.
3. **Limit L4 (#8, #239), N-M4 = 2.** The fixes re-read and check the value they act on, but
   the decision to re-read was taken from the earlier cached value, and the checkers reject a stale
   branch condition even when it only decides whether to try. The search finds no violating run
   (0 of 3,000 each): **two false alarms of a limit already known from v0.3's design data**
   (Nomad #43). This was expected (N-M4 ≥ 1 held).
4. **The model cannot follow a cleared value (#520, #525, choice C10).** The real code does not
   act after clearing; the model does not track values, so the action stays reachable. A
   limitation of the model language, not of a checker.
5. **Path left unchanged by the fix (#209).** The cache-hit path still returns cached manifests
   without a check; rejected as written.

And one rejection on v0.2's own construct:

- **#17 (Kafka broker epochs), v0.2 and v0.3 reject a fix v0.1 accepts.** The fix compares the
  incarnation the fetch came from with the one the metadata cache has; v0.2 does not credit a
  comparison between two views (it asks for `pre ver` on the action). The search finds no violating
  run (0 of 3,000): a **false alarm of v0.2 on the one case where its objects apply**. As in
  study 4 (1 of 4), v0.2's objects did not make a real fix acceptable.

## v0.3 (N-M1 to N-M5)

- **N-M1 = 0.** v0.3 gave the same verdict class as v0.2 on every buggy version and every fix.
  Registered reading: negative result for v0.3's new rules on fresh bugs.
- **N-M2: no v0.3 rule was recorded** on any case. #125's `sink_try` is handled, but its Rejected
  arm needs no discharge (`server_checks` is empty, C7), so A9 is not used.
- **N-M3:** fixes accepted / rejected / not expressible: v0.1 8 / 12 / 3; v0.2 7 / 13 / 3;
  v0.3 7 / 13 / 3.
- **N-M4 = 2** (#8, #239).
- **N-M5:** 0 violating runs of 300 for each of the 7 fixes v0.3 accepts (#125, #356, #421,
  #422, #18, #217, #238). No soundness problem showed on real cases.

## Against the baseline (V-M5)

B0 flags every buggy version (23 of 23) and 13 of the 20 expressible fixes. The checkers reject
12 (v0.1) or 13 (v0.2, v0.3). They disagree on six fixes:
- v0.1, v0.2 and v0.3 accept, B0 flags: **#125, #217, #238** (B0 sees an unchecked variable at
  the action: in #125 the request itself, which needs no freshness; in #217 and #238 a value
  derived from, or standing for, a checked one).
- B0 passes, the checkers reject: **#8, #239** (limit L4; no violating run found).
- B0 passes, v0.1 accepts, v0.2 and v0.3 reject: **#17** (needs Inc; no violating run found).

So on this set **the checkers are not clearly more precise than B0 on fixes** (3 fixes better,
2 or 3 worse); their advantage is that every rejection comes with a reason and a place, and the
simulator can test it.

## Conversion errors found after the freeze (METHOD 5.3: reported, not changed)

| Error | Case | What | Frozen verdict | Corrected verdict |
|---|---|---|---|---|
| E1 | #221 | the Superseded arm re-reads the push context **without a check**, against CONVERSION.md's own rule (re-read = read + check) | fix rejected (all three) | **fix accepted** by v0.1 and v0.3; 0/300 violating runs in both simulators |
| E2 | #520 | cell `activity_info` declared without the reasons a stored message can have (Expired, Unknown) | fix rejected | still rejected (C10), same errors otherwise |
| E2 | #525 | cell `load_data`, same | fix rejected | still rejected (C10) |

With E1 corrected, fixes accepted become 9 of 20 for v0.1 and 8 of 20 for v0.2 and v0.3; no
other figure changes, and N-M1 stays 0.

## What study 5 says, plainly

1. **v0.3's extensions were not tested by these bugs.** Real stale-state fixes in eight large
   projects are overwhelmingly "re-read", "add a version or generation test" or "use a newer
   view"; loops, merges, refusal-and-retry and create-if-absent hardly occur in the code the
   fixes concern. v0.3 is sound on the cases it accepted, but it added nothing here.
2. **The time rule has now had a fair test and was not needed.** Five studies, 73 bugs, zero
   verdicts changed by it.
3. **What carries all the catches is the simplest idea** (outside data must be checked before
   use), which the baseline B0 also has. The checkers' precision on fixes is about B0's.
4. **Where the checkers lose fixes, the reasons are mostly the model's strictness** (0 ms default
   bounds, a test that detects one kind of staleness, a cleared value the model cannot follow) and
   one known limit (L4). Two rejections (#8, #239) and v0.2's rejection of #17 are false alarms
   by the simulator's evidence.

## Threats to validity (as registered, and what happened)

- **Same hands.** The author and the AI assistant designed v0.3, chose the projects, screened,
  converted and scored. Three conversion errors were found by us after the freeze; the blind
  sample (#17, #125, #238, #239, #356) has not yet been converted by anyone else.
- **Conversion stand-ins** (read + check for re-reads; Superseded arms for manual tests) make
  accepting those fixes easy by construction; 7 of the 8 accepted fixes use one.
- **Model, not system:** every verdict and simulator run is about the model under its
  assumptions.

## Acknowledgements

Scored and written with the help of Claude (Anthropic), an AI assistant, under the author's
direction. The author directs the work and reviews the results.
