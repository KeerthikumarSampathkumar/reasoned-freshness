# Project status: parked (decided 25 December 2026)

Reasoned Freshness is **parked, not abandoned**. Release 0.3.0
([10.5281/zenodo.25527446](https://doi.org/10.5281/zenodo.25527446)) is the last version, and
everything in it stays public, reproducible and tested by the workflow.

## Why

- Five studies (73 real bugs; four of them pre-registered) found that staleness is almost always about
  **identity or version**, and that the time rule (a freshness proof that decays) was **never
  needed**. A sixth study of the same kind would most likely repeat that.
- The approach has low novelty, and no outside demand for it was found.
- The Keyed Values corpus study goes first.

## Still open, and still useful

- **Blind conversion of 10 cases** by an independent person
  ([instructions](../evaluation/blind/INSTRUCTIONS.md),
  [cases](../evaluation/blind/CASES.md)). Contributions are welcome at any time and will be
  scored and published as described there.

## Idea for later: done as study 6 (28 December 2026)

Run as a pre-registered study; see [study 6 results](../evaluation/study6/RESULTS.md). The
time rule was needed by a few real bugs (T-M1 = 5 by the registered rule; 2 to 4 distinct bugs read
conservatively). The original plan follows.


A study aimed at **stale cached values** (TTL and invalidation bugs), where Reasoned Freshness and
Keyed Values overlap, designed as a **falsification attempt**: look specifically for bugs where an
elapsed-time check is the only correct fix. If such bugs exist in numbers, the time rule earns a
place; if not, the negative result stands more firmly.

Prior art to cite if this is revived: Sieve, "Automatic Reliability Testing for Cluster Management
Controllers" (OSDI 2022), stale-state testing of Kubernetes controllers; and Acto (SOSP 2023).
