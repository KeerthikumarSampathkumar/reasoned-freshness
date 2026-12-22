# v0.3: tests and design data

22 December 2026. The v0.3 checker (`rf/checker3.py`, `rf/ir3.py`, `rf/runtime3.py`) was built
after `docs/DESIGN-v0.3.md` was registered (commit `a22cdb5`, 22 December 2026 16:01 IST). The
v0.1 and v0.2 checkers are unchanged and still match their frozen hashes. Five amendments made
while building are in the design's section 11.

**Nothing here tests v0.3 on bugs it was not designed from.** The randomised tests check that the
checker keeps its promise in the model; the predictions are on design data (the 50 cases of studies
1–4, which were read while designing it). A fresh, pre-registered study (study 5) is needed.

## Tests of the checker (DESIGN section 8)

| Test | Result |
|---|---|
| Earlier tests (v0.1, v0.2, studies 1–4) | all pass; frozen checker hashes unchanged |
| Refinement (Theorem 3): 170 named programs + 20,000 random v0.1 and 20,000 random v0.2 programs | v0.3 accepts everything v0.2 accepts; errors a subset of v0.2's; 2 named programs get fewer errors, 40,000 random programs identical verdicts |
| Soundness: 50,000 random programs (v0.2 generator extended with R11–R15 near-misses) | 6,756 accepted; **0 violations in 135,120 runs of accepted programs** |
| Each new rule used by accepted programs | R11 thresholds 1,348; R12 merges 794; I-fresh-pre 1,227; A9 server checks 1,370; I-absent 1,367 |
| Planted checker bugs (20,000 programs each) | all found: W9 1,674, W10 104, W11 21, W12 3,559, W13 102 violating runs |
| Broken assumption A9 (receivers accept stale requests) | visible: 4,288 violating runs |

Figures: `results/fuzz3_results.json`, `results/fuzz3_weakened.json`, `results/fuzz3_breach.json`,
`results/refinement3.json`.

## Predictions on design data (DESIGN section 8)

From `predictions.py` (figures in `predictions.json`). D6–D8 use fixes **re-written** with v0.3's
new statements after v0.3 was registered (marked "re-conversion"); all others use the frozen cases.

| # | Prediction | Result |
|---|---|---|
| D1 | every verdict v0.2 accepted stays accepted | **held** |
| D2 | every buggy version of studies 1–4 is still flagged | **failed as worded**: study 1's SWR1 is missed, as it was by v0.1 and v0.2 (study 1's one miss). No new miss. |
| D3 | Vault #190: guarded variant S2 accepted; frozen fix rejected only at the unguarded first renewal | **held** (S2: v0.2 rejected, v0.3 accepts) |
| D4 | kubectl #511 frozen v0.2 fix rejected for Inc, no "not an object" | **held** |
| D5 | scheduler #5: frozen fix (victims by name) still rejected; S5 (UID precondition) accepted | **held** (S5: 0 violating runs in 300) |
| D6 | eviction #3 as a create with `pre absent` accepted; buggy version flagged | **held** (re-conversion) |
| D7 | HIVE-20349, KAFKA-8341, etcd #158 with `sink_try` accepted under A9 | **held** (re-conversions; 0 violating runs each) |
| D8 | Nomad #43 with an OS-checked `sink_try` accepted under A9; #13 stays not expressible | **failed** (see below) |
| D9 | study 4's part-T fixes as frozen stay rejected (0 of 3) | **held** |
| D10 | the time rule changes no verdict on any real bug | **held** |

**D8.** The fix (`client/allocdir/alloc_dir.go`, commit `81504bce`) still decides, from what the
earlier directory walk saw, whether an entry is a regular file; it then opens the file inside an
`os.Root` (the operating system refuses paths leaving the root) and re-checks the opened file's
type. Written either way (with or without that re-check), v0.3 rejects it: the walk's stale
answer is a branch condition, and a branch condition stays attached to everything inside the
branch, including actions protected again by a fresh check or a server check. This is a fourth
precision limit (**L4**, FORMAL-v0.3 section 7): a stale decision that only *filters* an attempt
is treated like a stale decision that justifies the action. The rule is unchanged since v0.1;
v0.3 does not address it.

## What this shows, and what it does not

- The three limits study 4 found (L1–L3) are removed in the model, and the shapes studies 3 and 4
  could not express (refresh on rejection, create-only writes, a check the receiver makes) can now
  be written and are accepted when written as the projects wrote them, under a cited receiver
  assumption (A9).
- The checker is not made looser: it still flags every buggy version it flagged before, the
  randomised test finds no violation, and every planted unsound shortcut is caught.
- A fourth limit (L4) was found on the way.
- **None of this is evidence that v0.3 helps on real code.** The predictions were made by the same
  person who chose and wrote the cases, and the re-conversions were written knowing v0.3's rules.
  Study 5 must test v0.3 on bugs not yet read, and should record, case by case, whether any of
  R11–R15 was needed for the verdict.

## Acknowledgements

Built and tested with the help of Claude (Anthropic), an AI assistant, under the author's
direction. The author directs the work and reviews the results.
