# Study 5: screening (phase 1b), notes and counts

22 December 2026, after `SOURCES.md` and `matches.csv` were committed (commit `ca8d774`). Every one
of matches 1 to 600 is in `candidates.csv` with its decision, label, fix technique (for qualifying
cases), reason and what was read. The rules are METHOD section 5.1, which repeats study 4's
(including its points of application 1 to 7 and the three rules of study 3). This file records how
they were applied, so that every decision can be checked.

## Counts

| Project | Screened | Not a code fix | Part T used | Part V used | Qualify, not used | Part V, not decided | Rejected |
|---|---|---|---|---|---|---|---|
| R1 Kubernetes (S1) | 116 | 23 | 0 | 3 | 0 | 17 (project cap) | 96 |
| R8 Kafka (S1) | 89 | 7 | 1 | 3 | 0 | 23 (project cap) | 62 |
| N1 Argo CD | 53 | 17 | 0 | 3 | 0 | 10 (project cap) | 40 |
| N2 Istio | 102 | 17 | 2 | 3 | 0 | 24 (project cap) | 73 |
| N3 Temporal | 100 | 5 | 1 | 0 | 1 | 18 (part V full) | 80 |
| N4 Pulsar | 76 | 11 | 2 | 3 | 0 | 15 (project cap) | 56 |
| N5 HBase | 20 | 4 | 0 | 0 | 1 | 0 | 19 |
| N6 Vitess | 44 | 7 | 2 | 0 | 2 | 3 (part V full) | 37 |
| **All** | **600** | **91** | **8** | **15** | **4** | **110** | **463** |

("Rejected" includes the "not a code fix" rows. N2 and N3 have more matches than these; the cap of
600 matches was reached at match 600, in N2's turn.)

- **Part V: 15 cases**, reached at match **#239** (screening order): S1 #8, #12, #31 (Kubernetes),
  #17, #18, #24 (Kafka); S2 #206, #209, #211 (Argo CD), #216, #217, #218 (Istio), #237, #238,
  #239 (Pulsar).
- **Part T: 8 cases**: #125 (Kafka), #221, #480 (Istio), #356, #525 (Pulsar), #520 (Temporal),
  #421, #422 (Vitess). Part T did not reach 15, so screening ran to the cap of 600 matches.
  **Total: 23 cases.**
- **Qualifying but not used: 4**, all part V after the part reached 15: #251 (HBase), #256, #260
  (Vitess), #290 (Temporal). Listed so anyone can score them later; not converted or scored here.
- **Not decided for part V: 110.** Matches that looked like part-V cases after their project had 3
  part-V cases (89) or after part V reached 15 (21). Each was read for part T; none was a part-T case.
- **Yield:** 27 qualifying of 600 screened (4.5%), 23 used.
- **Blind sample:** 5 of the 23 used cases, drawn with `random.Random(20261222).sample` from the
  sorted list of used cases, before any conversion: **#17, #125, #238, #239, #356** (column
  `blind_sample`).

## What this screening order did to the sample (stated plainly)

Part V filled up at #239, during S2's first round. So S2's part-V cases come only from the first
four projects of the first round (Argo CD, Istio, Pulsar; Temporal's first ten gave none), and
HBase and Vitess have no part-V case although each has qualifying ones later (#251, #256, #260).
This follows the registered rules (screening order, 15 per part); it means the part-V sample is
less spread across projects than S2 was meant to give. Part T has cases from five projects.

## Fix techniques of the 23 used cases (S-M2, interim)

| Technique | Cases |
|---|---|
| check added or tightened | 9: V #17, #24, #211, #216, #218; T #125, #221, #421 (age bound), #422 (age bound) |
| re-read before acting | 4: V #8, #18, #239; T #356 |
| conditional write | 2: V #206, #237 |
| other | 8: V #12 (take the newest queued version), #31 (keep own written copy), #209 (take the fresh result over an earlier cache read), #217 (recompute on change), #238 (read without the stale bound); T #480 (re-read the token periodically), #520 (discard the per-attempt value when the attempt ends), #525 (drop the observation before the slow call) |
| refresh on rejection | 0 (the only one, #290, came after part V reached 15) |

The registered expectation "at least one fix of the shape act, observe the refusal, refresh,
retry" is checked in `RESULTS.md`; at screening, no used case has that technique. #239 refreshes
cached metadata before the broker itself rejects a request, which is close but not that shape.

## How the rules were applied

Study 4's points of application 1 to 7 were applied as registered. Points that came up here:

1. **Label T versus V when there is a delay.** Following study 3's rule 3, a case is label T when
   the changed code itself made the observation, then waited or did something slow (a round trip,
   a queue, a back-off, a long-running process, a timed-out call), then acted on it: #125 (generation
   remembered across the request round trip), #221 (push request queued, then merged with the older
   push context), #356 (auth data cached, "time passes", reused), #480 (token read once, used after
   expiry), #520 (per-attempt value kept through retry back-off), #525 (load data kept after a
   timed-out split), #421 and #422 (cached value served past its TTL). Where the stale value came
   to the code from someone else and was acted on at once, the case is label V even if it was
   delayed in transit: #24 (delayed status record), #17 (fetch from before a reboot), #218 (in-flight
   push mixing a snapshot with live data). This reading decides labels only; it changed no decision
   to qualify or reject.
2. **Leftover data is not a stale observation.** When the fix removes or tolerates data left behind
   (a permission after a family is deleted, scale metadata after a scaler is disabled, old
   recovered.edits files, stray log directories), and no earlier observation is checked, the match
   is rejected under study 3's rule 2: #246, #247, #355, #396. #2 (Kafka stray replicas) was read
   with its issue, KAFKA-14616: ReplicaManager checked the topic ID and correctly refused the old
   log; the bug is that nothing created the new replica after the stray was deleted.
3. **A stale request from a caller** is the caller's belief, not the changed code's (study 3 rule 1):
   #231 (stale UpdateNamespace request) is rejected.
4. **A commit that fixes several bugs** (study 4 point 5) was considered for #233 (Temporal handover
   with duplicate shard reports) and rejected: before the fix the duplicates already failed the
   shard count, so a stale report could not block anything; keeping the newest duplicate is part of
   the new de-duplication.
5. **Purely local state** (study 4 point 3) rejected #241 (batch container reused across compaction
   attempts), #297 (the consumer's own per-topic retry timers) and #347 (gauge ordering inside one
   process).
6. **Borderline cases that were counted** (named so they can be checked first): #12 (Kubernetes
   DeltaFIFO; the commit calls it "best-effort", but the old code reported a superseded incarnation
   to clients), #209 (Argo CD; a cache miss left an old cached response in the result variable,
   which was then returned instead of the fresh one; counted as study 4's #17 was, a stale earlier
   read not discarded), #217 (Istio; locality derived from node labels kept after a relabel,
   counted like study 4's #73 and #107, recomputation and invalidation), #238 (Pulsar; reads bounded
   by an older managed-ledger instance's inventory). Rejecting all four would leave 11 part-V cases
   by #239 and move the part-V boundary into later rounds, where HBase and Vitess have cases.

## How matches were read

- Study 4's correction was applied from the start: every code-changing match's full commit message
  was read (509), and its diff was read whenever the message described or could describe a stale
  observation (34, column `read_via`). One issue page (KAFKA-14616) was read for #2.
- Commits that change only tests, documentation, generated code, vendored code or dependency
  versions were rejected from their file list (91).
- Matches whose message clearly described something else (stale-PR bots, comment fixes, version
  bumps, features) were rejected from the message; their reason column uses one of study 4's four
  fixed phrases, filled in by pattern from the message after the decision. The phrase may
  occasionally name the wrong one of the four; the decision does not depend on it.
- For every match with a waiting word (retry, sleep, timeout, back-off, expire, lease, TTL, delay,
  wait, deadline, in flight, requeue) the message was read again for part T, including matches not
  decided for part V.
- The decisions were turned into `candidates.csv` by a short script that also checks the caps
  (at most 3 per project and part, part V stops at 15, cases after that are marked "after part
  reached 15") and draws the blind sample.
- Bugs used in studies 1 to 4 were checked: none of the 23 is among them.

## Acknowledgements

Screening was done with the help of Claude (Anthropic), an AI assistant, under the author's
direction. The author directs the work and reviews the results.
