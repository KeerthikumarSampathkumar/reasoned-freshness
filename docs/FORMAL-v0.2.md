# Reasoned Freshness v0.2: formal core

Keerthikumar Sampathkumar. Draft of 18 December 2026, registered with `docs/DESIGN-v0.2.md`.

This is a paper definition with a proof sketch, written before the v0.2 checker. It is **not
machine-checked**. Its job is to say exactly what "accepted" will promise, so that the checker,
the simulator and the randomised test can be built to it and judged against it. Rule names
(R1–R10) and assumptions (A1–A8) refer to the design document.

---

## 1. The world (ground truth, what the simulator implements)

- **Keys** `k ∈ K` (an object's kind, namespace and name).
- **Incarnations** `u ∈ U`. Each incarnation belongs to one key, is created at time `born(u)` and
  may be removed at time `gone(u)`. A new object with the same key gets a new incarnation.
  *A4: incarnations are never reused.*
- **Versions.** Each incarnation has a finite sequence of versions `v₀ ≺ v₁ ≺ …`, each written at
  a time. `≺` is the true order. Whether a *program* may compare versions is separate (A6).
- **Fields.** `f(u, v)` is the value of field `f` in version `v` of `u`.
- **History** `H`: all of the above. `cur_H(k, T)` is the incarnation and version of key `k` at
  time `T` (or `⊥` if no incarnation is alive).

Declared properties, each an assumption about `H`:

| Assumption | Statement |
|---|---|
| A3 stable `f` | `f(u, v)` set and `v ≼ v'` ⇒ `f(u, v')` set |
| A8 monotone `q` | `v ≼ v'` ⇒ `q(u, v) ≤ q(u, v')` |
| A6 ordered versions | the program's version comparison agrees with `≺` |
| A5 strong link `g` | the link field `g` of a child incarnation `c` names one owner incarnation, fixed at `born(c)`: `g(c, v) = g(c, v₀)` for all `v` |
| A7 snapshot `S` | every read tagged `S` returns `cur_H(k, τ_S)` for one past time `τ_S` |
| A2 preconditions | a sink with `pre uid(y) = u` applies its effect at time `T_a` only if `cur_H(key(y), T_a)` has incarnation `u`, atomically; `pre ver(y) = (u, v)` likewise for `(u, v)` |
| A1 clock contract | as in v0.1 |

## 2. Observations and values

An **observation** is `o = (src, k, u, v, t, c, S)`: source, key, incarnation, version, recorded
time `t` (or `⊥`), clock `c`, snapshot tag `S` (or `⊥`). Its **truth**: there is a real time
`τ(o) ≤` the read's return time with `cur_H(k, τ(o)) = (u, v)`. For a cache source, `τ(o)` can be
arbitrarily old; v0.2 never assumes a bound on it unless `t ≠ ⊥` and the clock contract holds.

A run-time value `x` carries a **dependency map** `D(x)`: for each observation `o` it depends on,
the set of fields `F ⊆ Fields` it read from `o`. Operators join dependency maps (union per
observation), as in v0.1 (the age of a derived value is that of its oldest input).

A dependency `(o, F)` is **identity-only** if `F ⊆ Stable ∪ {uid}`.

## 3. Syntax (additions to the v0.1 model language)

```
s ::= …v0.1 statements…
    | read x ← src [in S]                      -- R2, R7
    | field x ← y.f                            -- D(x) = {(o_y, {f})}
    | check_link y ⇝ x { Linked: b₁ | Unlinked: b₂ | Unknown: b₃ }          -- R5
    | check_version x ≥ w { NotOlder: b₁ | Older: b₂ | Unknown: b₃ }       -- R6
    | check_ge n ≥ x.q { Ok: b₁ | Below: b₂ }                               -- R6
    | sink σ(x) on y [pre uid | pre ver]                                    -- R1, R4

σ declares req(σ) ⊆ { Age(b), Inc, NoRollback, Mono(q) }          -- R1
```

`on y` names the **target**: the variable whose single observation `o_y` identifies the object
the effect is applied to. A v0.1 sink is `sink σ(x)` with `req(σ) = {Age(b)}` and no target.

## 4. Static state

The checker tracks, at each program point:

- `Γ(x) = D♯(x)`: the abstract dependency map (observations named by their read site).
- `pc`: the variables of enclosing branch conditions (decisions, as in v0.1).
- `Π`: a set of **proof facts**:

| Fact | Made by | Decays with time? |
|---|---|---|
| `Fresh(o, b, d)` | `check` (v0.1) | **yes**: removed when the static elapsed bound since the check exceeds `d` (time rule, R10) |
| `Link(o_c, o_p, strong)` | `check_link`, arm `Linked`, strong link field | no |
| `Link(o_c, o_p, weak S)` | `check_link`, arm `Linked`, weak link, both reads in `S` | no |
| `NotOlder(o, w)` | `check_version`, arm `NotOlder`, on an ordered source | no |
| `Ge(n, o, q)` | `check_ge`, arm `Ok` | no |

`store` removes every fact about the stored value; `load` gives back its abstract observations
(origins, clocks, versions, incarnations) but no facts, and its possible reasons still include
`Unknown` and `Expired` (R8). v0.1 did the same except that the abstract observations became
`cell <name>`.

## 5. Discharge rules

Let `In(σ) = Γ(x) ⊔ ⨆_{p ∈ pc} Γ(p)` be the dependency map of the sink's argument and of every
decision above it. `sink σ(x) on y [κ]` is accepted iff **every** requirement in `req(σ)` is met
for **every** `(o, F) ∈ In(σ)`:

**`Age(b)`** (unchanged from v0.1): `Fresh(o, b', d) ∈ Π` with `b' ≤ b` and `d` still covering the
sink's declared duration.

**`Inc`**: one of
- **(I-ver)** `o = o_y` and `κ = pre ver`.
- **(I-uid)** `o = o_y`, `κ = pre uid`, and `(o, F)` is identity-only.
- **(I-link)** `(o, F)` is identity-only, `Link(o_y, o, strong) ∈ Π`, and `κ ∈ {pre uid, pre ver}`.
- **(I-snap)** `(o, F)` is identity-only, `κ ∈ {pre uid, pre ver}`, and either
  `Link(o_y, o, weak S) ∈ Π`, or `o` and `o_y` are both tagged `S` and the sink's selection of `y`
  depended on a field of `o` (a name match in the snapshot). The verdict is marked
  **"under assumption A7 (S)"**.
- **(I-fresh)** `Fresh(o, 0, d) ∈ Π` and, if `o ≠ o_y`, also `Fresh(o_y, 0, d') ∈ Π`, both covering
  the sink's duration.

The premise `κ ∈ {pre uid, pre ver}` in I-link and I-snap is **R3 step 2**: the link binds the
observed target; only the precondition binds the applied one.

**`NoRollback`**: `NotOlder(o, w) ∈ Π`, where `w` is the witness version recorded on the target at
its last write; or `o = o_y` and `κ = pre ver`.

**`Mono(q)`**, for the value `n` written to `q`: one of
- `Ge(n, o_q, q) ∈ Π` and `κ = pre ver` on the holder of `q`;
- `Ge(n, o_q, q) ∈ Π` and `Fresh(o_q, 0, d) ∈ Π`;
- the sink is declared to have the server enforce `q` (A8, server-enforced).

`Ge` alone never discharges `Mono`: an old observation of a monotone field is a lower bound
(Lemma 3), which justifies the `Below` arm (refusing) but not the `Ok` arm (allowing).

**Exhaustive arms.** Every `check_link`, `check_version` and `check_ge` must give every arm a
block, as `check` already must in v0.1. No fact is made in `Unknown`, `Unlinked`, `Older` or
`Below`, so a sink reached from those arms needs another discharge: **failing open is rejected**.

## 6. What a sink execution must satisfy (the meaning of `req`)

Let the sink execute and, if a precondition is present and passes, apply its effect at time `T_a`
to `cur_H(key(o_y), T_a) = (u_a, v_a)`. A precondition that fails means **no effect**, which
satisfies every requirement (v0.2 promises safety, not progress).

- **`Age(b)`**: as in v0.1, every input observation is at most `b` ms old at the sink.
- **`Inc`**: for every `(o, F) ∈ In(σ)` with `o = (·, ·, u, v, …)`:
  (a) every field in `F` read from `o` still has, in `cur` of `u` at `T_a`, the value the decision
  used — or `F` is identity-only, in which case its truth for `u` is permanent; and
  (b) the applied incarnation `u_a` is `u` itself or a child whose link field names `u`.
- **`NoRollback`**: every input version is `≽` the corresponding input version of the last effect
  applied to `u_a`.
- **`Mono(q)`**: `n ≥ q(u_a, v_a)`.

## 7. Results

**Lemma 1 (stable facts last).** If `(o, F)` is identity-only and `o` is true, then for every
`T ≥ τ(o)` at which `u` exists, every field in `F` has the same truth value for `u` at `T`.
*From A3 and A4: stable fields stay set, and `uid` is constant.*

**Lemma 2 (links last).** If `Link(o_c, o_p, strong)` was made, then the link field of
incarnation `u_c` names `u_p` for the whole life of `u_c`. *From A5.* For `weak S`, the same holds
under A7, restricted to the incarnations seen in `S`.

**Lemma 3 (lower bounds last).** If `q` is monotone and `o` observed `q = m` for incarnation
`u`, then `q(u, v) ≥ m` for every version `v` of `u` current at any `T ≥ τ(o)`. *From A8.*

**Lemma 4 (preconditions bind the applied target).** If the sink carries `pre uid(y)` and its
effect is applied, then `u_a = u(o_y)`; with `pre ver(y)`, also `v_a = v(o_y)`. *From A2.*

**Lemma 5 (fact invariant).** At every program point of an accepted program, in every run that
satisfies A1–A8, every fact in `Π` holds of the run: `Fresh` as in the v0.1 proof; `Link` by
Lemma 2; `NotOlder` by A6 and the comparison done at run time; `Ge` by the comparison done at run
time. *By induction over statements. Only `Fresh` facts depend on elapsed time, and the time rule
removes them exactly as v0.1 does; the other facts are about incarnations and versions, which
time does not change.*

**Theorem 1 (soundness).** If the v0.2 checker accepts a program, then in every run that
satisfies A1–A8, every sink execution that applies an effect satisfies `req(σ)` in the sense of
section 6. Verdicts marked "under assumption A7 (S)" are sound for runs where `S` satisfies A7.

*Proof sketch.* Take a sink that applies its effect, and one input `(o, F)`. Case on the rule
that discharged each requirement:
- `Age`: the v0.1 argument, using `Fresh` from Lemma 5.
- I-ver: Lemma 4 gives `(u_a, v_a) = (u(o), v(o))`, so every field read from `o` is unchanged:
  (a) holds and (b) holds with `u_a = u`.
- I-uid: Lemma 4 gives `u_a = u(o)`, so (b) holds; `F` is identity-only, so (a) holds by Lemma 1.
- I-link: Lemma 4 gives `u_a = u(o_y)`; Lemma 2 gives that `u(o_y)`'s link names `u(o)`, so (b)
  holds; (a) by Lemma 1.
- I-snap: as I-link, with Lemma 2 for weak links under A7; or, for a name match in `S`, A7 makes
  the match a fact about one past state, in which `u(o_y)` is the child that matched `u(o)`;
  with Lemma 4, (b) holds; (a) by Lemma 1.
- I-fresh: both observations are current within the sink's duration (v0.1 argument with bound
  0), so `u_a = u(o_y)` and every field read from `o` is current.
- `NoRollback`: `NotOlder` and A6 give the order directly; with `pre ver`, Lemma 4 makes the input
  the applied version itself.
- `Mono`: with `pre ver`, Lemma 4 gives `v_a = v(o_q)`, and `Ge` gives `n ≥ q(u_a, v_a)`; with
  `Fresh(o_q, 0)`, `o_q` is the applied version; with server enforcement, A8 says the server
  refuses `n < q(u_a, v_a)`, so any applied effect satisfies the requirement. ∎

**Theorem 2 (conservative extension).** A program that uses only v0.1 constructs gets the same
verdict from the v0.2 checker as from the v0.1 checker.
*Proof sketch.* Such a program has only `Age` sinks, no targets, no preconditions and no new
checks. The `Age` rule, the time rule and the treatment of `pc` are unchanged, and no other rule
can fire. The only other change, R8, replaces `cell <name>` by the stored value's real origins
after `load`, but adds no facts and keeps the same possible reasons, and an `Age` sink needs a
fact, so acceptance is unchanged. One exception must be checked rather than assumed: a clock
check that v0.1 could not decide for `cell <name>` may now be decided, which can turn a v0.1
refusal into a v0.2 refusal with a better message, or (if v0.1 refused only because the clock was
unknown) into an acceptance. Theorem 2 therefore holds **except for clock checks after `load`**,
and any such case is listed. ∎ This is checked by rerunning
the 24 example programs and 18 study-1 cases (DESIGN section 8, step 5).

## 8. What the randomised test can and cannot show

The simulator draws histories that satisfy A1–A8 (deletions, re-creations with the same key,
per-type cache lag, precondition-enforcing writes) and checks section 6 after every sink.
Breaking one assumption at a time (W-runs and contract-breach runs in the design) must produce
violations, which shows the assumptions are load-bearing. Passing the test is evidence, not proof:
it covers the histories the generator draws.

## Amendments (18 December 2026, before study 3; see DESIGN section 11)

1. **`NoRollback`** (section 5) is discharged by `NotOlder(o, w) ∈ Π` **together with**
   `κ = pre ver` on the target `y` from which `w` was read (or a 0 ms proof for `o_y`). In
   Theorem 1 the `NoRollback` case becomes: Lemma 4 gives `v_a = v(o_y)`, so the witness `w`
   read from `o_y` is the witness of the applied version, i.e. it records the input of the last
   effect on `u_a`; `NotOlder` and A6 then give the order. Without `pre ver`, `w` may be older
   than that record, and the registered rule was unsound.
2. **Identity-only** (section 2) depends on the value, not only the field: `(o, F)` is
   identity-only if every `f ∈ F` is `uid`, a link field, or a stable field **observed as set**.
   The checker knows a stable field is set only in the `then` branch of `if` on that field.
   Lemma 1 holds as stated for such dependencies.
3. **Well-formed declarations:** a view with `has_ts` has no snapshot tag.
4. **Arms of the new checks are decisions:** each arm of `check_link`, `check_version` and
   `check_ge` adds a branch condition depending on the compared data (in an `Unknown` arm, on the
   whole objects); `In(σ)` includes it.

## 9. Not covered

Functions and requirement polymorphism (treated as in v0.1: modes on parameters, extended with
the new requirement kinds); P1 known-lag sources, P3 refresh obligations, deadline budgets
(deferred); adversarial servers or forged links; liveness (a precondition that always fails makes
the program safe and useless). A machine-checked version (for example in Lean) is future work.
