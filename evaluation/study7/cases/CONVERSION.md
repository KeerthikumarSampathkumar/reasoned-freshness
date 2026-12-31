# Study 7: how the 8 cases were converted

31 December 2026. Written with `cases.py` after the screening was committed (commit `f1d17d4`) and
before any checker or simulator was run on any case. The rules are METHOD section 5.2 (study 6's
rules: bounds from the project, waits where the code waits). This file lists every choice the rules
leave open, **especially those that can decide Q1** (whether the time rule is needed), so they can be
checked before the scores are read.

## What was read for each case

- **#16** google-cloud-go: the fix diff (compute and IAM ID-token providers, JWT claims), its tests,
  linked issue #20839, and `cachedTokenProvider` in `auth/auth.go` at the parent.
- **#18** google-cloud-go: the commit message (in full) and the `auth/auth.go` part of the diff;
  `cachedTokenProvider` at #16's parent (the same code).
- **#32** go-spiffe: the diff of `spiffetls/tlsconfig/config.go` (peer verification and sessions).
- **#70** cert-manager: the fix diff and `pkg/server/tls/dynamic_source.go` and the authority's
  defaults at the parent.
- **#83** external-secrets: the fix diff, `setAuth` and `checkToken` at the parent, the client
  configuration (`vault.DefaultConfig()`), and the Vault API client's `DefaultConfig` (v1.14.0).
- **#86** cert-manager: the fix diff.
- **#96** external-secrets: the fix diff, `Reconcile` and `shouldRefresh` at the parent, the CRD
  default of `refreshInterval`.
- **#100** external-secrets: the fix diff and `Reconcile` at the parent.

## Common choices (as study 6)

- **Sources.** A credential carrying its issuer's time (an ID token's `exp`, a certificate's
  `NotAfter`, a Vault token's expire time): `wall@<issuer>`, `skew_ms=0`. A value whose lifetime is
  counted from receipt (OAuth `expires_in`) or that carries no time (a secret value): `mono`.
  A certificate made in the same process: `wall`. A call with a stated timeout has that `max_ms`;
  otherwise `None`.
- **Cells.** Long-lived storage (a token cache, a client cache, a TLS session ticket, the serving
  certificate, the synced Kubernetes Secret) is a `Cell`, declared with every reason a stored value
  can have: `{Expired, Unknown}`, plus `Future` when the stored value carries a wall-clock time.
- **Nothing in `before` is fixed or tidied.** Paths the fix leaves unchanged are kept.

## Choices that matter for Q1

- **C1. v0.2 forms are the v0.1 programs.** METHOD scores v0.1 (Q1) and v0.3.
- **C2. Default 0 for per-item bounds** (#32 and #86: a certificate's `NotAfter`). A check and a
  sink then use the same bound.
- **C3. Bounds taken from a dependency or a documented default, not from the project's own code**
  (#83): Vault's default token TTL, 768 h, applies when the role sets none; each request is bounded
  by the Vault API client's per-request timeout, 60 s, which the project uses through
  `vault.DefaultConfig()`. **This decides whether v0.1 accepts #83's fix:** its margin (60 s) equals
  the request bound. Other bounds: Google ID and access tokens 3600 s (#16, #18; issue #20839 and
  `expires_in`), early refresh 225 s (#18, the library default), `LeafDuration` 7 days (#70),
  `refreshInterval` 1 h (#96, #100; CRD default).
- **C4. Waits.** Every wait between a check and a use is read from the code; none was added by
  conversion, so the Q1 sensitivity "without cases whose wait is a conversion choice" (METHOD 2)
  removes no case (`conversion_wait` is False for all eight). The waits are: the time until the next
  request or reconcile (`await None`), an API request in flight with no library bound (`await None`,
  #16 and #18), the Vault read bounded by the client timeout (`sleep 60000`, #83), and the time until
  a TLS client reconnects (`await None`, #32).
- **C5. `stamp_now` for re-dated values** (#16: ID-token expiry counted from receipt instead of the
  issuer's `exp`; #96: the refresh time taken after a slow fetch). As study 6's A#179 and B#114. The
  checkers' rule 4 flags `stamp_now` whether or not the time rule is present, so these two cases may
  be caught without it.
- **C6. Cached values are cells** (#16, #18, #32, #83, #96, #70, #100). A `load` loses the freshness
  proof, so a use after a load needs a new check whether or not time has passed. Where the buggy code
  uses a loaded value without a check (#32, #70, #100), the storage rule may catch it without the time
  rule.
- **C7. #70's fix is not expressible.** It changes the clock that the renewal timer follows (from
  monotonic, which stops during system suspend, to wall). The model's waits advance every clock
  together, and it has no timers. The buggy version is written as the serving path: the cached
  certificate is used without a check while renewal is pending.
- **C8. #100: the use is by the Secret's consumers, and the fix is not expressible.** The controller
  writes a fresh value on every sync; what went wrong is that no sync came after the refresh
  interval. The use is written as a sink on the Kubernetes Secret that requires the refresh interval,
  which is what the project's `refreshInterval` promises. The fix bounds the stored secret's age by
  rewriting it on a schedule; the model has no periodic writer that bounds a cell's age.
- **C9. Refresh and re-login paths are not modelled** (#16, #18, #83: the `_` arm is empty), under
  conversion rule 11 (model the action the fix concerns). The fixes concern the cached path.
- **C10. #18 models the path the user asked for.** The bug is that options were dropped, so the
  non-blocking cache ran; `before` is that cache (a token is returned until its expiry), `after` is
  the blocking cache the user configured (a token inside the early window is refreshed first).
- **C11. #32 models expiry only.** The fix also re-verifies trust that was rotated or revoked since
  the handshake; those are events (METHOD 5.4) and are not modelled.
- **C12. No v0.3 try form.** No fix relies on a receiver's documented refusal, so every v0.3 form is
  the v0.1 program.

## Q2 labels (final, as written in `cases.py`)

| Case | Fix class | Check pattern |
|---|---|---|
| #16 | E3 | OT |
| #18 | E1 | CW |
| #32 | E1 | CW |
| #70 | E3 | OT |
| #83 | E1 | CW |
| #86 | E1 | NC |
| #96 | E3 | OT |
| #100 | E1 | NC |

Unchanged from the screening's provisional labels.

## Blind sample

#32, #83 and #86 (drawn in SCREENING.md) are added to the helpers' pack in `evaluation/blind/` as
cases 18 to 20, with this study's rules (INSTRUCTIONS rule 12 applies to them).
