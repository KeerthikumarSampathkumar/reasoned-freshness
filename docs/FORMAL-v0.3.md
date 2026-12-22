# Reasoned Freshness v0.3: formal core (changes to v0.2)

Keerthikumar Sampathkumar. 22 December 2026, written with the v0.3 checker, after
`docs/DESIGN-v0.3.md` was registered (section 6 there sketched this).

This is a paper definition with a proof sketch, **not machine-checked**. It lists only what changes
from `docs/FORMAL-v0.2.md`; everything else there holds unchanged. Rule names R11–R15 and amendment
numbers refer to the design document.

---

## 1. `Inc`, restated (R13)

FORMAL-v0.2 section 6 required, for every input `(o, F)` of a sink on target `y`: (a) every field
in `F` read from `o` still has, at the time `T_a` the effect is applied, the value the decision used
(or `F` is identity-only); and (b) the applied incarnation `u_a` is `u(o)` or a child linked to it.

The proof of I-fresh there establishes `u_a = u(o_y)`, not (b), so the definition and the rules
disagreed whenever `o ≠ o_y` and `o` is not linked to the target. v0.3 replaces (b) by:

- **(b′)** `u_a = u(o_y)`: the effect is applied to the incarnation the target was observed as. For
  an input `o ≠ o_y` that the target is linked to (I-link, I-snap), additionally the target's link
  names `u(o)`. For a create (R15), (b′) reads: at `T_a` the key is as observed (absent).

(b′) is what every v0.2 rule proves: I-ver and I-uid by Lemma 4 (`o = o_y`); I-link and I-snap by
Lemma 4 plus Lemma 2; I-fresh by both observations being current. So every program v0.2 accepts
satisfies the restated `Inc` (this is part of Theorem 3).

## 2. New discharge rules

- **(I-fresh-pre)** `Fresh(o, 0, d) ∈ Π` covering the sink's duration, `o ≠ o_y`, and the sink
  carries `pre uid` or `pre ver` on `y`.
  *(a)* `o` is current within the sink's duration (the v0.1 argument with bound 0); *(b′)* Lemma 4.
- **(I-absent)** `o = o_y`, the action creates (`effect = create`), it carries `pre absent`, and
  `F ⊆ {uid}` (Amendment 2).
  *(a)* the only fact relied on is the target's existence, which A2′ (below) re-checks atomically;
  *(b′)* A2′ gives that the key has no incarnation at `T_a`.

**A2′ (create precondition):** a sink with `pre absent` applies its effect at `T_a` only if no
incarnation of `key(y)` exists at `T_a`, atomically.

## 3. Server-checked actions (R14)

**A9 (server checks), per declaration.** For a sink or act declaring `server_checks = C`, when it is
executed through `sink_try` / `act_try`, the receiver applies the effect only if every requirement
in `C` holds at `T_a` for the value it was sent, and otherwise applies nothing and reports the
refusal (arm `Rejected`).

**Lemma 8.** Under A9, every effect applied through the `ok` arm satisfies the requirements in `C`
at `T_a`. *Immediate from A9.* The checker discharges the requirements in `C` for the value sent
and checks every other requirement (including decisions taken under a branch) as before. No fact
is added in either arm, so Lemma 5 (fact invariant) is unaffected.

## 4. Loop heads (R11)

The loop rule computes `h₀ = σ_entry`, `h_{i+1} = ∇(h_i ⊔ (σ_entry ⊔ body(h_i)))`, where `⊔` is the
merge of states (ages: maximum; facts: intersection; merged observations: section 5) and `∇` raises
each age that grew to the smallest program threshold at least as large (rounds 1–12), or to ∞
(later rounds). It stops when `h_{i+1} = h_i`.

**Lemma 6 (post-fixpoint).** If the rule stops at `h`, then `σ_entry ⊑ h` and `body(h) ⊑ h`, where
`⊑` means "every age at most as large, every fact kept". *By construction: `h = ∇(h ⊔ σ_entry ⊔
body(h))` and `∇` only raises ages.* The v0.1 and v0.2 soundness arguments for loops need only
this property, so they carry over. The thresholds choose which post-fixpoint is found, not whether
it is one. Planted bug W9 (Amendment 1) accepts a widened head without checking it against
`body`, and is found by the randomised test.

## 5. Merged observations (R12)

At a merge point `ℓ`, if a variable `x` holds observation `o₁` on one path and `o₂ ≠ o₁` on the other,
both of the same view, the merged state names a fresh observation `m = (view, ℓ, x)`: on the first
path every occurrence of `o₁` is renamed `m`, on the second every occurrence of `o₂`; the states are
then merged as usual (facts about `m` kept only if present on both paths).

**Lemma 7 (merged observations).** In every run reaching `ℓ`, `m` denotes the single observation
`x` holds there, and every fact about `m` in the merged state holds of it. *On each path, the renamed
facts are facts about the observation `x` holds on that path (Lemma 5 on that path); a fact kept
holds on both paths, hence of whichever observation the run took.* An origin already renamed on a
path is not renamed again (the variable then loses object identity, as in v0.2), which is
conservative. Planted bug W10 keeps facts from one path only and is found.

## 6. Results

**Theorem 1′ (soundness of v0.3).** If the v0.3 checker accepts a program, then in every run that
satisfies A1–A9 and A2′, every effect applied satisfies its requirements as in section 6 of
FORMAL-v0.2 with `Inc` restated as in section 1. *Proof sketch:* the v0.2 proof, with Lemma 5
extended by Lemmas 6 and 7 (loop heads and merges keep the fact invariant), and the new cases
I-fresh-pre, I-absent (section 2) and server-checked requirements (Lemma 8).

**Theorem 3 (v0.3 refines v0.2).** Every program v0.2 accepts, v0.3 accepts; and wherever v0.2
reports no "not an object" error, v0.3's error locations are a subset of v0.2's. *Sketch:* R11
yields loop heads with ages no larger than v0.2's (v0.2 raises to ∞ where v0.3 raises to a threshold,
and both sequences ascend from the same entry state); R12 keeps strictly more information at merges
of one view (v0.2 drops object identity there); R13–R15 only add discharges. The exception is where
v0.2 reported "not an object": R12 replaces that error by a judgement of the requirement, which may
be an error at the action instead. *Tested* on 170 named programs and 40,000 random ones
(`tests/test_refinement3.py`); not proved mechanically.

## 7. What is still not covered

- Locks and other mutual exclusion.
- **L4 (found while scoring the design data):** a decision taken on old data that only *filters* an
  attempt, where the action inside is protected again by a fresh check or a server check (Nomad
  #43's fix: skip what the earlier walk saw as non-regular, then re-check the opened file). The
  stale branch condition stays attached to everything inside the branch, so such fixes are
  rejected. This rule is unchanged since v0.1.
- Per-value lifetimes, refresh obligations, and the other limits listed in FORMAL-v0.2.
