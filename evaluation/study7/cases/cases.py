"""Study 7: the 8 qualifying cases (SCREENING.md), each as `before` (the buggy logic, read from the
parent of the fix) and `after` (the project's fix), or `after=None` where the fix is not
expressible.

Written on 31 December 2026, after candidates.csv and SCREENING.md were committed (f1d17d4) and
before any checker or simulator was run on any case. Frozen in CASES.sha256. Choices are in
CONVERSION.md.

Forms (METHOD 5.2, as study 6):
  v0.1  `before`, `after`            (contains the time rule: the measure Q1 is about this form)
  v0.3  `before_v03`, `after_v03`    (the v0.1 program unless a documented refusal is relied on)
  v0.2  `before_v02`, `after_v02`    (the v0.1 program; kept so the scoring script runs)

Q2 labels (METHOD 2), written here before any checker runs: `fix_class` E1/E2/E3 and
`check_pattern` CW/NC/OT. For the Q1 sensitivity (METHOD 2): `conversion_wait` is True where a wait
between a check and a use was written by a conversion choice rather than read from a wait in the
code; `same_code_as` names another case with the same buggy code.

Case ids: "S7-<order>" (the order in matches.csv).
"""
from rf.ir import Program, Fn, Source, Sink, Cell

GH = "https://github.com/"
FAIL = [("fail", "x")]
CASES = []
SAME_V02 = "same program as v0.1 (study 7 scores v0.1 and v0.3; CONVERSION.md C1)"
SAME_V03 = "same program as v0.1 (no documented refusal is relied on)"

CELL_WALL = Cell(frozenset({"Expired", "Unknown", "Future"}))
CELL_MONO = Cell(frozenset({"Expired", "Unknown"}))
HOUR = 3_600_000


def P(name, sources, sinks, cells, main):
    p = Program(name, sources, sinks, cells)
    p.fns["main"] = Fn("main", body=main)
    return p


def case(**kw):
    kw.setdefault("part", "C")
    kw.setdefault("after_status", "written")
    kw.setdefault("conversion_wait", False)
    kw.setdefault("same_code_as", None)
    kw.setdefault("before_v02", kw["before"]); kw.setdefault("after_v02", kw["after"])
    kw.setdefault("v02_form", SAME_V02)
    kw.setdefault("after_status_v02", kw["after_status"])
    kw.setdefault("faulty_v02", kw["faulty"]); kw.setdefault("use_v02", kw["use"])
    kw.setdefault("before_v03", kw["before"]); kw.setdefault("after_v03", kw["after"])
    kw.setdefault("v03_form", SAME_V03)
    kw.setdefault("after_status_v03", kw["after_status"])
    kw.setdefault("faulty_v03", kw["faulty"]); kw.setdefault("use_v03", kw["use"])
    CASES.append(kw)


# ---------------------------------------------------------------------------
# #16 googleapis/google-cloud-go 726bdb37: ID tokens cached for one hour from receipt
# ---------------------------------------------------------------------------
# auth/credentials/idtoken/compute.go and auth/credentials/internal/impersonate/idtoken.go (parent):
#   the ID token from the metadata server or IAM generateIdToken got Expiry = time.Now() + 1 h,
#   ignoring its exp claim (exp = iat + 3600, set by the issuer, so earlier than receipt + 1 h).
# auth/auth.go cachedTokenProvider (parent, default non-blocking mode): tokenState is fresh or
#   stale while now < Expiry, and the cached token is returned in both; past Expiry, a blocking
#   refresh. The token is then sent with an API request; the receiver checks exp (issue #20839).
# fix: Expiry = the exp claim.
# Bounds: ID tokens last 3600 s (exp = iat + 3600, issue #20839).
src = {"id_token_issuer": Source(clock="wall@issuer", skew_ms=0, max_ms=None)}
snk = {"api_request": Sink(require_ms=HOUR, max_ms=None)}
cells = {"token_cache": CELL_WALL}
case(id="S7-16", order=16, project="googleapis/google-cloud-go",
     commit=GH + "googleapis/google-cloud-go/commit/726bdb3778",
     title="ID tokens cached for one hour from receipt instead of until their exp",
     technique="other: use the issuer's expiry", fix_class="E3", check_pattern="OT",
     bound_note="ID token lifetime 3600 s (exp = iat + 3600)",
     before=P("S7-16", src, snk, cells, [
         ("read", "t", "id_token_issuer"),
         ("stamp_now", "t1", "t"),                                   # Expiry from local receipt
         ("store", "token_cache", "t1"), ("await", None),           # until the next request
         ("load", "c", "token_cache"),
         ("check", "c", HOUR, {"fresh": [("await", None),            # the request in flight
                                         ("sink", "api_request", "c")],
                               "_": []})]),                          # blocking refresh: not modelled
     after=P("S7-16", src, snk, cells, [
         ("read", "t", "id_token_issuer"),
         ("store", "token_cache", "t"), ("await", None),
         ("load", "c", "token_cache"),
         ("check", "c", HOUR, {"fresh": [("await", None), ("sink", "api_request", "c")],
                               "_": []})]),
     faulty=("main", "stamp_now", "t1"), use=("main", "sink", ("api_request", "c")),
     note="dating the token at receipt instead of by its exp is the model's stamp_now pattern "
          "(as study 6's A#179 and B#114). Both forms keep the default non-blocking path, which "
          "returns a token until its expiry and sends it with a request of unbounded length; that "
          "path is #18's subject and is not changed by this fix")

# ---------------------------------------------------------------------------
# #18 googleapis/google-cloud-go 39f0ea51: DisableAsyncRefresh dropped, token expires in flight
# ---------------------------------------------------------------------------
# auth/credentials/filetypes.go, externalaccount, externalaccountuser, transport.go (parent): the
#   DisableAsyncRefresh and EarlyTokenRefresh options were dropped on several credential paths, so
#   those credentials always used the non-blocking cache: a token within the early-refresh window
#   (225 s by default) was returned as is while a background refresh ran, and with sparse traffic
#   it expired in flight (401).
# fix: the options reach every cache, so a user who disabled async refresh gets the blocking cache,
#   which refreshes before returning a token inside the early window (tokenBlocking checks
#   isValidWithEarlyExpiry(expireEarly)).
# Bounds: access tokens last 3600 s (expires_in, counted from receipt); expireEarly default 225 s.
src = {"token_endpoint": Source(clock="mono", max_ms=None)}           # expires_in counts from receipt
snk = {"api_request": Sink(require_ms=HOUR, max_ms=None)}
cells = {"token_cache": CELL_MONO}
EARLY = 225_000
case(id="S7-18", order=18, project="googleapis/google-cloud-go",
     commit=GH + "googleapis/google-cloud-go/commit/39f0ea51dc",
     title="a token inside the early-refresh window is returned and expires in flight",
     technique="check tightened (refresh before expiry)", fix_class="E1", check_pattern="CW",
     bound_note="access token lifetime 3600 s; early refresh 225 s (defaults)",
     before=P("S7-18", src, snk, cells, [
         ("read", "t", "token_endpoint"),
         ("store", "token_cache", "t"), ("await", None),
         ("load", "c", "token_cache"),
         ("check", "c", HOUR, {"fresh": [("await", None),            # the request in flight
                                         ("sink", "api_request", "c")],
                               "_": []})]),                          # past expiry: blocking refresh
     after=P("S7-18", src, snk, cells, [
         ("read", "t", "token_endpoint"),
         ("store", "token_cache", "t"), ("await", None),
         ("load", "c", "token_cache"),
         ("check", "c", HOUR - EARLY, {"fresh": [("await", None), ("sink", "api_request", "c")],
                                       "_": []})]),                  # refresh: not modelled
     faulty=("main", "check", "c"), use=("main", "sink", ("api_request", "c")),
     note="the path modelled is the one the user asked for (async refresh disabled). The request's "
          "length is not bounded by the library (await None), so the fix's 225 s margin is written "
          "as found")

# ---------------------------------------------------------------------------
# #32 spiffe/go-spiffe 572d1631: resumed TLS sessions skip peer verification
# ---------------------------------------------------------------------------
# spiffetls/tlsconfig/config.go (parent): peer X.509-SVIDs were verified only in
#   VerifyPeerCertificate, which Go does not call on resumed sessions, so a peer was accepted on
#   resumption without checking that its certificate (kept in the session ticket) was still valid.
# fix: VerifyConnection re-verifies resumed sessions; servers decline resuming a session whose
#   stored client chain no longer verifies, falling back to a full handshake.
# Bounds: the certificate's NotAfter is per certificate (data): default 0 (CONVERSION.md C2).
src = {"peer": Source(clock="wall@issuer", skew_ms=0, max_ms=None)}
snk = {"accept_peer": Sink(require_ms=0, max_ms=None)}
cells = {"session_ticket": CELL_WALL}
FULL = [("read", "p2", "peer"),
        ("check", "p2", 0, {"fresh": [("sink", "accept_peer", "p2")], "_": FAIL})]
case(id="S7-32", order=32, project="spiffe/go-spiffe",
     commit=GH + "spiffe/go-spiffe/commit/572d1631a8",
     title="resumed TLS sessions accept a peer whose certificate expired since the handshake",
     technique="re-check after the wait", fix_class="E1", check_pattern="CW",
     bound_note="certificate NotAfter per certificate: default 0",
     before=P("S7-32", src, snk, cells, [
         ("read", "p", "peer"),                                      # full handshake
         ("check", "p", 0, {"fresh": [("sink", "accept_peer", "p"),
                                      ("store", "session_ticket", "p"),
                                      ("await", None),               # until the client reconnects
                                      ("load", "q", "session_ticket"),
                                      ("sink", "accept_peer", "q")],  # resumed: not verified
                            "_": FAIL})]),
     after=P("S7-32", src, snk, cells, [
         ("read", "p", "peer"),
         ("check", "p", 0, {"fresh": [("sink", "accept_peer", "p"),
                                      ("store", "session_ticket", "p"),
                                      ("await", None),
                                      ("load", "q", "session_ticket"),
                                      ("check", "q", 0, {"fresh": [("sink", "accept_peer", "q")],
                                                         "_": FULL})],  # decline: full handshake
                            "_": FAIL})]),
     faulty=("main", "sink", ("accept_peer", "q")), use=("main", "sink", ("accept_peer", "q")),
     note="the session ticket is a cell (CONVERSION.md C6). Rotation or revocation of trust, the "
          "other reasons the fix lists, are events and are not modelled (METHOD 5.4)")

# ---------------------------------------------------------------------------
# #70 cert-manager/cert-manager db5b254e: webhook renewal timer stops during system suspend
# ---------------------------------------------------------------------------
# pkg/server/tls/dynamic_source.go (parent): the serving certificate (LeafDuration 7 days by
#   default, renewed at 2/3 of its lifetime) is cached and returned by GetCertificate on every
#   handshake without a check. Renewal is triggered by time.NewTimer(time.Until(renewMoment)), which
#   runs on the monotonic clock; during system suspend it does not advance, so after resume the
#   certificate is kept past its renewal moment (and can reach NotAfter).
# fix: a ticker also compares time.Now() with the wall-clock renewal moment.
# Bound: LeafDuration default 7 days (pkg/server/tls/authority).
src = {"authority": Source(clock="wall", skew_ms=0, max_ms=None)}
snk = {"tls_serve": Sink(require_ms=7 * 24 * HOUR, max_ms=None)}
cells = {"serving_cert": CELL_WALL}
case(id="S7-70", order=70, project="cert-manager/cert-manager",
     commit=GH + "cert-manager/cert-manager/commit/db5b254e09",
     title="webhook serving certificate kept past its renewal after system suspend",
     technique="other: renewal timer on the wall clock", fix_class="E3", check_pattern="OT",
     bound_note="LeafDuration default 7 days",
     before=P("S7-70", src, snk, cells, [
         ("read", "c", "authority"), ("store", "serving_cert", "c"),
         ("await", None),                                            # renewal pending (timer)
         ("load", "s", "serving_cert"), ("sink", "tls_serve", "s")]),
     after=None,
     after_status="not expressible: the fix changes the clock the renewal timer follows "
                  "(monotonic, which stops during suspend, to wall); the model's waits advance "
                  "every clock together and it has no timers (CONVERSION.md C7)",
     faulty=("main", "sink", ("tls_serve", "s")), use=("main", "sink", ("tls_serve", "s")),
     note="serving does not check the certificate in either version; only the renewal timing "
          "changes")

# ---------------------------------------------------------------------------
# #83 external-secrets/external-secrets 2053df7b: cached Vault token expires after the check
# ---------------------------------------------------------------------------
# pkg/provider/vault/auth.go setAuth and checkToken (parent): with the token cache enabled, a cached
#   client's token was checked with LookupSelf (an expired token fails the lookup), then the secret
#   was read with it; the token could expire between the check and the read (stated TOCTOU).
# fix: a token with ttl < 60 s is treated as expired (a new one is obtained).
# Bounds: Vault's default token TTL 768 h (default_lease_ttl) when the role sets none; each request
#   is bounded by the Vault API client's per-request timeout, 60 s (vault/api DefaultConfig,
#   which pkg/provider/vault/client.go uses).
L = 768 * HOUR
src = {"vault_login": Source(clock="wall@vault", skew_ms=0, max_ms=60_000)}
snk = {"vault_read": Sink(require_ms=L, max_ms=None)}
cells = {"client_cache": CELL_WALL}
case(id="S7-83", order=83, project="external-secrets/external-secrets",
     commit=GH + "external-secrets/external-secrets/commit/2053df7b7c",
     title="a cached Vault token checked as valid expires before the read",
     technique="check tightened (margin before expiry)", fix_class="E1", check_pattern="CW",
     bound_note="Vault default token TTL 768 h; vault/api request timeout 60 s",
     before=P("S7-83", src, snk, cells, [
         ("read", "t", "vault_login"), ("store", "client_cache", "t"),
         ("await", None),                                            # next reconcile
         ("load", "c", "client_cache"),
         ("check", "c", L, {"fresh": [("sleep", 60_000),              # the read request
                                      ("sink", "vault_read", "c")],
                            "_": []})]),                             # new login: not modelled
     after=P("S7-83", src, snk, cells, [
         ("read", "t", "vault_login"), ("store", "client_cache", "t"),
         ("await", None),
         ("load", "c", "client_cache"),
         ("check", "c", L - 60_000, {"fresh": [("sleep", 60_000), ("sink", "vault_read", "c")],
                                     "_": []})]),
     faulty=("main", "check", "c"), use=("main", "sink", ("vault_read", "c")),
     note="LookupSelf is the check (a token that has expired fails it). The time between the check "
          "and the read is the read request, bounded by the client's 60 s timeout")

# ---------------------------------------------------------------------------
# #86 cert-manager/cert-manager ba492354: an already expired certificate is stored
# ---------------------------------------------------------------------------
# pkg/controller/certificates/issuing/issuing_controller.go (parent): the certificate returned by
#   the issuer was stored in the Secret without checking NotAfter.
# fix: fail the issuance (with backoff) if now is after NotAfter.
# Bound: NotAfter is per certificate: default 0 (CONVERSION.md C2).
src = {"issuer": Source(clock="wall@issuer", skew_ms=0, max_ms=None)}
snk = {"store_certificate": Sink(require_ms=0, max_ms=None)}
case(id="S7-86", order=86, project="cert-manager/cert-manager",
     commit=GH + "cert-manager/cert-manager/commit/ba49235415",
     title="an already expired certificate from the issuer is stored",
     technique="check added", fix_class="E1", check_pattern="NC",
     bound_note="certificate NotAfter per certificate: default 0",
     before=P("S7-86", src, snk, {}, [("read", "c", "issuer"), ("sink", "store_certificate", "c")]),
     after=P("S7-86", src, snk, {}, [
         ("read", "c", "issuer"),
         ("check", "c", 0, {"fresh": [("sink", "store_certificate", "c")], "_": FAIL})]),
     faulty=("main", "sink", ("store_certificate", "c")),
     use=("main", "sink", ("store_certificate", "c")),
     note="the never-checked shape, as study 6's nc_case")

# ---------------------------------------------------------------------------
# #96 external-secrets/external-secrets 0c76b1ff: refresh time stamped after a slow fetch
# ---------------------------------------------------------------------------
# pkg/controllers/externalsecret/externalsecret_controller.go Reconcile (parent): after a sync,
#   Status.RefreshTime = time.Now(), taken after the provider call; shouldRefresh compares
#   RefreshTime + refreshInterval with now, and a skipped refresh requeues a full interval. With a
#   slow provider, the next check could fall just inside the interval, skip, and requeue a full
#   interval again, so the synced secret could become up to two intervals old (issue #2812).
# fix: RefreshTime is the reconcile's start time, and a skip requeues for the remaining time.
# Bound: refreshInterval default 1 h (CRD default).
src = {"provider": Source(clock="mono", max_ms=None)}
snk = {"keep_secret": Sink(require_ms=HOUR, max_ms=None)}
cells = {"synced_secret": CELL_WALL}
case(id="S7-96", order=96, project="external-secrets/external-secrets",
     commit=GH + "external-secrets/external-secrets/commit/0c76b1ffd3",
     title="refresh time stamped after a slow fetch lets the synced secret overrun its interval",
     technique="other: stamp the observation time", fix_class="E3", check_pattern="OT",
     bound_note="refreshInterval default 1 h",
     before=P("S7-96", src, snk, cells, [
         ("read", "v", "provider"),                                  # slow provider call
         ("stamp_now", "v1", "v"),                                   # RefreshTime after the fetch
         ("store", "synced_secret", "v1"), ("await", None),          # requeue
         ("load", "x", "synced_secret"),
         ("check", "x", HOUR, {"fresh": [("sink", "keep_secret", "x")],      # skip refresh
                               "_": [("read", "w", "provider"),
                                     ("store", "synced_secret", "w")]})]),
     after=P("S7-96", src, snk, cells, [
         ("read", "v", "provider"),
         ("store", "synced_secret", "v"), ("await", None),
         ("load", "x", "synced_secret"),
         ("check", "x", HOUR, {"fresh": [("sink", "keep_secret", "x")],
                               "_": [("read", "w", "provider"),
                                     ("store", "synced_secret", "w")]})]),
     faulty=("main", "stamp_now", "v1"), use=("main", "sink", ("keep_secret", "x")),
     note="the decision to skip the refresh keeps the synced secret in use: the sink. Dating it "
          "after the fetch is the stamp_now pattern; the requeue change is scheduling and is not "
          "modelled")

# ---------------------------------------------------------------------------
# #100 external-secrets/external-secrets a0172554: no refresh after the refresh interval
# ---------------------------------------------------------------------------
# pkg/controllers/externalsecret/externalsecret_controller.go Reconcile (parent): after a
#   successful sync it returned ctrl.Result{} with no RequeueAfter, so an ExternalSecret was not
#   synced again when its refresh interval passed; the Kubernetes Secret kept the old value.
# fix: requeue after the refresh interval.
# Bound: refreshInterval default 1 h.
src = {"provider": Source(clock="mono", max_ms=None)}
snk = {"secret_in_use": Sink(require_ms=HOUR, max_ms=None)}
cells = {"kubernetes_secret": CELL_MONO}
case(id="S7-100", order=100, project="external-secrets/external-secrets",
     commit=GH + "external-secrets/external-secrets/commit/a017255464",
     title="the synced secret is never refreshed after its interval",
     technique="other: periodic refresh", fix_class="E1", check_pattern="NC",
     bound_note="refreshInterval default 1 h",
     before=P("S7-100", src, snk, cells, [
         ("read", "v", "provider"), ("store", "kubernetes_secret", "v"),
         ("await", None),                                            # time passes; no requeue
         ("load", "x", "kubernetes_secret"), ("sink", "secret_in_use", "x")]),
     after=None,
     after_status="not expressible: the fix bounds the stored secret's age by rewriting it on a "
                  "schedule; the model has no periodic writer that bounds a cell's age "
                  "(CONVERSION.md C8)",
     faulty=("main", "sink", ("secret_in_use", "x")), use=("main", "sink", ("secret_in_use", "x")),
     note="the use is by the Secret's consumers, written as the sink the refresh interval promises "
          "(CONVERSION.md C8)")


def _fill_hashes():
    """Replace short commit references by the full hashes from candidates.csv."""
    import csv, os
    here = os.path.dirname(os.path.abspath(__file__))
    rows = {int(r["order"]): r for r in csv.DictReader(open(os.path.join(here, "..", "candidates.csv")))}
    for c in CASES:
        r = rows[c["order"]]
        assert r["decision"] == "qualifies", c["id"]
        c["commit"] = GH + r["repository"] + "/commit/" + r["commit"]
        c["source_id"] = r["commit"]
        c["blind_sample"] = bool(r["blind_sample"])


_fill_hashes()
