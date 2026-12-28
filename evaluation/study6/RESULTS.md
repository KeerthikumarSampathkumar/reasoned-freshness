# Study 6: results — does any real bug need the time rule?

28 December 2026. Scored by `evaluate.py` (study 5's script with paths changed and the study-6
summary added; its rules were written into it before its first run, SHA-256 of the script at that
run `b346a37fe547d4ecd9e014bc1abb744caf4ce7930c148e9288dcb0bfbdae7a0c`, unchanged since) on the
frozen checkers and the frozen cases (`CASES.sha256`, commit `1f71d99`, 28 December 2026 20:08 IST).
The method was registered at commit `3452d6b` (19:34 IST) before any source was searched. Figures
are in `results.json`; a per-case review is in `review.json`.

## The answer, by the registered rule

**T-M1 = 5 of 23** (A#4, A#135, A#137, A#148, A#149). METHOD section 2 reads T-M1 ≥ 3 as:
**the negative result of studies 1 to 5 is falsified — real bugs exist that need the time rule.**

That is the registered result. It holds under the sensitivity the conversion announced in advance
(without A#135, CONVERSION.md C3: T-M1 = 4). But reading the five cases one by one shows that it
rests on fewer independent bugs than the number suggests, and this has to be said in the same breath:

| Case | Needs the time rule? | What the catch rests on |
|---|---|---|
| A#137 Caffeine | **yes** | the deadline was checked before the user's loader ran and not again before the reload committed; the loader is a real, unbounded call. The simulator finds violating runs (31/300) and none after the fix. |
| A#148 CockroachDB | **yes** | AWS credentials checked against their 1 h lifetime are used up to 10 min later (the storage timeout). Depends on that bound: at 10x bounds the case is missed. The simulator found no violating run in 300. |
| A#149 CockroachDB | yes, **same code as A#148** | its parent predates #148's fix; a second fix to the same race. |
| A#135 Caffeine | yes, **with a caveat** | the gap between the check and the act is a preemption point, written as a wait by choice C3; the code has no wait there. |
| A#4 CoreDNS | **no — an artifact** | the catch is on a path the fix does not change (serving stale after an upstream call); the bug itself (served without verifying) is not an age violation. |

Counted conservatively — dropping the artifact (A#4), counting A#148 and A#149 once, and setting
aside the added wait (A#135) — there are **2 distinct buggy code paths** that need the time rule:
Caffeine's reload outliving its entry and CockroachDB's credentials expiring in flight. By the
same table that is "such bugs exist but are rare; no rate is claimed". **The honest summary:
the time rule is needed by real bugs, but by few of them — 2 to 4 here, depending on how the
caveats are read, out of 23 chosen from the setting most favourable to it.**

## The registered expectations (METHOD section 7)

| Expectation | Probability given | Result | Held? |
|---|---|---|---|
| At least 5 qualifying cases | 80% | 23 | yes |
| At least 10 qualifying cases | 55% | 23 | yes |
| At least 5 cases labelled E1 | 55% | 19 | yes |
| At least 3 cases labelled CW | 25% | 5 | yes (beat the estimate) |
| T-M1 ≥ 3 (falsified) | 15% | 5 (2 to 4 after the caveats) | **yes, by the registered rule** |
| T-M1 = 1 or 2 | 25% | — | no (but see the conservative count) |
| T-M1 = 0 | 60% | — | **no** |
| Part B gives fewer qualifying cases than part A | 70% | B 12, A 11 | no |
| Every buggy version flagged by v0.1 | 85% | 23 of 23 | yes |

The author's main expectation (T-M1 = 0) failed. That is what a falsification attempt is for.

## Other findings

1. **For the first time, the checker beats the baseline on buggy versions.** B0 (flag any use of
   outside data not checked on the same path) flags only **14 of 23** buggy versions. It cannot see
   any case where the value was checked and then used later or against the wrong bound: it misses
   all five CW cases, A#245 (checked against the longer of two lifetimes), A#179 and B#114
   (re-dated values) and A#4. v0.1 flags all 23. In studies 1 to 5, B0 caught every buggy version.
2. **Fixes.** v0.1 accepts 20 of 23 fixes, v0.3 21 (B0 passes 22). Rejected: A#4 (the unchanged
   path), A#148 (the fix's 15–30 s refresh window does not cover a 10 min request: by the model's
   bounds the fix is not enough), A#149 under v0.1. The fix acceptance rate is much higher than in
   studies 4 and 5 (about half), because most fixes here add an explicit validity check.
3. **v0.3 differs from v0.1 once.** A#149's fix retries when S3 refuses expired credentials; v0.3's
   rule for documented refusals (A9) accepts it, v0.1 cannot. This is the first real case where a
   v0.3 rule changed a verdict (study 5 had none).
4. **Elapsed time is the meaning of these values.** 19 of 23 fixes need an age or expiry bound (E1)
   and could not be replaced by a re-read or a version check — unlike studies 1 to 5, where
   staleness was by identity or version. Most of them (11) were still "never checked" (NC).
5. **Soundness on real cases.** 0 violating runs in 300 for each of the 21 fixes v0.3 accepts.

## What this does and does not show

- It shows that the setting chosen (TTL caches, credentials, tokens) contains real bugs of exactly
  the check-then-wait kind the time rule was designed for, that the checker catches them, and that
  the simple baseline does not.
- It does not show that such bugs are common: 2 to 4 of 23, in a sample chosen to find them, and
  in three projects. Studies 1 to 5 (73 bugs from general stale-state searches) had none.
- Two of the catches depend on conversion choices stated before scoring (A#135's added wait; A#148's
  10 min request bound), and one count is an artifact of the marker rule (A#4).

## Threats to validity

- **Same hands.** The author and the AI assistant chose the projects, screened, converted and
  scored. The blind sample (A#70, B#12, B#15, B#89, B#103) awaits an independent converter; none of
  the five time-rule cases is in it.
- **Reading shortfalls** stated in SCREENING.md (long commit messages searched rather than read in
  full) and CONVERSION.md (diffs read without the full parent code for some cases).
- **Project choice** for part A was a judgement, made for time-limited values.
- **Model, not system.**

## Acknowledgements

Scored and written with the help of Claude (Anthropic), an AI assistant, under the author's
direction. The author directs the work and reviews the results.
