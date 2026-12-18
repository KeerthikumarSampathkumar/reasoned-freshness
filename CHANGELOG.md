# Changelog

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
