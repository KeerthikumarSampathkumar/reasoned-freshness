# Study 8: feasibility run (phase 1) and the choice of P5 and P6

31 December 2026, after `SOURCES.md` and the candidate lists were committed (commit `47d1659`,
16:40 IST). Records: `sites_feasibility.csv` (PX4 and cFS, every line taken) and, for ArduPilot,
`sealed_feasibility_P2.csv`, which is **sealed** (METHOD 5.6) because it contains a U; only its hash
(`sealed_feasibility_P2.csv.sha256`) and the counts below are public until the seal ends.

## Counts

| Project | Lines taken | Decision sites | F | of which F-R | N | U | X |
|---|---|---|---|---|---|---|---|
| P1 PX4 | 23 | 8 | 6 | 1 | 2 | 0 | 0 |
| P2 ArduPilot | 18 | 8 | 4 | 0 | 2 | 1 | 1 |
| P3 cFS | 25 (the cap) | 6 | 2 | 1 | 3 | 0 | 1 |
| **All** | **66** | **22** | **12** | **2** | **7** | **1** | **2** |

P3 reached 6 decision sites, not 8, within its 25 lines: many cFS candidate lines are timeout
arguments of operating-system calls, status words for telemetry and unit-test support code.

## The feasibility bar (METHOD section 6): **passed**

| Condition | Result | Met? |
|---|---|---|
| (a) at least 20 decision sites reached within 25 lines per project | 22 | yes |
| (b) X at most 25% of decision sites | 2 of 22 (9%) | yes |
| (c) every U has a two-time scenario with the lines read | 1 of 1 (in the sealed file) | yes |

So the study goes on to the full read (phase 2).

## Readings applied, stated so they can be checked

These follow METHOD 5.1 ("not decision sites") and were applied the same way in all three projects:

- **A code's own timers are not decision sites**: a wait loop's timeout, a throttle on a periodic
  check, a time limit on the vehicle's own activity (for example a guided-mode time limit). They
  measure time, not the age of a value produced elsewhere.
- **Status words and log text are not decision sites** (formatting).
- **Test-support code whose directory is not excluded by name** (`argus_hal_test.c`, `ut-stubs`,
  `ut-coverage`) is not a decision site.
- **A message or command checked as it is received** (a checksum, a length, an argument range) is a
  decision site of class N: the value is used in the same cycle it arrived.
- **F-R needs a reason for the bound**, not only a statement of what the check does. Two F sites have
  one (P1, a TECS output newer than the transition; P3, re-latching the time reference before the
  local clock can wrap around it); ten do not.
- **X is decided within the site's own budget.** P3's X (#13, time since the tone) depends on whether
  that time is bounded elsewhere; P3's #16, read later as its own site, shows a re-latch bound in the
  flywheel logic. #13 stays X, as the budget rule requires.

## The seal

The U is in ArduPilot. Its record, its two-time scenario and the lines read are in the sealed file.
**Limit of the seal:** the candidate lists are public, so a reader who reads ArduPilot's first 18
candidate lines could find the site; the seal holds back naming and the scenario, not discovery.
Before any report: a reproduction attempt in ArduPilot's simulator (phase 3, METHOD 5.5). Nothing
goes to the maintainers without one.

## P5 and P6 (METHOD 3.2), chosen 31 December 2026, before any of their code was read

The LFX Insights collection "Autopilot & Flight Control Software" was read by the author in a
browser (screenshots kept): it reports 13 projects or repositories and lists 12 projects, by
contributors: PX4, Betaflight, ArduPilot, MAVLink, Apollo, QGroundControl, Dronecode Project, Inc.,
MAVSDK, Donkeycar, Paparazzi UAS, OpenHD, Neptus.

Applying the rule (public GitHub repository, mainly C or C++, not P1 to P4, sorted by repository
name, first two):

| Sorted | Repository | Main language | Taken? |
|---|---|---|---|
| 1 | ApolloAuto/apollo | C++ (see note) | **P5** |
| 2 | betaflight/betaflight | C | **P6** |
| | autorope/donkeycar, LSTS/neptus, mavlink/mavlink | Python, Java, Python | no (language) |
| | mavlink/MAVSDK, OpenHD/OpenHD, paparazzi/paparazzi, mavlink/qgroundcontrol | C++ or C | not reached |
| | Dronecode Project, Inc. | an organisation, no main repository | no |

Pinned commits (`git ls-remote`, 31 December 2026): P5 `ApolloAuto/apollo` master
`706a47a971c1a8d6f671fe86c0bb58c4a35d014e`; P6 `betaflight/betaflight` master
`851c83bf7cb854457f3a38afac178d6a1473de47`.

**Note on language.** GitHub's language bar could not be read by the fetch tool. As a substitute,
bytes of source files at the pinned commit were counted by extension: Apollo has 16.6 MB of C++ and
8.4 MB of C/C++ headers against 18.9 MB of JavaScript (much of it a web front end); Betaflight is
almost all C and headers. The author is asked to confirm GitHub's first language for Apollo; if it is
not C or C++, Betaflight becomes P5 and mavlink/MAVSDK P6 (the next eligible in the sort),
recorded by a dated amendment before any of their code is read.

Written with the help of Claude (Anthropic), an AI assistant, under the author's direction.
