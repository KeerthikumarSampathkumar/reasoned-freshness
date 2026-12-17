# Kubernetes controller study: phase 1 screening

Done on 17 December 2026, after the method was registered (commit `6e5eddf`, 17 December 2026,
20:05 IST) and before any case was converted or scored. The full record of every candidate is
in [candidates.csv](candidates.csv).

## What was screened

* Sieve's bug list (`docs/bugs.md`) is **identical** in both pinned repositories
  (`sieve-project/sieve` at `763cd38e`, `xlab-uiuc/sieve` at `4cbd99c9`), so there was one list
  of 46 bugs to screen and no duplicates between the two.
* For each bug, the fix was looked for in the controller's full commit history, as of these
  commits on 17 December 2026: k8ssandra/cass-operator `c52bb717`,
  instaclustr/cassandra-operator `b8906d8c`, Orange-OpenSource/casskop `8fb1b71e`,
  elastic/cloud-on-k8s `2cc39a9b`, percona/percona-server-mongodb-operator `6a1e9d1b`,
  konpyutaika/nifikop `89132bdb`, rabbitmq/cluster-operator `9bff3489`,
  percona/percona-xtradb-cluster-operator `c2c40445`, yugabyte/yugabyte-operator `11005dc1`,
  pravega/zookeeper-operator `462635bc`. Searches: the bug's ID or issue number in commit
  messages, and every commit by the Sieve authors' accounts. Issue pages were read for the
  stale-state bugs whose fix was unclear.

## Result

| Decision | Count |
| --- | --- |
| Qualify | **11** |
| Duplicate (same root cause and fix as a qualifying case) | 1 (PXC-763, with PXC-725) |
| Rejected under rule 1 only (no public fix found) | 10 |
| Rejected under rule 2 only (a fix exists, but the bug is not caused by staleness) | 12 |
| Rejected under rules 1 and 2 (no fix, and not caused by staleness) | 12 |
| **Total** | **46** |

Of the 10 rejected under rule 1 only, 7 are staleness bugs by version (V), 1 is check-then-wait
(T, PSMDB-590), 1 is unchecked use (U, ZK-410), and 1 (NIFI-86) has no staleness label.

Qualifying cases: CO-402, CO-407, CK-316, ECK-5249, PSMDB-430, RMQ-648, RMQ-653, PXC-716,
PXC-725 (with PXC-763), ZK-312, ZK-314. They come from 7 controllers, at most 2 per
controller. Since 11 is at least 8, **the reserve source (METHOD 4.2) is not used.**

## Mechanism labels

**All 11 qualifying cases are labelled V (superseded version).** Each has the same shape:
after a restart, the controller reads from an API server whose cache is behind, sees an older
version of an object (most often the deletion timestamp of an earlier object with the same
name), and acts on it immediately. No case involves a wait between a check and an action.
The fixes add UIDs, delete preconditions, resource-version comparisons or a monotonicity rule
(PVCs only grow), not freshness checks over time.

This is what the method predicted in section 2, before the list was opened.

## What this means for the primary measure

M1 counts cases that the full checker catches but the checker without the time rule misses.
In a V case nothing slow happens between the stale read and the action, so the time rule has
nothing to act on. **M1 will very probably be 0.** It will still be measured and reported as
the method says, but phase 2 will mainly test something else: how v0.1 handles staleness by
version (the `Superseded` reason, and long time bounds as stand-ins), and how many of these
fixes v0.1 can express at all.

## Judgment calls, stated openly

1. **PSMDB-590 is the only check-then-wait (T) candidate, and it is rejected.** Sieve's test
   plan pauses the controller after a write while a cluster is being re-created; on resume the
   controller re-creates SSL secrets for the deleted cluster. Sieve lists it as fixed, but no
   commit mentions its ID and its Jira page cannot be read here (it needs JavaScript). Rule 1
   requires a fix that can be read, so it is rejected. If the fix can be identified later, it
   can only be added as a dated amendment and reported apart from the registered cases.
2. **CK-316's fix was reverted.** The fix (casskop `2b265f0`) was merged, then reverted on
   16 July 2021, and not redone. It qualifies, because rule 1 asks for a merged fix that can be
   read, but its results will be reported separately: the project withdrew the fix.
3. **Three fixes are matched by author and content, not by an explicit link:** CO-402
   (`91535eb`, the fix the issue proposes), ECK-5249 (`a1f1f001`, #5273, by the Sieve team,
   the fix the issue proposes) and RMQ-653 (`bf3f55a`, #658, by the maintainer who said she
   would fix it). Each is noted in `candidates.csv`.
4. **Jira-tracked bugs** (cass-operator and the two Percona operators) could not be checked on
   Jira. For them, "no fix" means no commit in the project's history mentions the ID. Percona's
   commits normally include the ID, which makes this a fair check there; it is weaker for
   cass-operator.
5. **PXC-725 and PXC-763 count as one case:** one 2-line fix for both, the same root cause.

## Next: phase 2

Convert the 11 cases into the model language under METHOD 5.2, write the `before` and `after`
versions, hash them into `CASES.sha256`, and upload that before the checker runs on any case.
Fixes that rely on a UID precondition on delete (ECK-5249, RMQ-648, and possibly others) are
expected to fall under METHOD 5.4, "fix not expressible in v0.1".
