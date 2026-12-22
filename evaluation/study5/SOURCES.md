# Study 5: sources (phase 1a)

22 December 2026, after `METHOD.md` and `FROZEN_CHECKER_V03.sha256` were committed (commit
`19bb228`, 22 December 2026 16:42 IST). Nothing in this file required reading any match: only
counts were shown while building it.

## S1. Matches 601–805 of study 4's list

205 commits, taken from `evaluation/study4/matches.csv` in their recorded order: 116 from
`kubernetes/kubernetes` (R1) and 89 from `apache/kafka` (R8). The clones made for study 4 are used
(heads in `evaluation/study4/SOURCES.md`), so these are exactly the commits listed there.

## S2. New projects

Cloned from GitHub on 22 December 2026 with `git clone --filter=blob:none --no-checkout`
(git 2.43.0). Only the default branch was searched, at this head:

| # | Repository | Default branch | Head commit | Matches in window |
|---|---|---|---|---|
| N1 | `argoproj/argo-cd` | master | `f1e80edb557cf3012cfb9c2e31cb13132b7bb8df` | 53 |
| N2 | `istio/istio` | master | `73b1bd7e7dd668b36c2fe89152d392924c16eada` | 115 |
| N3 | `temporalio/temporal` | main | `bfe4c2477330620d88e02345543117d6bd0757bf` | 138 |
| N4 | `apache/pulsar` | master | `3bd60105d94031c8352b1e875d15c47334d00416` | 76 |
| N5 | `apache/hbase` | master | `92b89a6cdd2cc0743011e03d1c2be7b40883b58d` | 20 |
| N6 | `vitessio/vitess` | main | `2686f82a10ccb7ed6abbd580457cc49a1790cde6` | 44 |
| | **All** | | | **446** |

All six could be cloned. The search is study 4's, run by script with the expression read from
`evaluation/study4/METHOD.md` section 4.2; author dates 2019-01-01 to 2026-11-30; merges excluded.

## Screening order (`matches.csv`)

S1 first, in study 4's order (column `study4_order`), then S2: newest first by author date within a
project (ties in `git log` order), 10 matches from N1, then N2, … N6, repeating; a project with none
left is skipped. 651 matches in all; the cap of 600 (METHOD section 4) means matches 1 to 600 at
most are screened: S1 205 (R1 116, R8 89) and S2 395 (N1 53, N2 102, N3 100, N4 76, N5 20, N6 44).
Screening may stop earlier, when both parts have 15 qualifying cases.

## Acknowledgements

Phase 1a was carried out with the help of Claude (Anthropic), an AI assistant, under the author's
direction. The author directs the work and reviews the results.
