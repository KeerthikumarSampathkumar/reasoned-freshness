# Study 8: sources for the full read (phase 2)

31 December 2026, after the feasibility run was committed (commit `b617bdf`, 16:56 IST). As in
phase 1, each project was fetched at its pinned commit and its candidate lines were recorded with
the unchanged `build_candidates.py` before any of them was read; the script printed only counts.

| Id | Repository | Pinned commit | Candidate lines | Files |
|---|---|---|---|---|
| P4 | nasa/fprime | `ea3fc9362f008c31cad5bc398034f5c789ef207c` | 27 | 15 |
| P5 | ApolloAuto/apollo | `706a47a971c1a8d6f671fe86c0bb58c4a35d014e` | 228 | 105 |
| P6 | betaflight/betaflight | `851c83bf7cb854457f3a38afac178d6a1473de47` | 1,554 (348 outside `lib/`) | 281 |

- **P5 and P6 confirmed.** The author read Apollo's GitHub page on 31 December 2026: Languages
  C++ 76.5%, TypeScript 6%, Python 5.6%, others below; latest commit `706a47a`, the pinned one. So
  P5 is Apollo and P6 is Betaflight, as FEASIBILITY.md said; no fallback is needed.
- **P4 (F Prime)** has one submodule, `googletest`, not checked out (test framework). Most of F
  Prime's matching lines are in test folders, which METHOD 4.1 excludes, hence only 27 candidates.
- **P6 (Betaflight):** see AMENDMENTS.md, Amendment 1 (vendored libraries under `lib/` skipped,
  written before any P6 line was read).

## Files

- `candidates_P4.csv` (`e0141dfe0d12c63e818e98fd3bdab9596603cbc499d12fc8d8611dfad142d92f`)
- `candidates_P5.csv` (`87d68b34138f69209494c260ce53404436421b541747d7a2424c8cd96b4eba8a`)
- `candidates_P6.csv` (`770b14b8a2e2af6e84b909ca828a85380359b8cf2cba3e45e6f822ed29bd6478`)
- `build_candidates.py` unchanged (`acc80614fe6fb44bcee66af21e6362e6d293ffa452c6ac29193a4ee2809a3134`)
- `AMENDMENTS.md`

## Next

Reading: P1 to P3 continue in sample order up to 10 decision sites each (the feasibility sites are
their first ones); P4 to P6 are read up to 10 decision sites each, all within 25 lines per project
(P6's `lib/` lines not counted). ArduPilot's records stay sealed.
