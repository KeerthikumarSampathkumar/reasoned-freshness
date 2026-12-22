# Study 5: how the 23 cases were converted

22 December 2026. Written with `cases.py` after the screening was committed (commit `c01af22`) and
before any checker or the simulator was run on any case. The rules are METHOD section 5.2: study
4's conversion (`evaluation/study4/cases/CONVERSION.md`, including its choices C1, C2, C4 and C5)
for the v0.1 and v0.2 forms, and DESIGN-v0.3 section 10 for the v0.3 forms. This file lists how
they were applied and every choice the rules leave open. Every case was read from the parent of its
fix commit and the fix diff in the clones recorded in `SOURCES.md` (and study 4's for S1).

## Common choices (all forms)

As study 4, unchanged:
- **Outside values** are `read`s. Caches, informers, listers, event streams, and values another
  process sent (a fetch request, a status record, a push context, auth data):
  `versioned=True, may_lack_ts=True` (study-2 default). Direct calls (an API GET, remote storage,
  a bookie read, the topology server): clock `mono`, `max_ms` = the code's timeout or `None`.
  In-process state read under a lock or owned by the code: clock `mono`, `max_ms=0`.
- **Actions** are `sink`s with bound **0 ms** where the project gives none ("default 0").
  Bounds from the project: Vitess `srv_topo_cache_ttl` and `srv_topo_cache_refresh` flag
  defaults (1 s each) and the #421 fix's own stale bound, TTL + 2 × refresh = 3 s; the one-hour
  service-account token lifetime stated in #480's commit message.
- **Waits:** an unbounded gap (a round trip, a queue, time passing, a leadership change, the next
  periodic run) is `await None`; a periodic run is `loop`.
- **Paths that end** (throw, return an error, wait for a refresh) are `fail`.
- **"Re-read before acting" and "recompute on change" fixes** are written as the new `read`
  followed by a `check` at the action's bound whose non-fresh arms end the path, the stand-in used
  in studies 1 to 4: #8, #18, #209, #217, #238, #239, #356.
- **Tests on staleness that the fix adds** (a generation, epoch or sequence comparison, "is this
  generation observed", "is this identity in the push's SAN list") are a `check` whose
  `Superseded` arm does what the code does: #17, #24, #125, #211, #216, #218, #221. Each case's
  `note` says so.
- **Every input an action relies on is written down**, as its value or a branch condition above
  it.
- **Nothing in `before` is fixed or tidied, and nothing the fix leaves unchanged is improved:**
  #209 keeps the cache-hit path unchecked; #24, #211 and #216 apply records the fix does not
  detect as stale (Expired / Unknown arms act as before); #520 and #525 keep the action reachable
  on the path where the fix cleared the value (see C10).

## Part T

| Case | Model | Fix |
|---|---|---|
| #125 Kafka | generation read, request sent, `await` (round trip), on an error response reset the generation read before | `check` (generationUnchanged) before the reset; Superseded: no reset |
| #221 Istio | push context read, request queued (`await`), merged and pushed with that context | `check`; Superseded: the newer request's context (a new read) |
| #356 Pulsar | client auth data read, stored in ProxyClientCnx, `await`, loaded for a new broker connection | read the connection's current auth data + `check` |
| #421 Vitess | topo value read, cached, `await`, loaded; stale-OK callers served without a bound | stale-OK callers: `check` at 3 s; others at 1 s, as before |
| #422 Vitess | as #421 with caching disabled (TTL 0): stale-OK callers served without a bound | `check` at 0 for all callers |
| #480 Istio | token read once, written to the kubeconfig, loop: `await`, the plugin loads it and calls the API | **not expressible** (C8) |
| #520 Temporal | StartedClock stored; attempt ends, back-off (`await`); cancel dispatched if StartedClock is set | the field is cleared when the attempt ends (C10) |
| #525 Pulsar | load data stored; loop: choose bundle, split (may time out after succeeding), remove only if the call returned | remove before the split; the next report re-adds it (C10) |

## Part V

| Case | v0.1 after | v0.2 / v0.3 form |
|---|---|---|
| #8 Kubernetes vSphere | lister, then API GET + check, before answering not found | same program (C1) |
| #12 Kubernetes DeltaFIFO | take the queued (newer) object, else the indexer's; no check | same program (C1) |
| #31 Kubernetes DRA | read through the mutation cache; no check | same program (C1, C9) |
| #17 Kafka | check, newer broker epoch = Superseded → throw | **v0.2 objects**: broker epoch as the follower's incarnation, `Inc`; the fix compares the two views' epochs |
| #18 Kafka | re-read remote storage + check | same program |
| #24 Kafka | check, older generation = Superseded → ignore | same program (C4 as study 4: no witness on the target) |
| #206 Argo CD | **not expressible** (conditional write) | same program (C9) |
| #209 Argo CD | receive the CMP result + check | same program |
| #211 Argo CD | check, older observedGeneration = Superseded → Progressing | same program |
| #216 Istio | check, older generation = Superseded → keep previous | same program |
| #217 Istio | re-read node labels + check on change | same program |
| #218 Istio | check, unknown identity = Superseded → skip cluster | same program |
| #237 Pulsar | **not expressible** (conditional write) | same program (C9) |
| #238 Pulsar | closed handle: final LAC (timeless); else bookie read + check | same program |
| #239 Pulsar | re-read with refresh + check before rejecting | same program |

v0.3 forms: the v0.2 form in every case except **#125** (C7).

## Choices the registered rules leave open

- **C1 (as study 4). When a case gets a v0.2 object form.** Only where a registered requirement
  kind (Inc, NoRollback with a witness, Mono) fits and the project supplies the identity or
  version. Kubernetes section-10 rules cover deletes, updates whose content comes from an owner's
  spec, and monotone fields. **None of the three Kubernetes cases has such a write:** #8 answers
  "not found" to a caller, #12 delivers a notification, #31 updates a claim with the
  controller's own allocation decision (not an owner's spec). Of the other projects only #17
  fits (Kafka broker epochs are incarnations of a broker; Inc). **Consequence: v0.2's own
  constructs apply to 1 of the 23 cases;** on the other 22 the v0.2 form is the v0.1 program.
  Study 4 had 5 of 18.
- **C4 (as study 4).** #24 compares generations of two status records; `check_version` needs a
  witness field on the target that the project does not have, so no v0.2 construct applies.
- **C5 (as study 4). Scope.** Each case models the action the fix concerns: #8 models only the
  not-found answer (the found path is unchanged); #17 models the fetch-state update the fix
  guards, not the ISR expansion after it; #356 leaves out the refresh task that keeps the
  connection's data current.
- **C7. When v0.3's `sink_try` / `act_try` is used.** Only where the code's behaviour after a
  receiver's refusal is part of the case and the refusal is documented. **#125:** the group
  coordinator refuses a request from another generation with `ILLEGAL_GENERATION` /
  `UNKNOWN_MEMBER_ID`, documented in the Kafka protocol's error codes
  (https://kafka.apache.org/protocol#protocol_error_codes); the response handler is the
  `Rejected` arm. `server_checks` is empty: the coordinator's check does not make the client's
  reset of its own generation safe, so nothing is discharged. Considered and not used:
  #31 (the claim update's conflict on a resourceVersion mismatch exists in both versions and the
  fix does not concern what happens after it), #356 (the broker's rejection of expired auth data
  is the symptom; the fix does not act on it), #206 (C9).
- **C8. #480 not expressible.** The fix bounds the token's age by re-reading the token file every
  minute and rewriting the kubeconfig; the action is taken later, by another program (the CNI
  plugin), from that file, and whether the token is still valid then depends on the kubelet's
  rotation schedule, outside the program. Neither version checks anything before the action, and
  writing a check would add one the code does not have.
- **C9. Conditional writes (#206, #237) are not expressible in any form.** v0.1 has no
  precondition. v0.2's `pre ver` discharges only registered requirements, and neither write fits
  one: #206 patches the controller's computed operation state (not an owner's spec), #237 writes
  namespace policies (not Kubernetes; no witness). So their v0.2 and v0.3 forms are the v0.1
  program, and the fixes are reported as not expressible. #206's fix also has the shape "act,
  observe the refusal, refresh, retry" (a JSON-patch `test` refused by the server, then a re-GET
  and a new patch); its refusal tests a field's value, which neither v0.3 server check (`age`,
  `inc`) covers. Study 4 wrote a create-only write as `pre ver` with Inc (its C3, which favoured
  v0.2); no study-5 case is a create.
- **C10. Clearing or removing a stored value (#520, #525).** The model does not track values,
  so a cleared field is written as storing a timeless constant, and the action stays reachable on
  that path although the real code does not take it (StartedClock == nil; the removed bundle is not
  chosen). This leaves the fix's effect only partly visible to the checkers; it is stated in each
  case's `note`.
- **C11. Two cases from one place (#421, #422).** Vitess changed the same line twice (#422 first,
  then #421 on top of it). Each is converted from its own parent; #422 under the configuration it
  concerns (cache TTL 0), #421 under the flag defaults.

## Markers

`faulty` and `use` (and `faulty_v02`, `use_v02`, `faulty_v03`, `use_v03`) are listed with each case
in `cases.py`, as in study 4.

## Blind sample

Cases **#17, #125, #238, #239, #356** are set aside for independent conversion by someone blind to
the verdicts (SCREENING.md). They are converted here too, as in study 4, so the two conversions can
be compared.

## Known weaknesses of this conversion

- Many fixes here are "re-read" or "manual staleness test" fixes; the stand-ins (read + check,
  Superseded arm) make them acceptable to v0.1 by construction, as in studies 1 to 4. This is the
  largest single source of optimism in the scores.
- v0.2 and v0.3 constructs are used on 2 of 23 cases (#17, #125), so study 5 tests v0.3's new
  rules mostly through programs that do not need them. This was not expected when METHOD was
  registered (it expected N-M1 between 1 and 4) and is reported here before scoring.

## Acknowledgements

Converted with the help of Claude (Anthropic), an AI assistant, under the author's direction. The
author directs the work and reviews the results.
