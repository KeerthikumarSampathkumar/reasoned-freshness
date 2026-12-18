# Reasoned Freshness v0.2: design

Keerthikumar Sampathkumar, Independent Researcher, Chengalpattu, India
(ORCID 0009-0005-5615-015X). Draft of 18 December 2026.

**Status: rules registered, not yet implemented.** This file and `docs/FORMAL-v0.2.md` are
committed **before** the v0.2 checker is written and **before** any fresh bug for study 3 is
opened. The commit date is the registration date. Any later change to a rule is recorded in
section 11 with its reason; the version registered here stays the one tested.

The v0.1 checker files (`rf/checker.py`, `rf/ir.py`, `rf/runtime.py`) stay frozen. v0.2 is built
in new files, so `evaluation/real-bugs/FROZEN_CHECKER.sha256` keeps passing.

---

## 1. Why v0.2

Two studies, 29 real bugs (study 1: 18 bugs, 10 projects; study 2: 11 Kubernetes controller
bugs, pre-registered):

- The v0.1 time rule (proofs decay after slow calls, awaits and loop iterations) **never changed a
  verdict**. It stays in v0.2 unchanged, and study 3 gives it its one fair test (section 9).
- In study 2, every bug was **staleness by version**, and v0.1 accepted **0 of 11** project fixes,
  because the fixes tie an action to an object's *identity* or *version*, not its age.
- Informer caches have versions but no observation time, so a v0.1 `check` on them can only say
  `Unknown`.

v0.2 adds ways to state and discharge requirements that are not about age. It must stay a
**conservative extension**: a program using only v0.1 constructs gets the same verdict as in
v0.1 (`FORMAL-v0.2.md`, Theorem 2), with one stated exception: clock checks after `load`, which
P4 makes decidable.

## 2. What the 11 Kubernetes fixes actually do

Before writing the rules, all 11 fix commits were read (diffs of the commits listed in
`evaluation/kubernetes/cases/cases.py`, read on 18 December 2026). This is **design data**: the
rules below were shaped by it, so these cases cannot later count as evidence for v0.2.

| Case | Fix commit | What the fix does | Kind |
|---|---|---|---|
| CO-402 | instaclustr/cassandra-operator 91535eb | select PVCs by the owner's **UID label** (set when the child is created), not by name | L |
| CK-316 | Orange-OpenSource/casskop 2b265f0 (later reverted) | label PVCs with the cluster **UID** and select by it | L |
| ZK-312 | pravega/zookeeper-operator c25d193 | list PVCs by `app=<name>` **and** `uid=<owner UID>` | L |
| PSMDB-430 | percona/percona-server-mongodb-operator 1334430a | keep only statefulsets **controlled by** the owner (owner reference UID) | L |
| CO-407 | instaclustr/cassandra-operator 34e1e04 | label each PVC with its pod's **UID**; refuse to delete if the label is missing or differs | L* |
| RMQ-648 | rabbitmq/cluster-operator a621a6a | check the statefulset's controller reference equals the cluster's UID, then delete with a **UID precondition** | L+P |
| PXC-716 | percona/percona-xtradb-cluster-operator a8da61ad | `IsControlledBy` check, then delete with a **UID precondition** | L+P |
| ECK-5249 | elastic/cloud-on-k8s a1f1f001 | delete secrets with a **UID precondition** on the secret only | P |
| PXC-725 | percona/percona-xtradb-cluster-operator 838fb303 | delete PVCs and secrets with a **UID precondition** on each only | P |
| ZK-314 | pravega/zookeeper-operator b087a7f | record the owner's `resourceVersion` on the statefulset; refuse to update if the owner's version is **numerically smaller**; if the label is missing or not a number, **go ahead** | V |
| RMQ-653 | rabbitmq/cluster-operator bf3f55a | refuse when the desired capacity is **smaller** than the current one | M |

Kinds: **L** = the child is tied to the owner's incarnation by UID; **P** = a server-side
precondition on the child; **V** = version order; **M** = a quantity that only grows.
L* = the identity link is itself written by matching names in the cache (see below).

Five things follow, and they shape the rules:

1. **The decision is usually about a *stable* fact.** In 8 of 11 cases the decision is "the owner
   is being deleted or is gone" (in CO-407, a pod tagged for deletion); in the other 3 (PXC-725,
   ZK-314, RMQ-653) it is a spec value, which is not stable. Kubernetes does not let
   `deletionTimestamp` be changed once set, so for a given incarnation (UID) the fact stays true
   forever. The stale view was *not wrong about the
   old owner*; the bug was acting on a *different incarnation with the same name*. So the right
   requirement is **identity, not age**.
2. **A precondition protects only the object written.** A UID precondition on a child guarantees
   the child is the one observed. It says nothing about the owner. ECK-5249 and PXC-725 are
   correct only if the owner and the child were seen in **one consistent past view** (a lagging
   API server serving both, as in Sieve's test). If the owner's view is stale but the child's is
   current, the delete targets the *new* child, the precondition matches it, and the bug returns.
   v0.2 accepts these two fixes only under a declared **snapshot assumption** (A7), and says so in
   its output.
3. **Links can themselves be built from stale names.** CO-407 writes the pod-UID label onto a PVC
   by matching claim names in the cache. If the pod view is stale and the PVC view is not, the new
   PVC could be labelled with the old pod's UID. The fix limits this (label only once; only when
   pod and PVC counts match), but the link step still relies on a snapshot. Its link is weaker
   than one written when the child is created by the owner (CO-402, CK-316, ZK-312).
4. **A link binds the child that was *observed*, not the one the server deletes.** The five L and
   L* fixes select children by the owner's UID but then delete them **by name with no
   precondition** (checked in the fixed code: `Delete(context.TODO(), &pvc)` and similar). If a
   child with the same name was re-created during the lag (statefulset PVC and statefulset names
   are deterministic), the stale list still shows the old child, and the delete by name removes
   the new one. Only RMQ-648 and PXC-716 close both gaps: link check, then a UID precondition.
   Whether this residual window is reachable in practice is **not established**; v0.2 can only
   say it cannot prove these fixes safe.
5. **Two fixes are weaker than they look.** ZK-314 compares `resourceVersion` numerically, which
   Kubernetes documents as opaque (equality only), and it *fails open* when the recorded version
   is missing. RMQ-653 compares the desired size with a *cached* current size; an old observation
   of a growing quantity is only a lower bound, so "desired > observed" does not prove
   "desired > actual".

On ordering: KEP-5504 ("Comparable Resource Version") proposes making resource versions
comparable integers with an ordering function in client libraries, replacing the "opaque, equality
only" definition. Whether a given cluster version implements it must be checked and cited before
any case declares `resourceVersion` ordered.

## 3. Design decisions (agreed 18 December 2026)

- **In v0.2:** identity requirements, version requirements (equality; order only where declared;
  this covers study 1's P2), conditional writes as discharges, sources with versions but no age,
  stable facts, monotone quantities, P4 (the checker keeps the clocks of stored values), P5
  (per-value lifetimes).
- **Deferred to later versions:** P1 (sources with a known lag: no bug needed it, and informer lag
  has no bound), P3 (refresh obligations: a liveness property, better as a lint), deadline budgets
  (wait for study 3's evidence).
- **Snapshot question:** fixes that are correct only if all inputs come from one consistent view
  are accepted **only under a declared assumption**, which the checker prints with the verdict
  and the study reports as a finding.
- **Order:** these rules are committed before any study-3 bug is opened.

## 4. Vocabulary

- **Incarnation:** one life of an object between creation and deletion. In Kubernetes, the UID.
  A new object with the same name is a new incarnation. UIDs are never reused (assumption A4).
- **Version:** a label for one state of one incarnation. Versions support **equality** always,
  and **order** only if the source declares them ordered (A6). Kubernetes: `metadata.generation`
  is ordered per incarnation; `resourceVersion` is equality only unless KEP-5504 applies.
- **Stable field:** a field that, once true (or set) for an incarnation, stays so. Example:
  `deletionTimestamp` set. Declared per source (A3).
- **Monotone field:** a field whose value never decreases within an incarnation. Example: PVC
  storage request (the API server rejects a smaller value). Declared per source, marked as
  *server-enforced* or *application invariant* (A8).
- **Link:** a field of a child that names the incarnation of its owner (owner reference UID, a UID
  label). A link is **strong** if written when the owner created the child, **weak** if written
  later from a name match (A5).
- **Snapshot:** a declared group of reads that reflect one consistent past state (A7).

## 5. Rules

All v0.1 rules stay. New in v0.2:

### R1. Sinks state *what* they need

A sink declares one or more requirements:

| Requirement | Meaning | Typical sink |
|---|---|---|
| `Age(b)` | as v0.1: every input at most `b` ms old when the sink runs | actuator, token use |
| `Inc` | every fact the action relies on still holds of the incarnation it was observed on, and the action hits objects bound to that incarnation | delete, finalizer cleanup |
| `NoRollback` | the inputs are not older than the inputs of the last action on the same target | update from a spec |
| `Mono(q)` | the action does not move quantity `q` backwards | resize, counters |

A sink can require more than one (they combine with "and"). v0.1 sinks are `Age(b)` sinks.

### R2. Sources with versions but no age

A source can declare `versioned`, `has_uid`, `ordered_versions`, `stable_fields`,
`monotone_fields` and `snapshot` independently of its clock. A source with no timestamp can never
discharge `Age`, but its values can discharge `Inc`, `NoRollback` and `Mono` by R3–R6. This is the
informer cache: study 2's "0 ms" requirement was one such a source could never meet.

### R3. Stable facts need identity, not freshness

A value computed only from stable fields of an observation of incarnation `u` carries a
**stable fact about `u`**. It never decays (no time rule), and it is never made stale by newer
versions of `u`. It discharges `Inc` for a sink only if the incarnation the server acts on
**when it applies the effect** is bound to `u`. That takes two steps, and both are needed:

1. **The observed target is bound to `u`:** the target *is* `u`; or a `check_link` proved the
   target's link field equals `u` (R5) with a strong link; or a weak link holds under the snapshot
   assumption (R7).
2. **The applied target is the observed target:** the sink carries `pre uid(y)` or `pre ver(y)`
   (R4); or the target's observation has a live `Age(0)` proof that covers the sink's duration.

A link without step 2 binds the child that was read, not the one that is deleted.

A fact from a non-stable field (a spec value, "not deleting", an exact size) does not get this
rule; it needs `Age`, a version precondition, or R6.

### R4. Conditional writes discharge what the server checks, and nothing more

A sink may carry a precondition on its target `y`:

- `pre uid(y)`: the server applies the effect only if `y` is still the observed incarnation.
  Discharges `Inc` for **identity and stable facts about `y`** only.
- `pre ver(y)`: the server applies the effect only if `y` is still the observed version.
  Discharges `Inc` and `NoRollback` for **all facts observed on `y`**.

A precondition **never** discharges requirements on inputs observed on *other* objects (the
owner). That needs R3 plus a link, or the snapshot assumption. A rejected conditional write is a
no-op; v0.2 promises safety, not progress.

### R5. Links are checked, and missing links fail closed

`check_link(child, owner)` compares the child's link field with the owner's UID and has three arms
that must all be handled: `Linked`, `Unlinked` (different incarnation) and `Unknown` (no link
field). Only `Linked` yields a link proof. A sink reached from `Unknown` without another proof is
rejected: **failing open is an error**.

### R6. Version order and monotone quantities

- `check_version(x, ">=", w)` is allowed only on sources with `ordered_versions`. Arms:
  `NotOlder`, `Older`, `Unknown` (no witness, or a version that cannot be compared). `NotOlder`
  discharges `NoRollback`. As in R5, `Unknown` must not reach the sink.
- An old observation of a monotone field gives a **lower bound** on its true value, valid forever
  (itself a stable fact). That is enough to **refuse** a move below it. To **allow** a write `n`
  under `Mono(q)`, the checker needs one of: a fresh `Age(0)` read of `q`; `pre ver` on the
  object holding `q` together with `n >= observed q`; or a sink declared to have the server enforce
  monotonicity of `q`.

### R7. Snapshot assumption

Reads can be tagged with a declared snapshot `S`. Under assumption A7, a name match between
observations in the same `S` counts as a weak link. Every verdict that depends on a snapshot is
printed as `accepted under assumption: snapshot S`, never as plain `accepted`.

### R8. Storage keeps observations (P4)

As in v0.1, storing a value drops its proofs, and a loaded value can be `Unknown` (empty cell) or
`Expired`. The v0.1 run-time already keeps observations in storage, but the v0.1 *checker*
replaces a loaded value's origins with `cell <name>`, so a clock mismatch after storage cannot
name the clocks (study 1, P4). In v0.2 the checker keeps the stored value's origins, clocks,
versions and incarnations, so clock checks and messages name the real ones and identity facts can
be re-established after `load` by a new check.

### R9. Per-value lifetimes (P5)

A value may carry its own lifetime (HTTP `max-age`, cookie expiry). `check x <= lifetime(x)`
uses it as the bound. The checker treats the bound as a value fixed at observation time; the
proof decays by the v0.1 time rule.

### R10. Time rule

Unchanged from v0.1, and it applies **only to `Age` proofs**. Stable facts, links, version
witnesses and preconditions are about incarnations and versions, not time, so they survive
awaits, slow calls and loop iterations.

## 6. What is checked before running and what while running

| Where | What |
|---|---|
| Static checker (model language now; Python/TypeScript later) | how observations flow into every sink and every branch; which requirement each input must meet; that every `check`, `check_link` and `check_version` handles all arms; that each precondition names the target the input was observed on; that `Age` proofs are still alive (time rule) |
| Run-time library (`rf/lib.py` successor) | the actual comparisons (UID, version, lifetime, monotone bound); carrying observations through storage; sink wrappers that refuse a value without the right proof |
| Server (trusted) | atomic precondition checks; server-enforced monotone fields |
| Declarations (trusted, written by the programmer) | stable, monotone and ordered fields; links; snapshots; clock skew |

## 7. Security model (trusted base)

v0.2 handles **honest but delayed** views: caches that lag, servers that serve old versions,
controllers that restart. It does not handle a lying server, a forged label or a compromised
cache. The assumptions, each one stated in the case or program that relies on it:

- **A1 clock contract** (v0.1): declared skew bounds hold.
- **A2 preconditions:** the server checks a precondition atomically with the effect.
- **A3 stable fields** are stable per incarnation.
- **A4 identities** are never reused.
- **A5 links:** a strong link is written when the child is created and never rewritten; a weak
  link is trusted only under A7.
- **A6 ordered versions:** declared only where the source documents an order.
- **A7 snapshot:** reads tagged with one snapshot reflect one consistent past state.
- **A8 monotone fields** really never decrease (marked server-enforced or application invariant).

The randomised soundness test (section 8) checks the checker *given* these assumptions, and the
"contract breach" run shows what happens when one is broken, as v0.1 already does for A1.

## 8. How v0.2 will be tested

1. **Formal core first:** `docs/FORMAL-v0.2.md` (syntax, meaning of each requirement, rules,
   soundness statement, proof sketch). Paper proof, not machine-checked.
2. **New files:** `rf/ir2.py`, `rf/checker2.py`, `rf/runtime2.py`; the v0.1 files stay frozen.
3. **Simulator ground truth:** objects with incarnations and versions over time; deletion and
   re-creation with the same name; caches that lag by different amounts per object type; servers
   that enforce preconditions; monotone fields.
4. **Randomised soundness test:** as for v0.1, every run of an accepted program must satisfy every
   sink's requirements against the ground truth. Planted checker bugs that the test must find:
   - W1 server ignores preconditions;
   - W2 a non-stable field treated as stable;
   - W3 a weak (name) link accepted without a snapshot;
   - W4 version order used on an unordered source;
   - W5 a monotone lower bound used to *allow* a write;
   - W6 an `Unknown` arm allowed to reach the sink (fail open);
   - W7 a link accepted without binding the applied target (R3 step 2 skipped).
   Plus contract-breach runs for A3, A5 and A7.
5. **Conservative extension:** the 24 example programs and the 18 study-1 cases must give exactly
   the v0.1 verdicts, apart from the clock-after-storage exception, where every difference is
   listed.
6. **Re-score the 29 known bugs** with new case files written by the conversion rules in section
   10. Reported as **design data**: a high score there is expected and is not evidence.
7. **Study 3** (section 9) is the only evidence.

### Predictions (design data, recorded before v0.2 exists)

Kubernetes, 11 fixes:

| Prediction | Cases |
|---|---|
| accepted, no extra assumption (2) | RMQ-648, PXC-716 (strong link plus UID precondition) |
| accepted only under a snapshot assumption (2) | ECK-5249, PXC-725 (UID precondition on the child; owner bound only through the snapshot) |
| rejected as written (7) | CO-402, CK-316, ZK-312, PSMDB-430 (strong link, but delete by name: R3 step 2 fails); CO-407 (weak link and delete by name); ZK-314 (fails open when the recorded version is missing; needs ordered versions, which Kubernetes does not promise without KEP-5504); RMQ-653 (allows an action on a cached lower bound) |

Study 1: all 18 verdicts and all 18 fix acceptances are predicted unchanged. The four cases
where the clock rule refused after storage (GA1, GA2, RC1, AIO1) are the exception allowed by
Theorem 2: with P4 the checker knows the clocks, so the refusal should stay but its message should
change from "cannot show the same clock" to naming the two clocks. Any verdict change there is
reported.

All 11 buggy Kubernetes versions are predicted to stay flagged. The rejections are predictions about what
v0.2 can *prove*, not claims that the fixes fail in practice; each rejection will come with the
concrete interleaving the simulator finds, if it finds one.

## 9. Study 3 (to be pre-registered separately, before screening)

Two parts, each with its own registered method:

- **T, check then wait:** bugs where code checked state, waited (timeout, retry, requeue,
  delayed apply), then acted. The one fair test of the time rule. Candidate lists include
  timeout and retry bugs in client libraries and controllers, and delayed-apply incidents such as
  the October 2025 AWS DNS outage (an incident, not a code fix; it can motivate but not count).
- **V, fresh identity and version bugs:** from bug lists **not used before**. A first candidate:
  the bug list of Acto (SOSP 2023), screened like Sieve's.

One methodological rule is fixed now: candidates come from **bug lists**, never from searching
for a fix pattern (such as "UID precondition"), because that would select bugs v0.2 already
handles.

## 10. Conversion rules for v0.2 cases (fixed now, before any v0.2 case is written)

- **Kubernetes delete, or finalizer cleanup of children:** `Inc`.
- **Kubernetes update or patch whose content comes from an owner's spec:** `NoRollback`; also
  `Inc` if the target was selected through the owner.
- **Resize or any write to a declared monotone field:** `Mono(q)`.
- **`Age(b)`** only where the project states a time bound in code, comments or docs. The study-2
  default of 0 ms is dropped for sources with no timestamp, because no code could meet it.
- **Stable fields (Kubernetes):** `metadata.uid`, `metadata.deletionTimestamp` (set). Others only
  with a cited document.
- **Monotone fields (Kubernetes):** PVC `spec.resources.requests.storage` (server-enforced, the API
  rejects a smaller value); any other field as an application invariant with a cited line.
- **Ordered versions:** `metadata.generation`; `resourceVersion` only with a cited KEP-5504
  implementation in the cluster version under study.
- **Links:** an owner reference with `controller: true`, or a UID label written when the owner
  creates the child, is **strong**; a label written later from a name match is **weak**.
- **Snapshots:** declared only when the bug's reproduction (for example Sieve's workload) shows
  that all reads come from one lagging view; the declaration cites that line.

## 11. Changes after registration

Any change to sections 3–10 after the registration commit is listed here with its date and
reason. The registered text above is left as it was. Study 3 tests the rules **as amended
here**, because every amendment below was made before any study-3 bug was opened (phase 0b of
`evaluation/study3/METHOD.md`) and came from building and testing the checker, not from new bugs.
None of them changes a predicted verdict in section 8.

**Amendment 1 (18 December 2026): NoRollback needs the server to confirm the witness.** R6 and
FORMAL section 5 let `NotOlder` discharge `NoRollback` on its own. That is unsound: the witness
is read from a view of the target, and if that view is old, the witness is old too, so "newer
than the witness" does not mean "newer than the last update". Found while writing the
simulator's oracle; the example K09 (ZK-314 pattern) shows the failure in 7 of 400 runs.
`NoRollback` is now discharged only by `NotOlder` **plus** `pre ver` on the target (or a 0 ms
read of the target). The planted bug W8 (the registered rule) is found by the randomised test.

**Amendment 2 (18 December 2026): only a *set* stable field is a stable fact.** R3 said a value
computed from stable fields is a stable fact. But `deleting = false` is not stable; only
`deleting = true` is. The checker treats a stable field as a lasting fact only inside the
`then` branch of an `if` that tests that field directly. A value derived from it (for example
through `derive`) loses this, which is conservative (example K18).

**Amendment 3 (18 December 2026): a timestamped view cannot be in a snapshot group.** Found by
the randomised test: a program was accepted under A7 while one of its "snapshot" views was a
direct read that showed the current state. A view that records its observation time shows the
state at that time, so it cannot also show a shared past state, or its timestamp would be
false. Such a declaration is now rejected.

**Amendment 4 (18 December 2026): clarifications of the formal core.**
- The new checks are decisions. Inside an arm of `check_link`, `check_version` or `check_ge`,
  the compared data counts as a branch condition (as `if` does), so actions in those arms must
  meet their requirements for it too. In an `Unknown` arm the whole objects count.
- Inc for an input that is not an object observation is met only by a 0 ms proof (I-fresh).
- A7 includes that, in any consistent state, a child found by name belongs to the owner
  incarnation of that same state (children are removed with their owner).
- Link fields never change for an incarnation (A5). "Weak" means the program can compare them
  only by name, which cannot tell incarnations apart; a weak link check therefore yields a link
  only inside a declared snapshot (as registered).
- Model limitation: an action with Inc, NoRollback or Mono requirements inside a function called
  under a branch is rejected, because the callee cannot see the caller's decisions. Actions in
  functions called outside any branch are checked normally.

## 12. Related work this design moves towards

v0.2 moves closer to existing ideas, and the novelty claim narrows accordingly:

- **Stable properties** of distributed systems (Chandy and Lamport, ACM TOCS 1985): a stable
  predicate stays true once true. R3 applies the idea per incarnation.
- **Monotonicity and coordination-free consistency** (Hellerstein and Alvaro, "Keeping CALM",
  CACM 2020). R6's lower bounds are the same intuition at the level of one field.
- **Optimistic concurrency** (Kubernetes preconditions and `resourceVersion`), and consistency
  types (IPA, MixT). R4 makes the server's check an explicit discharge.
- **Sieve** (OSDI 2022), the source of study 2's bugs.
- **Time-graded modal types** (FoSSaCS 2023) for the `Age` part.
- **To read before any claim of novelty:** work on verified Kubernetes controllers by the Sieve
  authors (for example Anvil, OSDI 2024), and anything on identity binding in controllers.

The claim v0.2 can aim for is narrow: **one program-level discipline that puts age, identity,
version and monotone requirements side by side, treats conditional writes as discharges, and
makes the "precondition protects only the object written" condition checkable.**

## Acknowledgements

The design was drafted with the help of Claude (Anthropic), an AI assistant, which read the 11
fix commits and wrote this text under the author's direction. The author directs the work and
reviews the results.
