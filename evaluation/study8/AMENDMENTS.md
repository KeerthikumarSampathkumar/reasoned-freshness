# Study 8: amendments

METHOD.md stays as registered (commit `fe1a689`); its "Amendments" are listed here, dated, each
saying whether it was written before or after a result was seen.

## Amendment 1 (31 December 2026): Betaflight's vendored libraries are excluded

**When:** written after `candidates_P6.csv` was made and its lines counted by folder, and **before
any P6 candidate line was read.**

**What was seen:** 1,206 of P6's 1,554 candidate lines are under `lib/main/`, whose folders are
third-party vendor code: chip-vendor libraries (`AT32F43x`, `GD32F4`, `STM32*`, the STM32 USB
libraries), `CMSIS`, `BoschSensortec`, `dyad`, `google`. METHOD 4.1 excludes third-party code by
folder name (`third_party`, `3rdparty`, `vendor`), and SOURCES.md left out PX4's and ArduPilot's
submodules as third-party; Betaflight vendors its third-party code under `lib/` instead, which the
name list does not catch.

**Change:** in P6, candidate lines under `lib/` are skipped in sample order, recorded as "excluded
(Amendment 1)", and **do not count towards the 25-line cap**. `candidates_P6.csv` and
`build_candidates.py` are unchanged; the remaining lines keep their sample order. No other project
is affected: P5 (Apollo) keeps its third-party code in `third_party/`, already excluded, and P4
(F Prime) has its only submodule (`googletest`) not checked out.

**Effect on the registered plan:** the sample of P6 becomes Betaflight's own code, as METHOD intends
for every project. It is a deviation from the letter of METHOD 4.1 and is reported as such.

## Amendment 2 (31 December 2026): all ArduPilot rows are sealed, not only the U row

**When:** written after the feasibility run, where it was first done (`sealed_feasibility_P2.csv`),
and kept for the full read. Written after the U was found.

**Why:** METHOD 5.6 makes F, N and X records public at once and seals only U records. But the
candidate lists are public and the rows are in sample order, so publishing every ArduPilot row
except one would point straight at the U. Sealing all ArduPilot rows keeps the seal meaningful.

**Change:** ArduPilot's F, N and X records are published together with its U record when the seal
ends (90 days, or earlier if the maintainers fix or decline the issue). Until then their counts and
the sealed file's hash are public. Other projects are unaffected.

**Effect:** a reader cannot check ArduPilot's F, N and X classes for up to 90 days. This is a
deviation from the letter of METHOD 5.6, reported as such.
