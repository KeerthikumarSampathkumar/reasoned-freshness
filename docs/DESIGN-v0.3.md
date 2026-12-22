# Reasoned Freshness v0.3: design

Keerthikumar Sampathkumar, Independent Researcher, Chengalpattu, India
(ORCID 0009-0005-5615-015X). Draft of 22 December 2026.

**Status: rules registered, not yet implemented.** This file is committed **before** the v0.3
checker is written. The commit date is the registration date. Any later change to a rule is
recorded in section 11 with its reason; the version registered here stays the one tested.

The v0.1 and v0.2 checker files stay frozen (`evaluation/real-bugs/FROZEN_CHECKER.sha256`,
`evaluation/study3/FROZEN_CHECKER_V02.sha256`). v0.3 is built in new files (`rf/checker3.py` and,
if needed, `rf/ir3.py`, `rf/runtime3.py`), copied from v0.2 and extended.

Everything v0.3 is designed from is **design data**: the 50 cases of studies 1 to 4 and the
sensitivity variants of study 4. None of it can test v0.3. Only a later pre-registered study on
bugs not yet read (section 9) can.

---

## 1. Why v0.3

Four studies, 50 real bugs. What they showed, in the order it matters for the design:

1. **The catches come from "check before use".** Every buggy version in all four studies was
   flagged, and a naive baseline (B0) flags the same ones. The checkers' measurable advantage is
   fewer false alarms on correct fixes (study 4: 4 fewer than B0 on 14 fixes).
2. **So precision on correct code is what the checkers have to offer, and study 4 found three
   places where it fails** (study 4 RESULTS, "Three limits"):
   - **L1.** v0.1 (and v0.2, which copies it) widens any age that grows round a loop to
     "unbounded". A correctly guarded check–sleep–renew loop (Vault #190, variant S2) is rejected:
     the checker cannot accept the correct form of the pattern its time rule exists for.
   - **L2.** v0.2 loses object identity when a variable may hold one of two observations of the
     same view (after an `if` that re-reads on one path, or at a loop head). kubectl #511's fix is
     rejected as "not an object" instead of being judged.
   - **L3.** v0.2's rule for an input that is not an object observation (I-fresh) demands the
     target be freshly read even when the action carries a UID precondition (#5, variant S5).
3. **Shapes that cannot be written** (studies 3 and 4): act, observe the server's rejection,
   refresh, retry (HIVE-20349, KAFKA-8341, etcd #158); a check the operating system makes at the
   time of use (Nomad #43); a create-only write (#3, which study 4 had to write as `pre ver`,
   choice C3); a lock (controller-runtime #13).
4. **The time rule** changed no verdict in 50 bugs, because in every one the buggy code never
   checked the stale value at all. It is still needed for soundness (the randomised tests find
   violations without it).

## 2. A finding in the v0.2 formal core

FORMAL-v0.2 section 6 defines `Inc` as (a) every field relied on is still true at the time `T_a`
the effect is applied (or is identity-only), and (b) the applied incarnation `u_a` is the
incarnation `u` of the input observation `o`, or a child whose link names `u`.

Its proof of **I-fresh** for an input `o ≠ o_y` concludes `u_a = u(o_y)` — the *target's*
observed incarnation — not `u_a = u(o)`. Condition (b) cannot hold when `o` and the target are
different objects with no link (a scheduler deciding from a preemptor's nomination, then deleting
a victim): no rule could then accept any action whose decision reads one object and acts on
another. The rules as implemented already mean something else. **v0.3 states `Inc` as the rules
use it** (R13), and the proof sketch is redone for it.

## 3. Decisions

| In v0.3 | Out of v0.3 (stated as limits) |
|---|---|
| L1: loop widening to declared bounds (R11) | locks and other mutual exclusion (#13) |
| L2: merged observations of one view (R12) | a checker for real Python or TypeScript code |
| L3: `Inc` restated; I-fresh with a precondition (R13) | changing what v0.1 or v0.2 accept |
| actions whose rejection is observed (R14) | per-value lifetimes (HTTP max-age), refresh obligations |
| create-only writes (R15) | |
| the time rule kept unchanged; its claim narrowed (R16) | |

## 4. Vocabulary added

- **Server-checked action.** An action whose receiver refuses it, and says so, when the value it
  was given is no longer current: a coordinator answering NOT_COORDINATOR, a server rejecting a
  token from an old auth revision, a node refusing a query for data it no longer holds, the
  operating system refusing a path that leaves an `os.Root`. Declared per sink or act, with the
  property it checks.
- **Merged observation.** The value of a variable after paths that hold different observations of
  the same view meet: "one of these observations", with only the facts true of all of them.
- **Threshold.** A bound that appears in the program: a sink's `require_ms`, an `Age(b)` bound, a
  `check` bound, a source's or sink's `max_ms`.

## 5. Rules

### R11. Loop heads widen to the next threshold, not straight to unbounded (L1)

At a loop head, when an age bound grows between iterations, v0.1 and v0.2 set it to unbounded. v0.3
first sets it to the **smallest threshold of the program at least as large** as the new bound, and
only to unbounded when no threshold is large enough. Iteration continues until the head is stable
(as now: at most 12 rounds, then unbounded for anything still growing). The head ages are
**joined** with the previous head before widening, so the sequence only grows and stops.

*Soundness:* the analysis still ends at a post-fixpoint (the body applied to the head gives ages no
larger than the head's), which is what the v0.1 soundness argument for loops needs; the thresholds
only choose which post-fixpoint is found. This is the standard "widening with thresholds".

*Effect:* the Vault S2 loop (check at 1.6 s, sleep 4.4 s, renew at the top requiring 6 s) settles
at 6 s and is accepted. A loop with no check inside still widens to unbounded.

### R12. Paths that hold different observations of one view merge into one observation (L2)

When two paths meet and a variable holds observations `o₁ ≠ o₂` **of the same view** (same object
source), v0.3 gives it a **merged observation** `m` named after the merge point (stable across loop
rounds). `m` keeps:
- the largest age of the two;
- the fields read, from either;
- every fact (stable field set, link, `NotOlder`, `Ge`) that holds for **both** `o₁` and `o₂`
  (each renamed to `m`), and no other.

Observations of different views still merge into a non-object value, as now.

*Soundness:* in every run the variable holds exactly one of `o₁`, `o₂`; every fact kept holds for
that one; the requirements are then checked for `m` exactly as for a single observation. This is
the usual treatment of a merge of two values by naming the merge (an SSA φ).

*Effect:* kubectl #511's fix is judged instead of failing as "not an object": the old pod kept on a
failed re-read gives `m` an unbounded age, so the eviction is rejected for `Inc` — for the real
reason that the old path exists.

### R13. `Inc` as the rules use it; I-fresh with a precondition (L3, section 2)

`Inc` for a sink on target `y` (observed as `o_y`), for every input `(o, F)`:
- **(a)** every field in `F` read from `o` has, at `T_a`, the value the decision used, or `F` is
  identity-only (unchanged);
- **(b′)** the applied incarnation is the observed target's, `u_a = u(o_y)`; and when `o ≠ o_y` is
  an observation the target is linked to, the target's link names `u(o)` (I-link, I-snap).

Rules, v0.2's plus one:
- I-ver, I-uid, I-link, I-snap: unchanged.
- I-fresh (unchanged): `Fresh(o, 0)` and, if `o ≠ o_y`, `Fresh(o_y, 0)`.
- **I-fresh-pre (new):** `Fresh(o, 0)` covering the sink's duration, `o ≠ o_y`, and the sink carries
  `pre uid` or `pre ver` on `y`. (a) holds because `o` is current; (b′) holds by Lemma 4 (the
  precondition binds the applied incarnation to `u(o_y)`).

*Effect:* a decision from a freshly read, non-object value (the scheduler's in-memory nomination)
that deletes a victim **with** a UID precondition is accepted; deleting it **by name** is still
rejected, as it should be (#5 as written).

### R14. Actions whose rejection is observed (refresh on rejection)

New statements:

```
("sink_try", sink, var, {"ok": [...], "Rejected": [...]})
("act_try",  act, var, target, pre, {"ok": [...], "Rejected": [...]})
```

A sink or act may declare `server_checks`: the requirements its receiver enforces, refusing the
action and reporting the refusal when they fail (**assumption A9**, per declaration, cited to the
project or protocol). Through `sink_try` / `act_try`:
- the declared requirements are **discharged by the receiver** for the effect (the effect happens
  only in `ok`), and the verdict is marked "under assumption A9 (name)";
- **both arms must be present** (fail closed, as every `check` arm);
- nothing is learned in `Rejected`: the value used stays as old as it was, so a retry must
  re-read (a `loop` around read, `sink_try`).

A server-checked sink used through plain `sink` gets no discharge (the rejection is not observed,
which is exactly the etcd #158 bug).

*Soundness:* under A9 an applied effect satisfies the declared requirement at the time it is
applied; requirements not declared as server-checked are checked as before.

### R15. Create-only writes

`Act(effect="create")` with precondition `pre absent`: the receiver creates the object only if no
incarnation with that key exists, atomically (A2 extended). It discharges `Inc` for the target
observation it was decided from (the observed absence), like I-ver (**I-absent**). This replaces
study 4's choice C3 with a declared rule.

### R16. The time rule

Unchanged. Its claim is narrowed in every document: it is needed for soundness, it has not changed
a verdict on a real bug in 50, and R11 is what lets it accept the correct form of the pattern it
targets. Removing it would make the checker unsound for check–then–wait code; keeping it costs
nothing on code that checks immediately before use.

## 6. Formal core changes (FORMAL-v0.3 to be written with the code; sketched here)

- Section 6 of FORMAL-v0.2: `Inc` (b) replaced by (b′) (R13).
- New Lemma 6 (thresholds): the loop rule's result is a post-fixpoint, so Lemma 5 (fact invariant)
  holds at loop heads.
- New Lemma 7 (merged observations): a fact about `m` holds of whichever observation the run took.
- New Lemma 8 (A9): an effect applied through `ok` satisfies the declared server-checked
  requirements at `T_a`.
- Theorem 1 (soundness) re-proved with the cases I-fresh-pre, I-absent and A9.
- **Theorem 3 (v0.3 refines v0.2):** every program v0.2 accepts, v0.3 accepts. On every program
  where v0.2 reports no "not an object" error, v0.3's error locations are a subset of v0.2's.
  (Where v0.2 reports "not an object", R12 replaces that error by a judgement of the requirement,
  which may be an error at the action instead.) R11 and R12 only make abstract states more
  precise; R13 to R15 only add ways to discharge. To be tested on all corpora and random
  programs, not only argued.

## 7. Security model (trusted base) additions

A9 (server checks) is trusted per declaration, like A2. A wrong `server_checks` declaration voids
the guarantee for that action, as a wrong precondition declaration does in v0.2. Each declaration
in an example or case must cite the receiver's documented behaviour.

## 8. How v0.3 will be tested

1. **All earlier tests still pass** with the frozen checkers (unchanged files).
2. **Refinement (Theorem 3):** on the v0.1 and v0.2 example corpora and 20,000 random programs of
   each kind, v0.3 accepts everything v0.2 accepts, and its errors are a subset of v0.2's wherever
   v0.2 reports no "not an object" error.
3. **Soundness:** the v0.2 randomised test extended to generate loops that re-read, paths that
   re-read an object on one branch, decisions from non-object values with preconditions,
   `sink_try` / `act_try` with a simulated receiver, and creates. 50,000 programs; **0 violations
   in runs of accepted programs** is required.
4. **Planted checker bugs, each to be found by the randomised test:**
   - W9: widen to a threshold **without** joining with the old head (may stop below a fixpoint);
   - W10: keep a fact on a merge when it holds on **one** path only;
   - W11: I-fresh-pre accepted **without** a precondition;
   - W12: `sink_try` discharges in the `Rejected` arm too;
   - W13: `pre absent` discharges `Inc` for an object observed **present**.
5. **Broken assumption:** A9 (a receiver that accepts a stale request) must be visible.
6. **Design data re-scored** (section "Predictions"), clearly labelled as design data.

### Predictions (design data, recorded before v0.3 exists)

On the frozen cases and variants of studies 1 to 4, run through v0.3 (and, where a fix was not
expressible, re-written with R14/R15 and marked as a re-conversion):

| # | Prediction |
|---|---|
| D1 | Every verdict that v0.2 accepted stays accepted (Theorem 3). |
| D2 | Every buggy version of studies 1–4 is still flagged (no new misses). |
| D3 | Vault #190 variant S2 (first renewal guarded) is **accepted**; the frozen #190 fix is still rejected, with errors only at the unguarded first renewal. |
| D4 | kubectl #511's frozen v0.2 fix is **rejected for `Inc`**, with no "not an object" error. |
| D5 | Scheduler #5: the frozen v0.2 fix (victims by name) is still **rejected**; variant S5 with a UID precondition is **accepted**. |
| D6 | Eviction #3 written as a create with `pre absent` is **accepted**; its buggy version is still flagged. |
| D7 | HIVE-20349, KAFKA-8341 and etcd #158, re-written with `sink_try` and a retry loop, are **accepted under A9**. |
| D8 | Nomad #43 re-written with an OS-checked `act_try` is **accepted under A9**; controller-runtime #13 (lock) stays **not expressible**. |
| D9 | The study 4 part-T fixes as frozen stay rejected (0 of 3): their rejections are for real paths in the fixes, which v0.3 does not change. |
| D10 | The time rule still changes no verdict on any real bug (it is unchanged). |

A prediction that fails is reported, with its cause, before any fresh study.

## 9. The fresh test (study 5, registered separately)

v0.3 can only be tested on bugs not read while designing it. Study 5's method will be committed
before any of its bugs is opened. Candidate sources, to be fixed then: matches 601–805 of study 4's
registered list (listed with their subject lines in `evaluation/study4/matches.csv`, never
screened); commit histories of projects not used before, searched the same way. Its measures will
include, for every qualifying case, whether v0.3's new rules (R11–R15) were needed for the verdict,
so that the new rules are tested in the way the time rule was.

## 10. Conversion rules for v0.3 forms (fixed now)

- A fix that acts, observes a refusal and retries is written with `sink_try` / `act_try` only when
  the receiver's refusal is documented (cited); otherwise it stays not expressible.
- A create that the receiver refuses if the object exists is `Act(effect="create")` with
  `pre absent` (R15), not `pre ver`.
- Every other rule of DESIGN-v0.2 section 10 and of study 4's CONVERSION.md applies unchanged.

## 11. Changes after registration

Any change after the registration commit (22 December 2026, 16:01 IST) is listed here with its
reason; the registered text above is left as it was. All were made while building and testing
v0.3 on 22 December 2026, before any study-5 bug is opened.

**Amendment 1: planted bug W9 replaced.** The registered W9 ("widen to a threshold without joining
with the old head") is not a bug: each loop round merges the loop's entry state into the head, so
the heads only grow and the join changes nothing. The randomised test confirmed it (same verdicts
as the sound checker on 5,000 programs). W9 is now: *accept a widened loop head without analysing
the body under it again*, which is unsound and is found (1,674 violating runs in 20,000 programs).

**Amendment 2: I-absent needs the decision to rely only on the target's existence.** R15 said
`pre absent` discharges `Inc` for the target observation. That is sound only if the decision used
nothing but whether the target exists (`F ⊆ {uid}`): if it used other fields of an object that was
present when read and is gone when the create runs, those facts no longer hold. The planted bug
W13 is now exactly the registered rule (any fields), and it is found (102 violating runs).

**Amendment 3: the simulator's oracle checks Inc (b′).** The v0.2 oracle checked the target's
incarnation only when the decision relied on the target itself, so it could not catch an action
that relies on a fresh non-object value and hits another incarnation by name. To test R13 against
its own claim, the v0.3 oracle (`rf/runtime3.py`) checks (b′) whenever an action relies on any
input. Planted bug W11 is found with it (21 violating runs).

**Amendment 4: the randomised test generates facts made on one path and used after a merge.**
Without them the registered W10 was never exercised (0 violating runs). With them it is found
(104 violating runs).

**Amendment 5: coverage counts for R11 and R12.** The checker records when a loop head stops at a
threshold (`R11-threshold`) and when two observations are merged (`R12-merge`), so the randomised
test can show both rules are used by accepted programs.

## Acknowledgements

This design was drafted with the help of Claude (Anthropic), an AI assistant, under the author's
direction. The author directs the work and reviews the results.
