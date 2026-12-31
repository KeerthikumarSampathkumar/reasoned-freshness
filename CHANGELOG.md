# Changelog

## 0.6.0 (31 December 2026)

- **Study 8 (pre-registered 31 December 2026): do open-source flight and robotics programs check
  how old a value is before they act on it?** A feasibility reading study, not a checker test.
  41 decision points sampled mechanically from PX4, ArduPilot, NASA cFS, F Prime, Apollo and
  Betaflight: 17 check the value's age against a stated bound (only 2 say why that bound), 18
  cannot be stale by construction, 1 is unchecked and 5 could not be decided. The unchecked one,
  in ArduPilot's Topotek gimbal driver, was reproduced in
  ArduPilot's simulator (SITL) and reported as ArduPilot issue #35974; at the pinned commit only the
  mount log uses the value. 4 of 10 written expectations held. Three amendments, one written after
  the result (reporting followed ArduPilot's public-issue policy instead of a private contact).
  `evaluation/study8/`.

## 0.5.0 (31 December 2026)

- **Study 7 (pre-registered 31 December 2026): do credential consumers need the time rule?** 126
  commits from the credential code of the AWS, Azure and Google Go SDKs, go-spiffe, External Secrets
  and cert-manager; 8 bugs scored. T-M1 = 2 (rare by the registered rule): a Google auth token
  checked and then sent with an unbounded request, and a cached Vault token checked and then used
  for a read (the latter resting on Vault's default bounds). v0.1 flagged all 8 buggy versions, the
  baseline B0 only 4. Fixes accepted: 4 of 6 expressible. Three cases added to the blind pack.
  `evaluation/study7/`.

## 0.4.0 (28 December 2026)

- **Study 6 (pre-registered 28 December 2026): does any real bug need the time rule?** A
  falsification attempt in the setting most favourable to it: commit histories of CoreDNS,
  Caffeine, CockroachDB, Envoy, grpc-go and Cassandra, and GitHub security advisories about
  expiry. 23 cases scored. T-M1 = 5 (4 without the case whose wait was added by conversion): by
  the registered rule the earlier negative result is falsified; read conservatively, 2 to 4
  distinct bugs need the rule. v0.1 flagged all 23 buggy versions, the baseline B0 only 14 (the
  first study where it missed any). Fixes accepted: 20 of 23 (v0.1), 21 (v0.3; one through the
  documented-refusal rule A9). `evaluation/study6/`.

## 0.3.0 (22 December 2026)

Version 0.3 of the checker (experimental) and the fifth, pre-registered study. The v0.1 and v0.2
checkers are unchanged; v0.3 is in new files and frozen for study 5
(`evaluation/study5/FROZEN_CHECKER_V03.sha256`).

- **v0.3 (experimental):** design registered before code (`docs/DESIGN-v0.3.md`, 22 December 2026,
  with five recorded amendments) and formal changes (`docs/FORMAL-v0.3.md`). New files
  `rf/ir3.py`, `rf/checker3.py`, `rf/runtime3.py`; v0.1 and v0.2 unchanged. Loop heads widen to
  program thresholds (R11); merged observations of one view (R12); `Inc` restated and I-fresh-pre
  (R13); `sink_try` / `act_try` with receiver checks, assumption A9 (R14); create with `pre absent`
  (R15). Tests: refinement of v0.2 (`tests/test_refinement3.py`), soundness and planted bugs
  W9–W13 and the A9 breach (`tests/fuzz_soundness3.py`); predictions on design data
  (`evaluation/v03-design-data/`): 8 of 10 held, a fourth limit (L4) found.
- **Study 5 (pre-registered 22 December 2026):** v0.3 frozen and tested on fresh bugs; 600 commits
  screened (study 4's unscreened matches and six new projects), 23 cases converted and frozen,
  scored with all three checkers. N-M1 = 0 (v0.3's new rules changed no verdict: a negative
  result); time rule needed 0 of 8 part-T cases (its first fair test: a negative result); all
  buggy versions caught; fixes accepted 8 / 7 / 7 of 20 (v0.1 / v0.2 / v0.3); L4 hit twice; 0
  violating runs for v0.3-accepted fixes; 3 conversion errors found after the freeze, reported with
  corrected verdicts. `evaluation/study5/`.

## 0.2.1 (22 December 2026)

The fourth study; no change to either checker.

- **Study 4 (pre-registered 21 December 2026):** stale-state fixes found by symptom words in the
  commit histories of 8 projects; 600 commits screened, 18 cases converted and frozen, scored
  with both frozen checkers. Time rule needed 0 (3 part-T cases: still untested); all buggy
  versions caught by both checkers and by the baseline; fixes accepted 9 of 18 by each checker;
  v0.2's constructs applied to 4 cases and accepted 1 fix. Three precision limits found (loop
  widening in v0.1; object merging and non-object inputs in v0.2). `evaluation/study4/`.

## 0.2.0 (21 December 2026)

Version 0.2 of the checker (experimental) and the third, pre-registered study. The v0.1 checker
files are unchanged and still frozen; the v0.2 checker is in new files and frozen for study 3.

- **v0.2 (experimental):** requirements on identity, version and monotone quantities, conditional
  writes as proofs, stable facts and links (design and formal core registered before any code;
  four recorded amendments). Tested on example programs, 50,000 random programs, eight planted
  checker bugs and three broken assumptions. **Not yet tested on any bug it was not designed from.**
- **Study 3 (pre-registered):** 194 candidates screened; 3 retry bugs scored (all caught, time rule
  needed 0, 1 fix accepted, 2 not expressible); no qualifying operator bug for v0.2.
- The entries below record the steps in the order they were committed.

### study 3 completed (18-21 December 2026)

- `evaluation/study3/`: sources (`SOURCES.md`, Amendment 1), screening of 194 candidates
  (`candidates.csv`, `SCREENING.md`), the 3 converted part-T cases frozen before scoring
  (`cases/`, `CASES.sha256`), scoring (`evaluate.py`, `results.json`, `review.json`) and
  `RESULTS.md`.
- Part T: 3 retry bugs, all caught; time rule needed 0 (fewer than 5 cases: still untested);
  1 fix accepted, 2 not expressible (act, observe rejection, refresh, retry).
- Part V: no qualifying bug in the Acto or OAT lists; v0.2 untested on fresh bugs.
- CI re-checks the study 3 hashes and figures.

### v0.2 checker frozen, phase 0b stage 2 (18 December 2026)

- `evaluation/kubernetes-v02/`: the 11 study-2 cases in v0.2 form, re-scored (design data, not
  evidence). Buggy versions 11/11 flagged; fixes 1 accepted, 1 accepted under A7, 9 rejected,
  each rejection matched by a failure in the simulated model; 9 of 11 registered predictions
  held (misses: RMQ-648, PXC-725, both stricter than predicted).
- `rf/runtime2.py`: the oracle also checks actions taken because an owner was seen absent.
  `rf/checker2.py`: clearer message when a target is chosen by name. All v0.2 tests re-run.
- `evaluation/study3/FROZEN_CHECKER_V02.sha256`: the v0.2 checker, simulator and the v0.1 files
  they import, frozen before study 3 opens any bug list. CI checks it.

### v0.2 checker, phase 0b stage 1 (18 December 2026)

New files only; the v0.1 checker files are unchanged (hashes still match).

- `rf/ir2.py`, `rf/checker2.py`, `rf/runtime2.py`: v0.2 model language (objects, links, version
  witnesses, monotone guards, actions with preconditions), checker, and simulator with ground
  truth (incarnations, revisions, lagging views, snapshot groups, an oracle for Age, Inc,
  NoRollback and Mono).
- `examples/corpus2.py`, `tests/run_corpus2.py`: 24 v0.2 example programs, all verdicts as
  expected, 0 violations in accepted ones.
- `tests/fuzz_soundness2.py`: 50,000 random programs, 0 violations in 96,440 runs of 4,822
  accepted programs; planted bugs W1–W8 and broken assumptions A3, A5, A7 all found.
- `tests/test_conservative.py`: v0.2 gives every v0.1 program tested the same verdict, the same
  error locations and the same simulator runs; messages differ only where P4 now names clocks.
- `docs/DESIGN-v0.2.md` section 11 and `docs/FORMAL-v0.2.md`: four amendments found while
  building, before study 3 opens any bug (NoRollback needs `pre ver`; only a set stable field
  is stable; a timestamped view cannot be in a snapshot; clarifications).
- CI runs the v0.2 tests too.

### study 3 method registered (18 December 2026)

- `evaluation/study3/METHOD.md`: pre-registered method for study 3. Part T tests the time rule on
  check-then-wait bugs (timeout studies, TaxDC); part V tests the v0.2 rules on fresh identity and
  version bugs (Acto and OAT bug lists). Committed before any of these lists was opened, and
  before the v0.2 checker exists. The v0.2 checker must be built and frozen before screening.

### v0.2 design registered (18 December 2026)

Documents only; no code changed. The v0.1 checker hashes still match.

- `docs/DESIGN-v0.2.md`: v0.2 rules (identity, version, stable facts, conditional writes,
  monotone quantities, P4, P5), what is checked statically and at run time, security model
  (assumptions A1–A8), test plan, conversion rules, and predicted verdicts. Committed before the
  v0.2 checker is written and before any study-3 bug is opened.
- `docs/FORMAL-v0.2.md`: formal core: world model, syntax, discharge rules, meaning of each
  requirement, soundness and conservative-extension statements with proof sketches.
- Reading the 11 Kubernetes fix commits showed that a UID link binds the child that was observed,
  not the one deleted: 5 of the 11 fixes delete by name without a precondition. v0.2 requires both
  bindings.

## 0.1.1 (17 December 2026)

Documentation and evaluation only. **The checker, simulator and library are unchanged**: the
hashes in `evaluation/real-bugs/FROZEN_CHECKER.sha256` still match.

- Added a second, pre-registered real-bug study on Kubernetes controllers
  (`evaluation/kubernetes/`): method registered before the bug list was opened, screening of all
  46 bugs in Sieve's list, 11 cases frozen before scoring, results and per-case review. Result:
  the time rule was needed in 0 of 11 cases; v0.1 accepted none of the projects' fixes.
- Concept note: abstract, a results section for the new study, two related-work rows
  (time-graded modal types; session guarantees and bounded staleness), updated limitations and
  next steps.
- README and RESULTS.md: the new study's headline figures.
- GitHub Actions: also checks the Kubernetes cases' hashes and re-runs that study.

## 0.1.0 (17 December 2026)

First public release (built on 14 December 2026): model-language checker, simulator, run-time
library for Python, randomised soundness tests, and a study of 18 real stale-data bugs.
Zenodo DOI 10.5281/zenodo.25330423.
