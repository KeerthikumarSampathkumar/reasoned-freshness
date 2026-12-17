# Kubernetes controller study: phase 2 conversion notes

Written on 17 December 2026 with the case files, **before the checker or the simulator was
run on any case**. These are the judgment calls made while converting, under METHOD 5.2 and
5.4. They are frozen together with the cases in `cases/` (see `CASES.sha256`).

## Declarations used in every case

* **Reads through the controller's client** (`client.Get`, `client.List`): the default
  controller-runtime client reads from the informer cache, so each such read is a source with
  `versioned=True`, `may_lack_ts=True` (METHOD 5.2: the cache gives no observation time) and
  `max_ms=0` (an in-memory read takes no meaningful time). Clock `mono`.
* **Writes** (`Delete`, `Update`): sinks. No project gives a freshness bound for these
  actions, so every sink uses the METHOD 5.2 default, `require_ms=0` ("must be current when the
  action runs"). Every write uses `context.TODO()` or a context with no deadline, so
  `max_ms=None` (no timeout).
* **No waits were added.** In each bug the stale read and the wrong action happen in the same
  reconcile pass, with only cache reads in between. Sieve reproduces every one of these bugs by
  pausing an API server (`pauseAPIServer` in its test plans) so that the controller's view falls
  behind; the staleness is in the source, not in a delay inside the controller.

## How each project's fix is written (`after`)

The 11 fixes fall into three groups. The rule for each group was decided before scoring:

1. **Atomic delete precondition** (`DeleteOptions{Preconditions: {UID: ...}}`): ECK-5249,
   RMQ-648, PXC-716, PXC-725. Under METHOD 5.4 these are recorded as **"fix not expressible in
   v0.1"**; `after` is `None`. RMQ-648 and PXC-716 also compare the owner's UID before deleting,
   but the precondition is what makes the fix safe against a stale cache, so the whole fix is
   counted under 5.4.
2. **Non-atomic identity or version comparison** (UID label in the list selector, an ownership
   test, or a resource-version comparison): CO-402, CO-407, CK-316, PSMDB-430, ZK-312, ZK-314.
   v0.1 has no notion of object identity. The closest construct is a `check` whose `Superseded`
   arm skips the action, which is how the first study wrote version fixes (TQ1, AP1). The
   `after` versions are written that way, as **stand-ins**: the project's fix lets the action
   run on old data as long as the identity matches, while the stand-in also needs the value to
   be within the sink's time bound (0 ms by default), so it will almost never take the action.
   A checker verdict of "after accepted" on these cases therefore says that the stand-in is
   well-formed, not that v0.1 expresses the project's fix. This is reported with the results.
   For ZK-314, the project's fix skips the comparison when the recorded version is missing; the
   `after` keeps that, so its `Unknown` arm performs the update, as the project's code does.
3. **Monotonicity** (a smaller requested PVC size must be stale, because PVCs only grow):
   RMQ-653. v0.1 has nothing for this. The `after` is written as the project wrote it, with a
   comparison and a branch, and no `check`. If the checker rejects it, that is reported as a
   rejected fix, with this explanation.

## Markers

`faulty` is the statement the project's fix changed or guards; `use` is the statement that
acts on the stale value. In every case both are the wrong action (the delete or update),
because the fixes either change how the action's targets are selected or add a test just
before it. Where the fix changes the list selector (CO-402, CK-316, ZK-312), the selector has
no statement of its own in the model, and the action it feeds is marked.

## Known limits of the model for these cases (relevant to M5)

* The simulator records, at each read, the source's *current* version. It cannot serve a
  version that is already superseded, the way a lagging API server does; it can only publish
  newer versions after a read. With no time passing between read and action, the simulator is
  therefore unlikely to reproduce these bugs, and M5 is expected to be low.
* The default time bound of 0 ms makes the 10× sensitivity run (M6) identical to the main run
  for every sink. M6 is still computed, as registered, and this is noted with the results.
