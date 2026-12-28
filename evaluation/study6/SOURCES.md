# Study 6: sources (phase 1a)

28 December 2026, after `METHOD.md` was committed (commit `3452d6b`, 28 December 2026 19:34 IST).
Nothing in this file required reading any match: the script printed only counts.

## Part A: commit histories

Cloned from GitHub on 28 December 2026 with `git clone --filter=blob:none --no-checkout`
(git 2.43.0). Only the default branch was searched, at this head:

| Id | Repository | Default branch | Head commit | Commits searched | Matches |
|---|---|---|---|---|---|
| A1 | `coredns/coredns` | master | `bbd6506ef75ac10bdf44eedd01b68471675dfb7a` | 5,299 | 83 |
| A2 | `ben-manes/caffeine` | master | `07f8f46dc0eb3dcf05c90aec953bf006ae0bad04` | 2,993 | 324 |
| A3 | `cockroachdb/cockroach` | master | `11147ab57483aac4cbd8bf18193ff0492f409db6` | 77,996 | 2,756 |
| A4 | `envoyproxy/envoy` | main | `63324db96a89c87c392d3770ef8062a2e7cd5cfe` | 30,473 | 318 |
| A5 | `grpc/grpc-go` | master | `698819aca0bc323db6ec6d5b62f63327e17cefa4` | 5,506 | 34 |
| A6 | `apache/cassandra` | trunk | `c2432d3e5ce6734d5fd0228838b1ee3db2dd5459` | 19,035 | 142 |
| | **All** | | | | **3,657** |

How a match is found (script `build_matches.py`, committed with this file):

- The whole history of the default branch, **merges excluded** (`--no-merges`), as in studies 4
  and 5. METHOD section 4 does not state this; it is applied because a merge repeats commits that
  are already listed.
- The commit's subject and full message match the regular expression of METHOD section 4,
  case-insensitive (Python `re`).
- The commit changes at least one **non-test source file**. METHOD refers to "study 5's
  classifier"; that classifier was applied by hand-written rules and not kept as a script, so its
  rules are restated in `build_matches.py`: a source file has one of the extensions `.go .java .cc
  .h .c .cpp .hpp .py .rs .scala .kt .lua .js .ts` and is not a test (`_test.go`, `/test/`,
  `/tests/`, `/testdata/`, `Test*.java`, `*Test.java`, `src/test/`, `/it/`, `test_*.py`), generated
  (`.pb.go`, `.gen.go`, `zz_generated`, `/generated/`, `.pb.cc/.h`, `_pb2.py`), vendored
  (`vendor/`, `third_party/`), documentation, change log, example, benchmark or CI file. File
  lists are taken with `--no-renames` (rename detection would have needed file contents).
  Study 5 instead listed all matching commits and rejected these at screening; the effect is the
  same, but here they never enter the list.

**Screening order:** newest first by author date within a project (ties in `git log` order), 10
matches from A1, then A2, … A6, repeating; a project with none left is skipped. Part A is screened
up to its cap of **400**: A1 80, A2 76, A3 70, A4 70, A5 34, A6 70.

## Part B: security advisories

`github/advisory-database`, cloned on 28 December 2026 (`--depth 1`, sparse checkout of
`advisories/github-reviewed`) at head `22e363c204e174cddd4eaf211dcdd94a855aa4d8` (committed
28 December 2026 12:35 UTC). 38,877 reviewed advisories were read by the script; **172** match
METHOD section 4's rule (a listed CWE, an affected package in Go, Maven, npm, PyPI or crates.io,
and for CWE-672 the regular expression on summary and details):

| CWE | Advisories (one advisory can have several) |
|---|---|
| CWE-613 Insufficient Session Expiration | 153 |
| CWE-324 Use of a Key Past its Expiration Date | 9 |
| CWE-298 Improper Validation of Certificate Expiration | 3 |
| CWE-672, with the text rule | 13 |

Ordered newest first by publication date. 172 is under the cap of 200, so **all 172 are screened**.
Whether an advisory links a readable fix is decided at screening (METHOD section 4).

## `matches.csv`

One row per match: `part`, `order` (screening order within the part), `project_id` (Id, or the
advisory's GHSA id), `repository` (or affected packages), `commit` (part A), `date` (author date
or publication date), `subject` (commit subject or advisory summary), `cwe` and `ecosystems`
(part B).

## Observations before screening (counts only)

- Caffeine (A2) has 324 matches from 2,993 commits: time-based expiry and refresh are its main
  features, so many matches are likely to be features rather than fixes.
- Part B is dominated by CWE-613 (web sessions), which may be hard to convert; METHOD condition 4
  ("small enough to convert") applies as registered.

## Acknowledgements

Phase 1a was carried out with the help of Claude (Anthropic), an AI assistant, under the author's
direction. The author directs the work and reviews the results.
