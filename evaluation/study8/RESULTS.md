# Study 8: results. Do open-source flight and robotics programs check how old a value is before they act on it?

A pre-registered feasibility reading study. 31 December 2026.

The method was registered at commit `fe1a689` (16:34 IST), before any project code was read. The
records are as committed:
- candidate lists: `47d1659` and `34fb040`
- feasibility read: `b617bdf`
- full read: `f3235a8`
- reproduction: `1ea7980`

Three amendments are in `AMENDMENTS.md` (see "Deviations" below). The records are in `sites.csv`,
`sealed_feasibility_P2.csv` and `sealed_sites_P2.csv` (both published after the seal ended), and
the reproduction is in `repro/`.

## The answer, within the limits of this study

Six projects were read: PX4, ArduPilot, NASA cFS, F Prime, Apollo and Betaflight. A fixed search
pattern took up to 25 lines per project, which gave **41 decision sites**:

| Class | Sites | Share |
|---|---|---|
| F: age or validity checked against a stated bound | 17 | 41% |
| of which F-R: the reason for the bound is stated | 2 | |
| N: not stale by construction (mostly messages checked as they arrive) | 18 | 44% |
| U: a stale value can reach the decision unchecked | 1 | 2% |
| X: cannot decide within the reading budget | 5 | 12% |

The one U was **reproduced** in ArduPilot's simulator (U-run).
- **Where:** `AP_Mount_Topotek::get_rangefinder_distance()`.
- **What:** the gimbal's laser distance stays "valid" after the laser stops reporting, because the
  validity test looks at the age of a different message (attitude).
- **Seen in the simulator:** in a control run, a 25.0 m reading stayed valid for about 41 s after
  the last laser reading. It ended exactly one attitude timeout after attitude stopped.
- **Impact:** at the pinned commit the only user of the value is the mount log, so the impact is a
  stale distance logged as valid. No vehicle behaviour was shown to change.
- **Reported:** ArduPilot issue #35974, opened 31 December 2026,
  https://github.com/ArduPilot/ardupilot/issues/35974.

In this small sample, the programs mostly either checked the age of the value (F) or used it as it
arrived (N). An unchecked stale value was rare: 1 of 41. **Bounds were almost never explained:**
15 of 17 F sites state a time limit (a constant, a parameter, a flag) without saying why that value
is acceptable.

These are counts from one sample, read by one researcher and one AI. They are not rates for the
projects or for flight software in general (see the limits below).

## Per project (only projects with at least 3 decision sites; all six qualify)

| Project | Lines taken | Sites | F (F-R) | N | U | X |
|---|---|---|---|---|---|---|
| P1 PX4 | 23 | 8 | 6 (1) | 2 | 0 | 0 |
| P2 ArduPilot | 21 | 10 | 4 (0) | 3 | 1 (U-run) | 2 |
| P3 NASA cFS | 25 | 6 | 2 (1) | 3 | 0 | 1 |
| P4 F Prime | 25 | 5 | 0 | 3 | 0 | 2 |
| P5 Apollo | 25 | 9 | 3 (0) | 6 | 0 | 0 |
| P6 Betaflight | 25 (+83 `lib/` lines skipped) | 3 | 2 (0) | 1 | 0 | 0 |

**No rate of U is shown:** METHOD section 8 requires at least 3 U, and there is 1.

## The registered expectations (METHOD section 7)

| Expectation | Probability given | Result | Held? |
|---|---|---|---|
| At least 20 decision sites in at least 3 projects (usability bar) | 85% | 41 in 6 | yes |
| The feasibility bar passes | 70% | passed (22 sites, X 9%) | yes |
| F is the most common class | 55% | N 18, F 17 | **no** |
| At least 3 U | 35% | 1 | no |
| At least 1 U-run | 15% | 1 | **yes** |
| X below 25% of decision sites | 60% | 5 of 41 (12%) | yes |
| At least half of F sites are F-R | 25% | 2 of 17 | no |
| Every project read has at least one F | 70% | F Prime has none | **no** |
| U is at least as common as F (thought unlikely) | 5% | 1 against 17 | no |
| No site is U | 40% | 1 U | no |

Four of the ten expectations held. Two surprises against the odds given:
- **A reproduced U**, given 15%.
- **F was not the most common class.** N beat it by one site, so this outcome is close.

As a single summary, the Brier score of the ten forecasts is **0.214**. Always guessing 50% would
score 0.25, and lower is better. With ten forecasts this number says little.

## Usability bar (METHOD section 8): **met**

| Condition | Result |
|---|---|
| At least 20 decision sites in at least 3 projects | 41 sites in 6 projects |
| Every U has a two-time scenario and the lines read | 1 of 1 (`sealed_sites_P2.csv`, `repro/README.txt`) |
| Every expectation scored, misses included | 10 of 10 (above) |

**A reading of the bar, stated:** "at least 20 decision sites in at least 3 projects" is read as
20 in total, spread over at least 3 projects. Section 6 caps each project at 10 sites, so 20 in
each project was not possible.

## Deviations from the registered plan

1. **Amendment 1:** Betaflight's vendored libraries under `lib/` were skipped. This was written
   before any Betaflight line was read.
2. **Amendment 2:** all ArduPilot rows were sealed, not only the U row, so that the U could not be
   found by elimination. This was written after the U was found. It lapsed with the seal.
3. **Amendment 3:** the report went to ArduPilot's public issue tracker, not a private contact, and
   the seal ended when the issue was opened. This was **written after the result**. ArduPilot's
   published policy has no private channel and asks for public issues, and by its definition the
   issue is a correctness bug, not a vulnerability. This changes a conduct rule after a result and
   is reported as such. The rule stands for any future case.
4. **PX4 stops at 8 sites.** METHOD section 6 makes the feasibility sites "the first 8" of P1 to
   P3. PX4's feasibility read ended at its 8th site, and it was not read further for sites 9 and
   10. Read the other way, PX4 could have had up to 2 more sites.

## What this does and does not show

- **It shows** that a fixed, mechanical sample of decision points in six open-source flight and
  robotics projects can be classified within a small reading budget. X was 12%. It also shows that
  the one unchecked case found could be reproduced in the project's own simulator without
  hardware.
- **It shows**, in this sample, that time bounds are usually stated and rarely justified (2 of 17).
- **It does not show** how often stale values go unchecked in these projects. The sample is 41
  sites, taken from 144 lines read out of 4,158 candidate lines.
- **It does not show** anything about closed, certified or commercial flight software, which was
  outside the scope.
- **It does not show** that any vehicle behaves unsafely. The one reproduced case affects a logged
  value only.

## Threats to validity

- **Shallow reading:** each site was read within the enclosing function plus at most two hops. A
  deeper reading could move some N or F sites to U, or the reverse. Five sites were X for this
  reason.
- **One researcher plus one AI, no independent re-score.** The AI proposed every class; the author
  reviewed them. Nobody else has scored the sites. The readings used are listed in
  `FEASIBILITY.md` so they can be checked.
- **The search pattern** caught many lines that are not decisions about old values:
  - timeouts and the code's own timers;
  - the status of a call just made;
  - in F Prime, file-path "VALID" checks.

  So cFS, F Prime and Betaflight gave only 3 to 6 sites each. A different pattern would give a
  different sample.
- **The N class is broad.** Most N sites are messages checked on arrival. Whether a message can
  itself be old when it arrives is not judged by this method.
- **Project choice:** two projects were chosen by a mechanical rule from one list (LFX Insights).
- **Small numbers:** 41 sites and one U. No rate claim is made.

## Acknowledgements

Read, reproduced and written with the help of Claude (Anthropic), an AI assistant, under the
author's direction. The AI read the code, proposed each class, wrote the simulator scripts and ran
them. The author directed the work, reviewed the results and made the report to ArduPilot.
