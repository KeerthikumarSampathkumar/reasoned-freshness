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

## Amendment 3 (31 December 2026): reporting follows the project's published policy; the seal ends

**When:** written **after** the ArduPilot U was reproduced (`REPRODUCTION.md`, commit `1ea7980`)
and after reading ArduPilot's `.github/SECURITY.md` at the pinned commit, which was still current
`master` on this date.

**What was found:** METHOD 5.6 says a U-run is reported privately first, "through the project's
published security policy, or a private maintainer contact if it has none", with a 90-day seal.
ArduPilot's published policy has **no private channel**: it asks for every report, security or
not, to go to its public issue tracker. Its policy also defines a vulnerability narrowly (defeating
MAVLink2 signing, secure firmware or Remote ID protection). The reproduced issue is a stale value
reported as valid, and at the pinned commit only the mount log uses that value. By the project's
own definition it is a correctness bug, not a vulnerability.

**Change:** where a project's published policy asks for public reports, and the issue is outside
that project's own definition of a vulnerability, the report follows the project's policy: a
public issue, with the reproduction, AI use disclosed, and checked on current `master` as the
policy asks. When the issue is opened, the seal on that project's records ends. That date is
recorded in `RESULTS.md`, with the issue link. The sealed files are then published unchanged, so
their committed hashes can be checked:
- `sealed_feasibility_P2.csv`
- `sealed_sites_P2.csv`
- the `repro/` folder, whose file list is `repro/FILES.sha256`

Amendment 2 lapses with the seal.

**Why:** the seal was meant to keep users safe while maintainers fixed an issue in safety-critical
code. Here the maintainers ask for public reports, and the issue does not put a vehicle at risk, so
following their policy serves the purpose better than the letter of the rule. This changes a
conduct rule after a result, and RESULTS.md reports it as a deviation. The rule stays as written for
any other project and any future U.
