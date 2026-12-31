# Study 8: full read (phase 2)

31 December 2026, after the feasibility run passed (`FEASIBILITY.md`, commit `b617bdf`) and the
P4 to P6 candidate lists were committed (`SOURCES_phase2.md`, commit `34fb040`). Same readings as in
the feasibility run (listed in `FEASIBILITY.md`), applied the same way.

Records: `sites.csv` has every taken line of P1, P3, P4, P5 and P6 (including the Betaflight lines
skipped under Amendment 1). **All ArduPilot (P2) lines are in `sealed_sites_P2.csv`**, which is
sealed; only its hash (`sealed_sites_P2.csv.sha256`) and the counts below are public until the seal
ends (see Amendment 2 for why the whole project is sealed, not only the U line). The P1, P3 and
P2 rows already read in phase 1 are unchanged (checked line by line against the phase 1 files).

## Counts

| Project | Lines taken | Decision sites | F | of which F-R | N | U | X |
|---|---|---|---|---|---|---|---|
| P1 PX4 | 23 | 8 | 6 | 1 | 2 | 0 | 0 |
| P2 ArduPilot | 21 | 10 | 4 | 0 | 3 | 1 | 2 |
| P3 cFS | 25 (cap) | 6 | 2 | 1 | 3 | 0 | 1 |
| P4 F Prime | 25 (cap) | 5 | 0 | 0 | 3 | 0 | 2 |
| P5 Apollo | 25 (cap) | 9 | 3 | 0 | 6 | 0 | 0 |
| P6 Betaflight | 25 (cap; 83 `lib/` lines skipped) | 3 | 2 | 0 | 1 | 0 | 0 |
| **All** | **144** | **41** | **17** | **2** | **18** | **1** | **5** |

P1 stays at 8 sites: the feasibility read stopped at its 8th site (line 23), and METHOD section 6
says the feasibility sites are the first 8. **This is a reading of the plan, stated here:** P1 was
not read past line 23 for sites 9 and 10. P2 reached its 10th site at line 21.

## What the counts show, and what they do not

- Only P2 and P5 came near 10 sites. In P3, P4 and P6 most sampled lines were not decision sites:
  operating-system timeout arguments, status of a call just made, and the code's own wait loops and
  timers. **The search pattern catches many lines that do not decide on an old value**; this is a
  weakness of the pattern, reported, not fixed.
- In F Prime the word `VALID` matched mostly file-path checks. Its two telemetry sites are X: the
  value is read from the telemetry store and handed to a sequence, and whatever acts on it is in a
  sequence file, outside the code read.
- N (18) and F (17) are close. Most N are messages checked as they arrive.
- 2 of 17 F sites give a reason for the bound (F-R). The other 15 state the bound, often in a
  parameter or flag text, without saying why that value.
- One U, in ArduPilot, sealed. Scoring against the expectations and the usability bar is left to
  `RESULTS.md` (phase 4), after the reproduction attempt (phase 3).

Written with the help of Claude (Anthropic), an AI assistant, under the author's direction: the
AI read the code and proposed each class; the author reviews and commits.
