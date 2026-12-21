# Study 3: screening (phase 1), notes and interim counts

18–21 December 2026. Every candidate is in `candidates.csv` with its decision, label, reason, fix link
(where one was found) and how it was read. This file records how the registered rules
(`METHOD.md` section 5.1) were applied, so that every decision can be checked.

## Interim counts

| Part | List | Screened | Qualify | Rejected | Unreadable |
|---|---|---|---|---|---|
| T | T4, retry issues (Stoica et al., SOSP 2024) | 70 (whole list) | **3**: HIVE-20349, KAFKA-8341, SPARK-27515 | 63 | 4 |
| V | V1, Acto `bugs.md` | 61 (whole list) | **0** | 56 | 5 |
| V | V2, OAT (`test/oat_tests`, pinned in commit `c65b549`) | 63 (whole list) | **0** | 46 | 17 |
| **All** | | **194** | **3** | **165** | **26** |

- **Part T ends with 3 qualifying cases.** T4 is the last part-T list, and the cap of 15 was not
  reached. With fewer than 5 cases, METHOD section 2 says: if T-M1 = 0, the time rule is still
  untested (a third inconclusive result); if T-M1 ≥ 1, the rule caught a real bug.
- **Expectation check (part T):** 3 of 70 (4%) qualified, under the registered expectation of
  fewer than 20%. That expectation was registered for timeout lists; T4 is a retry list
  (Amendment 1).
- **V1:** none qualified. Almost all of Acto's bugs are wrong logic or missing validation on the
  current spec, which is what Acto's oracle is built to find. One candidate
  (zookeeper-operator#513) had the right shape (stored state from an earlier incarnation used
  without an identity check, label U) but no merged fix.

- **V2 (read on 21 December 2026, after the pin was committed):** the 87 folders under
  `test/oat_tests/` hold 63 distinct bugs. Numbered variants of one bug (K8SPSMDB-1335-0 to -9,
  MDEV-35754-0 to -9, k8ssandra-client-80-0 to -2, tidbop-6134-0 to -3) count once, as duplicates
  of one root cause do (study 2, rule 5.1). The paper's 86 appears to count the variants
  separately. The folder `mariadb-1023` is not in the artifact's bug registry
  (`test/oat_ae_utils.py`) and duplicates `mariadbop-1023`, so it was not screened separately.
  Bugs were screened in the registry's own order (grouped by operator). None qualified: most are
  wrong logic or missing validation of the current spec, or problems of the managed database
  itself. Two had the right shape (label U: stored state from an earlier incarnation used without
  an identity check) but failed other conditions: mariadbop-1023 (the stale flag is read by the
  database, not by the code the fix changes; rule 1 below) and tidbop-5834 (no fix). Most
  unreadable candidates are Percona's (15): its Jira shows no readable content and no commit
  names the issue.

## Outcome of phase 1

- **Part V has no qualifying case.** Both registered part-V lists are screened in full
  (124 distinct bugs), and METHOD section 4 names no further list. So V-M1 to V-M6 cannot be
  computed: **v0.2 remains untested on fresh bugs.** This is reported as found. It is itself a
  finding about the lists: the bugs that Acto and OAT find are, almost all, operations applied
  correctly to the wrong *current* input, not operations applied to *old* state.
- **Part T goes on to phase 2 with 3 cases** (HIVE-20349, KAFKA-8341, SPARK-27515).
- **Blind sample (METHOD 5.2):** with fewer than 5 qualifying cases, all 3 are set aside for
  independent conversion by someone blind to the verdicts. No random draw is needed, so no seed
  is recorded.

## How the rules were applied

The registered rule 5.1 condition 2 reads: *"the wrong behaviour comes from acting on state that
was observed earlier and was no longer true when acted on"*. Three points of application came up
while screening; they are written here so the same reading can be applied to every case and
checked by others. They were settled by the first cases where they arose (noted), and then applied
to every case, earlier ones included.

1. **The stale observation must be held by the code the fix changes.** Where only a caller's
   belief was stale (for example, a retry after a timeout while the first attempt had in fact
   completed), and the changed code acts on current state, the case is rejected. First arose at
   KAFKA-13412; also applied to HADOOP-18425.
2. **There must be an explicit earlier observation.** A missing check (the code never read the
   state) is not a stale check: retrying after a cancellation that was never checked
   (HIVE-23894), using a connection or stream that went bad (HIVE-24786, HADOOP-17764), or trying
   servers in order without asking which one is active (YARN-10767) are rejected. An explicit
   look-up acted on later qualifies (HIVE-20349: segment location; KAFKA-8341: coordinator;
   SPARK-27515: delegation tokens).
3. **Superseded attempts or incarnations with no wait are label V, not T.** In a part-T list they
   are recorded with label V and rejected for part T (SPARK-24552, SPARK-27347, SPARK-27630),
   because part T needs label T and the lists are per part (METHOD section 4).

## How sources were read

- Apache JIRA pages were read through a web-fetch tool, which some pages refuse. Where a page was
  refused, the fix commit was found in Apache's GitHub mirror (by the issue key in the commit
  message) and the decision was made from the commit message and diff. Where neither was
  available, the candidate is **unreadable**. The column `read_via` says which was used.
- The Percona Jira renders no readable content for the tool (as in study 2); Percona candidates
  were decided from fix commits in the projects' GitHub repositories, or marked unreadable.
- GitHub issue pages were read through the same tool, which returns a summary of the page. Where
  the summary was not enough to decide, the decision would have been "unreadable"; no GitHub
  candidate needed this. One page (cass-operator#315) hit the tool's rate limit twice and was
  decided from its fix commit, which names the issue.
- Fix commits of qualifying part-T cases: HIVE-20349 `apache/hive@ce36c439`; KAFKA-8341
  `apache/kafka@46a02f32`; SPARK-27515 (resolved as a duplicate of SPARK-23361)
  `apache/spark@5fa43847`.

## Acknowledgements

Screening was done with the help of Claude (Anthropic), an AI assistant, under the author's
direction. The author directs the work and reviews the results.
