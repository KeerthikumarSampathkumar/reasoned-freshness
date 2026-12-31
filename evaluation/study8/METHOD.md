# Study 8: do open-source flight and robotics programs check how old a value is before they act on it? A pre-registered feasibility reading study

Keerthikumar Sampathkumar, Independent Researcher, Chengalpattu, India
(ORCID 0009-0005-5615-015X), with the assistance of Claude (Anthropic), an AI assistant, which
read code and drafted records under the author's direction. Written 31 December 2026.

**This file is committed before any source file of the projects in section 3 is cloned, searched
or read for this study.** The commit date is the registration date. Changes after that are listed
under "Amendments", dated, saying whether they were written before or after a result was seen; the
registered version stays the one this study is judged against. Section 10 lists what was seen
before writing it.

Unlike studies 1 to 7, this study runs no checker. It is a reading study: it classifies real
decision sites in real code.

---

## 1. Question

In open-source flight and robotics software, when code makes a decision from a value produced
earlier (a sensor reading, an estimate, a command, a message from another task), **does it check
the value's age or validity before deciding, and does it say why the bound it uses is acceptable?**

## 2. Limits, stated before any reading

- A shallow reading budget (section 5.3) and a small sample (at most 10 sites per project).
- One researcher and one AI assistant read, classify and report; **no independent re-score** is
  planned in this study.
- Only public code. **Nothing is said about closed or certified flight software.**
- A classification is about the code as read, not about flight behaviour; only a reproduction in a
  simulator (section 5.5) shows behaviour, and only on made-up scenarios.

## 3. Sources

### 3.1 Named projects (chosen by the author, a judgement)

| Id | Repository | Default branch | Pinned commit (31 December 2026) |
|---|---|---|---|
| P1 | PX4/PX4-Autopilot | main | `76481e5c621991640a3a2c09e56fd607ce8fc2b5` |
| P2 | ArduPilot/ardupilot | master | `7d4e836d3205736d32858c7b6ee367574a0ba11f` |
| P3 | nasa/cFS (with the submodules recorded at that commit) | dev | `015aaa342a14c4737b507d67cc16f94dc2cf5f68` |
| P4 | nasa/fprime | devel | `ea3fc9362f008c31cad5bc398034f5c789ef207c` |

The commits were taken with `git ls-remote` (which reads no file) before this plan was committed.
Each project is read at exactly that commit.

### 3.2 Further projects, by a mechanical rule

From the Linux Foundation's public list **"Autopilot & Flight Control Software"** on LFX Insights
(insights.linuxfoundation.org, collection `autopilot-flight-control-software`), as shown on the day
of phase 1: projects whose main repository is public on GitHub and written mainly in C or C++ (the
language GitHub shows first), not already P1 to P4, **sorted by repository name; the first two**
become P5 and P6, pinned at their default-branch head that day. If the list cannot be read, the
fallback is GitHub topic `autopilot`, languages C and C++, sorted by stars, the first two that meet
the same conditions. The list, the date and what was excluded and why are recorded in `SOURCES.md`.

## 4. Decision sites, found mechanically

### 4.1 Files

Non-test C and C++ source and headers (`.c .cc .cpp .cxx .h .hpp`) at the pinned commit, including
submodules checked out at that commit. **Excluded paths** (case-insensitive, any directory level):
`test`, `tests`, `unit_test`, `unittest`, `gtest`, `examples`, `example`, `docs`, `doc`, `tools`,
`Tools`, `sitl`, `SITL`, `simulation`, `sim`, `third_party`, `3rdparty`, `vendor`, `build`.

### 4.2 Pattern

A **candidate line** is a line whose code (comments removed) contains a branch, `if (`, `else if (`,
`while (` or the condition of `?:`, **and** one of these, case-insensitive:

```
\b(timestamp|time_?usec|time_?boot_?ms|last_?update\w*|last_?(time|ms|us|seen|recv\w*)\w*|_last_\w*(ms|us|time)\w*|age|stale\w*|timeout\w*|timed_?out|valid\w*|healthy|elapsed\w*)\b
|hrt_elapsed_time\s*\(|hrt_absolute_time\s*\(|millis\s*\(\s*\)|micros\s*\(\s*\)|millis64\s*\(\s*\)|micros64\s*\(\s*\)|CFE_TIME_\w+|getTime\s*\(
```

### 4.3 Order and sample

For each project, candidate lines are sorted by (path, line number) and put in a random order with
`random.Random("study8-<project id>")` (Python's `shuffle` on the sorted list). Sites are taken in
that order. A taken line that is **not a decision site** (section 5.1) is recorded as such and the
next one is taken, up to 25 lines per project.

## 5. Rules

### 5.1 What counts as a decision site

The branch's condition depends on a value **produced earlier than the decision by something other
than the deciding code in the same cycle**: a sensor driver, an estimator, another task or module,
a message, a command, a stored value. Not decision sites: conditions on constants, configuration or
parameters alone; loops over buffers; logging and formatting; error handling of a call made on the
same line.

### 5.2 Classes

- **F** (fresh-checked): the value's age or validity is checked against a stated bound (a constant,
  a parameter or a named limit) on every path to the decision. Second label **F-R** if the code,
  a comment, the parameter's description or the project's documentation says why that bound is
  acceptable; otherwise **F-noR**.
- **N** (not stale by construction): the value cannot be older than the decision's need, because it
  is produced in the same cycle or by a synchronous call just before, with no wait between.
- **U** (unchecked): a stale value can reach the decision with no age or validity check. Every U
  needs a **two-time scenario** from the code: when the value is produced (t0), what lets time pass
  (a missing update, a lost message, a sensor stop, a scheduling gap), and when the decision uses it
  (t1), with the file lines read.
- **X** (cannot decide): not decidable within the reading budget; the reason is recorded.
- **U-run**: a U reproduced in the project's own simulator (section 5.5).

### 5.3 Reading budget

For each site: the enclosing function, the declaration and producer of the value (at most two hops
of calls or message definitions), and the project's documentation of any parameter used. Nothing
else. A site that needs more is X.

### 5.4 Records

Every taken line goes in `sites.csv` (project, path, line, pinned commit, decision site yes/no,
class, F-R or F-noR, the two-time scenario for U, lines read, reason for X, date). Files are dated,
hashed and committed in the phases of section 6.

### 5.5 Reproductions (U-run)

Only for U sites, only in the projects' own simulators running in the author's workspace (PX4
SITL, ArduPilot SITL, a native cFS build, an F Prime reference deployment), with made-up scenarios
that create the two-time situation. No hardware and no live vehicle. A reproduction is a log or
trace showing the stale value reaching the decision. At most 3 attempts per U, and a time budget of
one working session per project; a U that cannot be reproduced stays U.

### 5.6 Disclosure (safety-critical code)

- Nothing goes to maintainers without a reproduction.
- A U-run is reported **privately first** through the project's published security policy, or a
  private maintainer contact if it has none, before any public mention of the site.
- **U and U-run records are sealed for 90 days**: during that time only their counts and the hash of
  the sealed file (`sealed_U.csv.sha256`) are public; the file itself is published after 90 days, or
  earlier if the maintainers have fixed or declined the issue. F, N and X records are public at once.

## 6. Order of work, and what is committed when

1. **Phase 0:** this file (registration).
2. **Phase 1, feasibility run on P1, P2 and P3:** clone at the pinned commits, record the candidate
   lines (`SOURCES.md`, `candidates_*.csv`, the search script) **before reading any**, then read the
   first **8 decision sites** of each in sample order. Commit `sites_feasibility.csv` (U sealed).
   **Feasibility bar:** (a) at least 20 decision sites reached within 25 lines per project; (b) X at
   most 25% of them; (c) every U has a two-time scenario with the lines read. **If the bar fails, the
   study stops and reports that**; a changed pattern or budget is a new registered plan.
3. **Phase 2, full read (if the bar passes):** P4 to P6 searched as in phase 1; every project read up
   to **10 decision sites** (the feasibility sites are the first 8 of P1 to P3). Commit `sites.csv`.
4. **Phase 3, reproductions** of U sites (section 5.5) and private reports (section 5.6).
5. **Phase 4:** `RESULTS.md`, scored against sections 7 and 8; then the Zenodo package.

## 7. Written expectations (before any reading)

| Expectation | Rough probability |
|---|---|
| At least 20 decision sites in at least 3 projects (usability bar) | 85% |
| The feasibility bar passes | 70% |
| F is the most common class | 55% |
| At least 3 U | 35% |
| At least 1 U-run | 15% |
| X below 25% of decision sites | 60% |
| At least half of F sites are F-R (the reason for the bound is stated) | 25% |
| Every project read has at least one F | 70% |
| **U is at least as common as F** (thought unlikely) | 5% |
| **No site is U** | 40% |

## 8. Usability bar

The study is usable only if: at least 20 decision sites in at least 3 projects; every U has a
two-time scenario and the lines read; every expectation in section 7 is scored, misses included.
Per-project rates only for projects with at least 3 decision sites. **A rate of U is shown only if
there are at least 3 U.** A failed bar is reported as failed.

## 9. Threats to validity

- **Same hands, no re-score.** Classifications are one reader's (with an AI assistant); X and the
  F/N boundary are judgement calls.
- **The pattern finds some decisions, not all.** Sites that decide on stale values without any
  time-related word are not sampled; the sample says nothing about them.
- **Shallow reading** may miss a check made further away, turning an F into a U or an X.
- **Project choice:** P1 to P4 were chosen by the author; P5 and P6 by a public list.
- **Prior knowledge:** see section 10.

## 10. What was already seen

- Reasoned Freshness study 1 (14 December 2026) included already-fixed stale-data bugs from PX4 and
  ArduPilot, from their fix commits. No file of P1 to P4 has been read for this study.
- A web search result (31 December 2026) showed the title of the LFX Insights collection, that it
  has 13 projects, and two of their names (Betaflight, ArduPilot). The list itself was not opened.
- The AI assistant has general knowledge of these projects from its training data; no specific
  decision site was looked up.

## 11. Conduct

Simulation only; no hardware and no live vehicle. Public code only. No maintainer is contacted
except under section 5.6. AI use is disclosed in the author line and the acknowledgements.

## Acknowledgements

Planned with the help of Claude (Anthropic), an AI assistant, under the author's direction. The
author directs the work and reviews the results.

## Amendments

None.
