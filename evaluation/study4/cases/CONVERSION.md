# Study 4: how the 18 cases were converted

22 December 2026. Written with `cases.py` before either checker or the simulator was run on any
case. The rules are those of METHOD section 5.2: study 1's conversion rules, study 2's Kubernetes
defaults, DESIGN-v0.2.md section 10 for v0.2 forms, and study 3's rules for systems that are not
Kubernetes. This file lists how they were applied and every choice the rules leave open.

## Common choices (both parts)

- **Outside values** are `read`s. Informer, lister, scheduler or coordinator caches and event
  streams: `versioned=True, may_lack_ts=True` (study-2 default). Direct API calls: clock `mono`,
  observed when the call returns, `max_ms` = the timeout the code sets, or `None` if none.
  In-process authoritative state read under a lock (the scheduler's nominator, a write
  transaction, the coordinator's metadata image): clock `mono`, `max_ms=0`.
- **Actions** are `sink`s. Where the project gives no freshness bound, the bound is **0 ms**
  (study-2 default), marked "default 0" in `cases.py`. Bounds taken from the project: Consul
  `server_rejoin_age_max` 168 h (#110); Vault's test lease of 6 s (#190).
- **Waits:** a fixed sleep is `sleep(ms)`; an unbounded gap (a server stopped, a user switching
  region, a caller reusing an object later, an event stream waiting) is `await None`; a retry
  loop is `loop`.
- **Paths that end** (refuse to start, stop and signal the caller, return an error to retry
  later) are `fail`, as in study 3. `return` is not used: `main` declares no result.
- **"Re-read before acting" fixes** are written as the new `read` followed by a `check` at the
  action's bound, whose non-fresh arms end the path (`fail`) unless the code does something else
  there. A `read` alone carries no proof in either checker, so this is the only way to write
  such a fix; it is the stand-in used in studies 1 to 3.
- **Manual tests on staleness that the fix adds** (a leader-change test, a ModifyIndex
  comparison, "is the group rebalancing", "was the subscription force-closed") are written as a
  `check` whose `Superseded` arm does what the code does in that case. This maps a
  project-specific signal onto the model's "a newer version exists" reason; each case's `note`
  says so.
- **Every input an action relies on is written down**, as the action's value or as a branch
  condition above it. Both checkers judge an action only by what it relies on, so an action
  whose decision is left out would pass trivially. (Before freezing, a re-read of the v0.2
  checker's source, not a run, showed that the first drafts of #3 and #511 had left the decision
  out of the v0.2 forms, and that #511's v0.1 fix lacked the check after its re-read. Both were
  corrected before any checker or simulator was run on any case.)
- **Nothing in `before` is fixed or tidied.** Where the fix leaves a path acting on old data, it is
  kept as written: #110 (missing metadata file, or a last-seen time in the future: the server
  rejoins), #190 (the first renewal is sent before any test), #511 (on a failed re-read, the old
  pod is kept).

## Part T

| Case | Model | Fix |
|---|---|---|
| #110 Consul | state read, stored in `data_dir`, `await None` (server stopped), loaded, rejoin | `check` at 168 h after load; arms as `checkServerLastSeen`: Expired refuses; Unknown (no file) and Future (time ahead) rejoin |
| #190 Vault | lease read via cache; `stamp_now` (`initialTime = time.Now()`); loop: renew, read renewal, `stamp_now`, manual test, sleep 4.4 s | no `stamp_now`; `check` at 1.6 s before the 4.4 s sleep (6 s lease: a lease that passes 1.6 s is still within 6 s after the longest sleep); the first renewal stays unguarded |
| #511 kubectl | pod listed, evicted; loop: decide from `activePod.DeletionTimestamp`; if not set: sleep 5 s, `activePod := pod`, evict | same decision; sleep 5 s, re-read the pod + check if the GET succeeds (else keep the old one), evict |

**Constants for #190**, from the project's own test (`lifetime_watcher_cache_age_test.go`): lease
6 s, Age 5 s; grace 10–20% of the lease (`calculateGrace`); sleep = 2/3 of the remaining lease plus
a third of the grace (`calculateSleepDuration`), at most 4.4 s. The code's own condition
(remaining minus sleep must exceed grace) is replaced by an age bound of 6 − 4.4 = 1.6 s, which
gives the same guarantee for these constants.

## Part V

| Case | v0.1 after | v0.2 form |
|---|---|---|
| #3 evictionrequest | not expressible (conditional write) | objects; the write depends on the cached eviction list; before: patch from owner's spec (NoRollback + Inc); after: create-only as `pre ver` (choice C3) |
| #5 scheduler nomination | read in-memory nomination + check | objects; victims deleted by name (Inc), unchanged by the fix |
| #6 scheduler extra resources | same stale read, field used only if bound | objects; `nodeName` stable (choice C2); Binding with the pod UID (`pre uid`) |
| #13 fake client | not expressible (lock) | same program |
| #17 decode into reused object | decode only the new response | same program |
| #26 etcd read index | check, leader change = Superseded | same program |
| #43 Nomad symlink | not expressible (use-time OS check) | same program |
| #73 Kafka upgrade | check, rebalancing = Superseded | same program |
| #76 Kafka re-created topic | filter by the current image (still uses the old assignment) | objects; assignment links to the topic by name (weak) |
| #77 Kafka DescribeGroups | check, rebalancing = Superseded → empty | same program |
| #103 Consul ACL replication | check, older ModifyIndex = Superseded | same program (choice C4) |
| #107 Consul restore | re-subscribe + check in a loop | same program |
| #112 Nomad UI | reload + check | same program |
| #119 Nomad claims | read through the write txn + check | same program |
| #158 etcd auth token | not expressible (refresh on rejection) | same program |

## Choices the registered rules leave open

- **C1. When a case gets a v0.2 object form.** Section 10 registers rules only for Kubernetes.
  Kubernetes cases (#3, #5, #6, #511) get object forms under those rules. Other projects get an
  object form only where a registered requirement kind (Inc, NoRollback with a witness on the
  target, Mono on a monotone field) fits and the project's code supplies the identity or version:
  only #76 (Kafka topic ids, KIP-516, versus names). Every other case keeps the v0.1 program as
  its v0.2 form, as in study 3. **Consequence:** v0.2's own constructs are tested on 5 of the 18
  cases; on the other 13, v0.2 is compared with v0.1 on the same programs.
- **C2. `spec.nodeName` as a stable field (#6).** Section 10 allows stable fields other than
  `uid` and `deletionTimestamp` "only with a cited document": the Kubernetes API forbids changing
  `spec.nodeName` once set (pod update validation; it is set only through the binding
  subresource).
- **C3. A create-only write (#3).** Section 10 lists deletes and updates. A create that the server
  refuses if the object exists is written as a write with a precondition on the observed state
  (`pre ver`) and requirement Inc. **This choice favours v0.2** (it makes the fix acceptable);
  a blind converter may choose differently.
- **C4. #103.** The fix compares two remote reads (list and batch); `check_version` needs a
  witness field recorded on the target of the write, which the project does not have. So no v0.2
  construct applies and the v0.1 program is used.
- **C5. Scope.** Each case models the action the fix concerns and the stale value it uses; other
  inputs of that action are left out (for example the rest of the preemptor pod in #5, the
  application's use of the Vault credential in #190).

## Markers

`faulty` is the statement the fix changed or replaces; `use` is the statement that acted on the
stale value. They are listed with each case in `cases.py` (and `faulty_v02`, `use_v02` for the
object forms).

## Blind sample

Cases #5, #6, #76, #119 and #511 are set aside for independent conversion by someone blind to
the verdicts (SCREENING.md).

## Acknowledgements

Converted with the help of Claude (Anthropic), an AI assistant, under the author's direction. The
author directs the work and reviews the results.
