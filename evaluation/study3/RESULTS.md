# Study 3: results

21 December 2026. Run with `python3 evaluation/study3/evaluate.py` (figures in `results.json`;
per-case review in `review.json`). The method was registered before any bug list was opened
(`METHOD.md`, commit `db211e4`, 18 December 2026), with one amendment made before any entry was read
(Amendment 1, commit `07dc5dd`). The v0.2 checker was frozen before screening
(`FROZEN_CHECKER_V02.sha256`, commit `e601083`, 18 December 2026); the OAT list was pinned before it
was read (`c65b549`, 21 December); and the converted cases were frozen before either checker ran on
them (`CASES.sha256`, commit `cc01d19`, 21 December).

## The registered expectations, first (METHOD section 9)

| Expectation (METHOD section 2) | Held? |
|---|---|
| Fewer than 20% of part-T candidates qualify | **Held**: 3 of 70 (4%). Registered for timeout lists; the list used is a retry list (Amendment 1). |
| T-M1 ≥ 1 if at least 5 part-T cases qualify | **Not testable**: only 3 qualified. |
| All part-V buggy versions flagged; 20–60% of part-V fixes accepted | **Not testable**: no part-V case qualified. |

## Headline

- **Part T: T-M1 = 0 with 3 cases. Under the registered interpretation, the time rule is still
  untested** (a third inconclusive result, after studies 1 and 2). Across the three studies, 32
  real bugs, the time rule has not changed a verdict.
- **Why, in these cases:** none of the three buggy versions checks anything before it waits. Each
  observes a value, waits, and acts with no check at all. The time rule is about a proof that decays
  after a check; with no check, there is no proof to decay, so every catch comes from the basic
  discipline ("every use needs a check"), exactly as in studies 1 and 2.
- **Part V: no qualifying case** in either registered list (124 distinct bugs). v0.2 remains
  untested on fresh bugs.

## Part T, per case

| Case | v0.1 verdict (T-M2) | Without time rule | Time rule needed (T-M1) | Fix (T-M3) | v0.2 (T-M7) | Simulator, buggy version (T-M5) | B0 baseline |
|---|---|---|---|---|---|---|---|
| HIVE-20349 | caught at faulty line | same | no | not expressible | before flagged; fix not expressible | 294 / 300 runs | flags the same sink |
| KAFKA-8341 | caught at faulty line | same | no | not expressible | before flagged; fix not expressible | 253 / 300 runs | flags the same sink |
| SPARK-27515 | caught at stale use | same | no | **accepted** | before flagged; fix accepted | 0 / 300 runs (see note) | flags the same sink; accepts the fix |

- **T-M4 (other weakenings):** no weakening (no time rule, decisions ignored, youngest input wins)
  changes any verdict.
- **T-M6 (10× sensitivity):** no verdict changes when every bound and read time is multiplied by 10.
- **T-M7 (v0.2):** the same verdicts as v0.1 on every program, as Theorem 2 predicts for v0.1
  programs.
- **B0 baseline (METHOD section 6):** the naive rule "flag every sink fed by a read with no check on
  the path" gives exactly the same verdicts on all three buggy versions and on the one written fix.
  **On these cases the checker adds nothing over B0.** This matches study 2's observation that its
  catches came from the basic discipline alone.
- **Simulator note:** SPARK-27515's buggy version shows no violation in 300 runs because the
  simulator caps an "unbounded" wait at 20 seconds (`rf/runtime.py`, `UNBOUNDED_MAX`), far short of
  the 7-day token lifetime. This is a limit of the simulator, not evidence about the bug.

## What the fixes show

- **Two of three fixes are not expressible** (HIVE-20349, KAFKA-8341). Both **act on the old
  value, let the server reject the action, then look the value up again and retry**. v0.1 has no
  action whose failure is observed and handled; v0.2's conditional writes make such a rejection
  *safe* but give the program nothing to branch on, so the retry cannot be written. This is the
  clearest design input from study 3: a v0.3 action should be able to return "refused because your
  observation is stale" as a handled reason (like `Superseded` in a `check`), so that
  "optimistic use, then refresh on rejection" can be accepted.
- **SPARK-27515's fix** (obtain fresh tokens first) is accepted by both checkers. Its own scope is
  limited: without a principal and keytab, the application master still uses the old tokens.

## Part V

Both registered lists were screened in full: Acto's 61 bugs and OAT's 63 distinct bugs. None
qualified. Almost all are operations applied correctly to the wrong *current* input (missing
validation, wrong merge logic, missing clean-up), not operations applied to *old* state. Two had
the right shape (stored state from an earlier incarnation, used without an identity check:
mariadb-operator#1023 and tidb-operator#5834) but failed another condition (SCREENING.md). The
v0.2 rules therefore remain tested only on the design data (`evaluation/kubernetes-v02/`), which
cannot count as evidence.

## Threats to validity (METHOD section 8), as they turned out

- **Same hands:** screening, conversion and checker are from the same author and AI assistant. All
  three cases are set aside for blind conversion (next steps).
- **Source change:** none of the three registered part-T lists could be obtained; the replacement
  (a retry list) was chosen before any entry was read, but it is a different kind of list.
- **Small numbers:** 3 cases. The result is a count, not a rate.
- **Readability:** 26 of 194 candidates were unreadable, 15 of them Percona's.
- **Screening rules applied during screening:** three points of application were written down when
  they first arose and applied to every case (SCREENING.md). They are judgments; the per-case
  reasons in `candidates.csv` let others check them.

## What this means for the project

1. The time rule has now had three chances and no real bug has needed it. The registered reading is
   "still untested", not "refuted", because study 3 found too few cases. Finding check-then-wait bugs
   in the wild has proved hard: of 194 screened candidates, none was a staleness bug in which code
   checked, then waited, then acted (such a bug would have qualified for part T).
2. The basic discipline (every use of outside data needs a check, every failure reason handled)
   explains every catch in 32 real bugs.
3. The most useful design input is about fixes, not bugs: "act, observe a staleness rejection,
   refresh, retry" should be expressible.

## Acknowledgements

This study was carried out with the help of Claude (Anthropic), an AI assistant, under the author's
direction. The author directs the work and reviews the results.
