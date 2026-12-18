# Study 2 cases under v0.2: re-scoring (design data, not evidence)

18 December 2026. Run with `python3 evaluation/kubernetes-v02/evaluate.py`; figures in
`results.json`.

**Read this first.** These 11 Kubernetes bugs were read while the v0.2 rules were designed
(`docs/DESIGN-v0.2.md`, section 2). A good score here is expected and proves nothing about
v0.2. It shows what v0.2 says about the bugs that shaped it, and how well the registered
predictions (DESIGN section 8) held. Study 3 (`evaluation/study3/METHOD.md`) is the test.

The conversion choices are in the header of `cases.py` and follow DESIGN section 10. They were
fixed before any v0.2 verdict on these cases was seen. Each case models the same actions as the
frozen study-2 case, no more.

## Results

| Case | Kind | Buggy version | Project fix | Fix with no snapshot | Predicted | Simulated fix fails (search) |
|---|---|---|---|---|---|---|
| CO-402 | L | flagged | rejected | rejected | rejected ✓ | 167 / 3,000 |
| CK-316 | L | flagged | rejected | rejected | rejected ✓ | 167 / 3,000 |
| ZK-312 | L | flagged | rejected | rejected | rejected ✓ | 167 / 3,000 |
| PSMDB-430 | L | flagged | rejected | rejected | rejected ✓ | 167 / 3,000 |
| CO-407 | L* | flagged | rejected | rejected | rejected ✓ | 151 / 3,000 |
| RMQ-648 | L+P | flagged | rejected | rejected | accepted ✗ | 168 / 3,000 |
| PXC-716 | L+P | flagged | **accepted** | accepted | accepted ✓ | 0 / 300 |
| ECK-5249 | P | flagged | **accepted under A7** | rejected | accepted under A7 ✓ | 0 / 300 |
| PXC-725 | P | flagged | rejected | rejected | accepted under A7 ✗ | 102 / 3,000 |
| ZK-314 | V | flagged | rejected | rejected | rejected ✓ | 872 / 3,000 |
| RMQ-653 | M | flagged | rejected | rejected | rejected ✓ | 117 / 3,000 |

- **Buggy versions:** 11 of 11 flagged, as in study 2.
- **Project fixes:** 1 accepted, 1 accepted under the snapshot assumption (A7), 9 rejected.
  In study 2 (v0.1), none were accepted and 4 could not be expressed.
- **Predictions:** 9 of 11 held. Both misses went the stricter way (see below).
- **Simulator:** every fix that v0.2 rejects fails in the model, through the interleaving the
  rejection names. The two accepted fixes show no failure. With identical models, the four
  strong-link cases give identical figures.

## What the rejections say

- **CO-402, CK-316, ZK-312, PSMDB-430 (strong link, delete by name).** The fix ties the child
  that was *read* to the owner's UID, but deletes by name with no precondition. In the model,
  when a child with the same name was re-created during the lag, the delete removes a child of
  *another* owner incarnation.
- **CO-407 (weak link, delete by name).** The same gap. In the model the deleted PVC is a later
  incarnation of the one observed.
- **ZK-314 (version order).** Kubernetes treats `resourceVersion` as equality-only, the fix goes
  ahead when the recorded version is missing, and the update has no `pre ver`.
- **RMQ-653 (monotone quantity).** A cached size is only a lower bound. In the model, a resize
  the guard allowed writes a value below the true size.

These are statements about what v0.2 can prove and what can happen **in the model**. They are
not claims that the projects' fixes fail in practice. Whether these windows can be reached in a
real cluster is not established.

## The two prediction misses

- **RMQ-648.** The prediction (accepted) considered only the statefulset delete, which the fix
  guards with a controller-reference check and a UID precondition. The step before it, which
  labels pods selected by the cluster's *name* (`reconcile_finalizer.go`, unchanged by the
  fix), was modelled in study 2 and so is modelled here. It has no link and no precondition.
  Scored alone, the statefulset delete is accepted.
- **PXC-725.** The prediction (accepted under A7) overlooked that the decision ("the proxy is
  disabled") is a spec field, which can change back. Under R3 and amendment 2, a snapshot binds
  identities but does not make a changeable fact last. The model shows the consequence: the
  spec field changed after the read, and the UID precondition still let the delete through,
  because the PVC was the same incarnation. The same can plausibly happen
  in Kubernetes, because a re-enabled proxy's statefulset adopts an existing PVC with the same
  name, which keeps its UID. Not confirmed.

## Observations outside the model scope

- **PXC-716.** After the guarded statefulset delete, the same function deletes the cluster's
  PVCs and secrets, selected by labels, with no precondition (`deleteStatefulSet`,
  `controller.go` at `a8da61ad`). Study 2 modelled only the statefulset delete, so this step is
  not scored. A later fix (`838fb303`, PXC-725) added UID preconditions to those deletes.
- **ECK-5249** is accepted only under A7: its owner is bound through the snapshot (Sieve's
  stale-state test, in which one lagging API server serves every read). With no snapshot it is
  rejected. Whether the real informer caches give one consistent view is the assumption.

## Acknowledgements

The conversion and this report were prepared with the help of Claude (Anthropic), an AI
assistant, under the author's direction. The author directs the work and reviews the results.
