# Study 3: screening (phase 1), notes and interim counts

18 December 2026. Every candidate is in `candidates.csv` with its decision, label, reason, fix link
(where one was found) and how it was read. This file records how the registered rules
(`METHOD.md` section 5.1) were applied, so that every decision can be checked.

## Interim counts

| Part | List | Screened | Qualify | Rejected | Unreadable |
|---|---|---|---|---|---|
| T | T4, retry issues (Stoica et al., SOSP 2024) | 70 (whole list) | **3**: HIVE-20349, KAFKA-8341, SPARK-27515 | 63 | 4 |
| V | V1, Acto `bugs.md` | 61 (whole list) | **0** | 56 | 5 |
| V | V2, OAT (pinned, not yet read) | – | – | – | – |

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
