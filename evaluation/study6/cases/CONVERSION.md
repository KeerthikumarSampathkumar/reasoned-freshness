# Study 6: how the 23 cases were converted

28 December 2026. Written with `cases.py` after the screening was committed (commit `3cf9839`) and
before any checker or simulator was run on any case. The rules are METHOD section 5.2: study 5's
common choices, with bounds taken from the project and waits written where the code waits. This
file lists every choice the rules leave open, **especially those that can decide Q1** (whether the
time rule is needed), so they can be checked before the scores are read.

## What was read for each case

- Part A, parent code and fix diff: A#4, A#10, A#70, A#135, A#137, A#148, A#149, A#179, A#380;
  fix diff only (the parent behaviour taken from the commit message): A#245, A#370.
- Part B: each advisory's text and the linked fix commit's message and diff (the parts that change
  behaviour); the parent code was not read beyond the diff's context.

## Common choices

- **Sources.** A direct call to another server: `mono`, `max_ms=None`. In-process state under a
  lock (a cache's own entries): `mono`, `versioned`, `max_ms=0`. A credential or token carrying its
  issue time: `wall@issuer`, `skew_ms=0`. A record stored with a wall-clock time (a mutation, a
  session, an invitation, an API key): `wall`, `skew_ms=0`.
- **Cells.** Long-lived storage (a cache, a zone, the hints store, a verifier cache) is a `Cell`,
  declared with every reason a stored value can have (study 5's error E2 was a missing reason):
  `{Expired, Unknown}`, plus `Future` when the stored value carries a wall-clock time.
- **Bounds.** From the project where it states one: CoreDNS cache max TTL 3600 s and serve_stale
  window 1 h; STS credential lifetime 1 h and CockroachDB's `cloudstorage.timeout` 10 min;
  Cassandra `gc_grace_seconds` 10 days; zitadel's 1 h maxAge (from the advisory); fast-jwt
  `cacheTTL` 600 s; nextjs-auth0 `absoluteDuration` 3 days; for A#245 the commit's own example
  (1 min vendor Expiry, 1 h access policy). **Where the bound is per-item data** (a token's `exp`,
  a zone's SOA expire, a response's `s-maxage`, a user-set expiry duration), **default 0**, marked
  in each case's `bound_note` (C2).
- **Waits.** A real wait or slow call with a project bound is `sleep` with that value (A#148,
  A#149: the 10 min storage timeout); an unbounded one is `await None` (a round trip, a loader
  call, time until the next request). See C3 for the one wait not present in the code.
- **Re-reads** are a new `read` followed by a `check` (as in studies 1 to 5). **Added validity
  tests** (an `Expired` flag, an exp/nbf check, "not expired" filters) are `check`s.
- **Nothing in `before` is fixed or tidied.** Paths the fix leaves unchanged are kept.

## Choices that matter for Q1

- **C1. v0.2 forms are the v0.1 programs.** METHOD scores v0.1 (Q1) and v0.3; v0.2 forms are kept
  only so study 5's scoring script runs unchanged.
- **C2. Default 0 for per-item bounds** (14 cases: A#10, A#135, A#137, A#370 and ten in part B). A check and a sink then use the same bound,
  so a fix that checks just before acting is accepted and one that checks before a wait is not.
  This favours neither outcome of Q1 by itself; it removes the project's real margin, which no
  case states as a constant.
- **C3. A#135 (Caffeine read reviving an ended entry): a wait that is not in the code.** The
  failure needs another thread's write to run between the read's clock sample and its CAS. The code
  has no wait there; it is a point where the thread can be preempted. It is written as
  `await None`, because without it the model cannot express the bug at all. **This choice can
  decide whether the time rule is needed in A#135**, so the results will report Q1 with and
  without A#135.
- **C4. A#4 (CoreDNS verify mode) is not an age violation.** The stale entry was served within its
  serve_stale window; what the fix adds is "verify upstream first", which has no counterpart in
  the model. It is kept as converted, and the checkers may miss its buggy version for that reason.
- **C5. v0.3 `sink_try` only in A#149's fix.** S3 refuses a request whose credentials have expired
  and says so (`ExpiredToken`, listed in the S3 API error-code reference); the fix relies on that
  refusal (it retries), so its v0.3 form uses `sink_try` with `server_checks={"age"}`. A#149's
  buggy version and A#148 do not rely on the refusal (the error ends the operation): plain sinks.
- **C6. Cached checks are cells (A#4, A#10, A#70, A#179, A#370, B#12).** A value kept in a cache
  and used later is loaded from a `Cell`, and the model's storage rule drops any proof on load. So
  in B#12 (a verification cached past the token's exp, labelled CW) the earlier check does not reach
  the later use at all: the later use needs its own check, whatever the time rule says. This follows
  the language's definition of a cell (`rf/ir.py`) and is the same choice studies 1 to 5 made; it
  means **a cached check-then-wait is caught by the storage rule, not the time rule**.
- **C7. Token validity as an age bound.** A token's or credential's window (issue to expiry) is
  modelled as an age bound from its issue time on the issuer's clock. A token without `iat`/`exp`
  (B#15) has no usable time: `may_lack_ts` (the Unknown reason).
- **C8. Wrong clock (A#70).** Ageing on the wall clock is a `wall` source; a backward clock step
  shows as the `Future` reason, and the buggy code's arithmetic treats it as fresh, written as a
  `Future` arm that serves.
- **C9. Re-dating (A#179, B#114)** is the model's `stamp_now` pattern, which the v0.1 checker
  rejects by its rule 4 whatever the time rule does.

## Q2 labels (final, before scoring)

Unchanged from SCREENING.md after reading each case: **E1 19, E2 3, E3 1; NC 11, CW 5, OT 7.** The
five CW cases are A#135, A#137, A#148, A#149 and B#12. Of these, C3 (A#135) and C6 (B#12) say in
advance why the time rule may or may not be what catches them.

## Blind sample

A#70, B#12, B#15, B#89 and B#103 (SCREENING.md) are converted here too, so that an independent
conversion can be compared with these.

## Acknowledgements

Converted with the help of Claude (Anthropic), an AI assistant, under the author's direction. The
author directs the work and reviews the results.
