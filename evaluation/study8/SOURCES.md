# Study 8: sources and candidate lines (phase 1)

31 December 2026, after `METHOD.md` was committed (commit `fe1a689`, 16:34 IST). Nothing in this
file required reading a candidate line: the script printed only counts.

## Checkouts

Each project was fetched at its pinned commit (`git init`, `git fetch --depth 1 origin <commit>`,
`git checkout FETCH_HEAD`; git 2.43.0).

| Id | Repository | Pinned commit | Candidate lines | Files with a candidate |
|---|---|---|---|---|
| P1 | PX4/PX4-Autopilot | `76481e5c621991640a3a2c09e56fd607ce8fc2b5` | 1,242 | 424 |
| P2 | ArduPilot/ardupilot | `7d4e836d3205736d32858c7b6ee367574a0ba11f` | 953 | 394 |
| P3 | nasa/cFS with its submodules | `015aaa342a14c4737b507d67cc16f94dc2cf5f68` | 154 | 43 |

**Submodules (a reading of METHOD 3.1 and 4.1, recorded before any line was read).** METHOD names
submodules only for P3 ("nasa/cFS (with the submodules recorded at that commit)"). P3's submodules
were checked out at the commits recorded in the cFS tree (`git submodule update --init --recursive
--depth 1`): cfe `a80ef819`, osal `0649c747`, psp `a10f8e5b`, and the apps (cf, ci_lab, cs, ds, fm,
hk, hs, lc, md, sample_app, sbn, sc, sch_lab, to_lab), sample_lib and the tools (excluded by path).
P1 and P2 were taken as cloned, without their submodules (PX4's NuttX, MAVLink and others;
ArduPilot's modules), which are third-party code and not the project's own.

## How a candidate line is found (`build_candidates.py`, committed with this file)

- Files and excluded paths as METHOD 4.1 (any directory named as listed, case-insensitive).
- Comments are removed (`//` and `/* */`, keeping line numbers); string literals are kept.
- A line is a candidate if it contains a branch, written as `if (`, `while (` or a `?`, **and** the
  pattern of METHOD 4.2. The `?` test is broader than "the condition of `?:`": a `?` inside a string
  literal also matches. Such lines are not decision sites and are recorded and skipped in reading
  (METHOD 4.3).
- Sorted by (path, line), then shuffled with `random.Random("study8-<id>")`; `order` in
  `candidates_<id>.csv` is the sample order.

## P5 and P6 (METHOD 3.2): not yet chosen

The LFX Insights collection "Autopilot & Flight Control Software" could not be read today: its page
shows only a summary (13 projects) and loads the list dynamically, so the list was not visible to
the fetch tool. The fallback (GitHub topic `autopilot`) could not be read either: the fetch tool's
shared limit for github.com was reached. P5 and P6 are needed only in phase 2. They will be chosen by
the registered rule, from the LFX list if the author can read it in a browser and record it, else
from the fallback, **before any of their code is read**, with the date and the list recorded here.
This is a deviation from "as shown on the day of phase 1", stated now.

## Files

- `build_candidates.py` (SHA-256 `acc80614fe6fb44bcee66af21e6362e6d293ffa452c6ac29193a4ee2809a3134`)
- `candidates_P1.csv` (`5a86bf9b667e663e2528d5aa6c6e468f044a152b9ebb3f36f192a9cedb1e7be2`)
- `candidates_P2.csv` (`57ea791dd34b7e2e640ce8ba9ef215e92be971330d9a9f04fb8aea294fb96985`)
- `candidates_P3.csv` (`47d22999538d1e296158380da309fe3c15d3cae7ba4a7705c2f6f12b949213fa`)
