# Study 4: screening (phase 1b), notes and counts

21 December 2026, after `SOURCES.md` and `matches.csv` were committed (commit `f29e7e6`). Every one
of matches 1 to 600 is in `candidates.csv` with its decision, label, fix technique (for qualifying
cases), reason and what was read. This file records how the registered rules (`METHOD.md`
section 5.1) were applied, so that every decision can be checked.

## Counts

| Project | Screened | Not a code fix | Part T used | Part V used | Qualify, not used | Part V, not decided (project cap) | Rejected |
|---|---|---|---|---|---|---|---|
| R1 Kubernetes | 150 | 43 | 1 | 3 | 0 | 20 | 126 |
| R2 controller-runtime | 11 | 2 | 0 | 2 | 0 | 0 | 9 |
| R3 etcd | 44 | 11 | 0 | 2 | 1 | 2 | 39 |
| R4 Consul | 57 | 11 | 1 | 2 | 3 | 0 | 51 |
| R5 Nomad | 99 | 20 | 0 | 3 | 4 | 7 | 85 |
| R6 Vault | 82 | 11 | 1 | 0 | 3 | 1 | 77 |
| R7 ZooKeeper | 12 | 1 | 0 | 0 | 0 | 0 | 12 |
| R8 Kafka | 145 | 27 | 0 | 3 | 0 | 13 | 129 |
| **All** | **600** | **126** | **3** | **15** | **11** | **43** | **528** |

("Rejected" includes the "not a code fix" rows.)

- **Part T: 3 cases**, #110 (Consul), #190 (Vault), #511 (Kubernetes). The cap of 600 matches was
  reached. With fewer than 5 cases, METHOD section 3 says: if T-M1 = 0, the time rule is still
  untested (a fourth inconclusive result); if T-M1 ≥ 1, the rule caught a real bug.
- **Part V: 15 cases**, reached at match #158 (screening order): #3, #5, #6, #13, #17, #26, #43,
  #73, #76, #77, #103, #107, #112, #119, #158.
- **Qualifying but not used: 11.** 6 came after their project's cap of 3 (#120, #171, #178, #242,
  #243, #279) and 5 came within the cap but after part V had 15 (#162, #165, #301, #304, #392).
  They are listed so that anyone can score them later; they are not converted or scored here.
- **Blind sample:** 5 of the 18 cases, drawn with `random.Random(20261221).sample` from the sorted
  list of used cases, before any conversion: **#5, #6, #76, #119, #511** (column `blind_sample`).

## Fix techniques of the 18 used cases (S-M2, interim)

| Technique | Cases |
|---|---|
| check added or tightened | 7: #6, #26, #76, #77, #103; T: #110 (age bound), #190 (age at receipt) |
| other | 6: #5 (read the authoritative in-memory source), #13 (lock), #17 (discard old fields before decoding), #43 (root-relative file access), #73 (force recomputation), #107 (invalidate subscriptions) |
| re-read before acting | 3: #112, #119; T: #511 |
| conditional write | 1: #3 |
| refresh on rejection | 1: #158 |

The registered expectation that "refresh on rejection" would be among the two most common
techniques did not hold (1 of 18). The other screening expectations are checked in `RESULTS.md`.

## How the rules were applied

Points that the method leaves open, settled while screening, applied to every case and listed here
so they can be checked:

1. **Size of each part.** METHOD section 4.3 says screening stops when *both* parts have 15
   qualifying cases, but does not say what happens to a part that reaches 15 first. Study 3 (whose
   caps study 4 repeats) screens each part "until that part has 15 qualifying cases". That reading
   is used: the first 15 part-V cases in screening order are used, later ones are recorded as
   "qualifies, after part reached 15". This was decided after screening ended and before any
   conversion. Using all 20 part-V cases within the project caps would add #162, #165, #301, #304,
   #392.
2. **Project cap.** The cap of 3 per project and part is applied in screening order. A qualifying
   match after the cap is recorded as "over project cap". After a project reached 3 part-V cases,
   its later matches were read for part T only; the ones that looked like part-V cases are recorded
   as "not decided for part V".
3. **What counts as state held elsewhere.** The stale observation must be of state held outside
   the code that acts on it: another process or server, a store or cache, the file system, or an
   earlier incarnation of an object. Bugs in purely local state are rejected: a wrong local object
   (#117), a local heap (#240), Java memory visibility (#61).
4. **Reporting counts as acting.** Reporting a stale value to a user or another system (a metric,
   a describe call, a UI) counts as acting on it: #77, #112 (used) and #279 (not used).
5. **A commit that fixes several bugs** qualifies if one of them is a stale-state bug; only that
   part is converted (#119, second of two fixes).
6. **Library code shipped for tests** (controller-runtime's fake client, #13) is code, not test
   code.
7. **Rules 1 to 3 of study 3** were applied as registered. Examples here: rule 1 rejected #20,
   #174 and #237; rule 2 rejected #111 and #116; rule 3 gave label V to #6 and #73.

## How matches were read, and a correction made during screening

- Every match's subject and full commit message was read. Commits that change only tests,
  documentation, generated code, vendored code or dependency versions were rejected from their
  file list (126). For the others, the diff was read for every match whose message described or
  could describe a stale observation, and the decision recorded with its own reason. Matches whose
  message clearly described something else (for example a GitHub stale-issue bot, a comment fix, a
  version bump) were rejected from the message; their reason column uses one of four fixed phrases,
  filled in by pattern from the message after the decision. The phrase may occasionally name the
  wrong one of the four categories; the decision does not depend on it.
- **Correction.** The first pass picked the matches to read in full from their titles and the start
  of their messages. When the part-V boundary turned out to fall near match 160, all code-changing
  matches up to order 200 in projects below their cap were read again in full. This added six
  qualifying cases the first pass had passed over (#17, #43, #112, #119, #165, #178), and moved the
  boundary from #243 to #158. Part T was checked the same way for all 600 matches: every message
  containing a waiting word (retry, sleep, timeout, back-off, expire, lease, TTL, delay, wait,
  deadline, in flight, requeue) was read again; this added no part-T case (#78 was read and
  rejected as a feature commit).
- No issue tracker or pull request page was needed: every decision was made from the commit
  message and the diff in the cloned repositories.

## Acknowledgements

Screening was done with the help of Claude (Anthropic), an AI assistant, under the author's
direction. The author directs the work and reviews the results.
