"""Study 6: the 23 qualifying cases (SCREENING.md), each as `before` (the buggy logic, read from
the parent of the fix) and `after` (the project's fix), or `after=None` where the fix is not
expressible.

Written on 28 December 2026, after candidates.csv and SCREENING.md were committed (3cf9839) and
before any checker or simulator was run on any case. Frozen in CASES.sha256. Choices are in
CONVERSION.md.

Forms (METHOD 5.2):
  v0.1  `before`, `after`            (contains the time rule: the measure Q1 is about this form)
  v0.3  `before_v03`, `after_v03`    (the v0.1 program unless a documented refusal is relied on)
  v0.2  `before_v02`, `after_v02`    (the v0.1 program; kept so study 5's scoring script runs)

Q2 labels (METHOD 2), written here before any checker runs: `fix_class` E1/E2/E3 and
`check_pattern` CW/NC/OT.

Case ids: "S6-A<order>" for part A (commit histories), "S6-B<order>" for part B (advisories).
"""
from rf.ir import Program, Fn, Source, Sink, Cell
from rf.ir3 import Sink3

GH = "https://github.com/"
FAIL = [("fail", "x")]
CASES = []
SAME_V02 = "same program as v0.1 (study 6 scores v0.1 and v0.3; CONVERSION.md C1)"
SAME_V03 = "same program as v0.1 (no documented refusal is relied on)"

# Source kinds (CONVERSION.md "Common choices")
UPSTREAM = Source(clock="mono", max_ms=None)                    # a direct call to another server
INPROC = Source(clock="mono", versioned=True, max_ms=0)         # in-process state under a lock
TOKEN = Source(clock="wall@issuer", skew_ms=0, max_ms=0)        # a credential carrying its issue time
STORE = Source(clock="wall", skew_ms=0, max_ms=None)            # a record stored with a wall timestamp
CELL_WALL = Cell(frozenset({"Expired", "Unknown", "Future"}))
CELL_MONO = Cell(frozenset({"Expired", "Unknown"}))


def P(name, sources, sinks, cells, main):
    p = Program(name, sources, sinks, cells)
    p.fns["main"] = Fn("main", body=main)
    return p


def case(**kw):
    kw.setdefault("after_status", "written")
    kw.setdefault("before_v02", kw["before"]); kw.setdefault("after_v02", kw["after"])
    kw.setdefault("v02_form", SAME_V02)
    kw.setdefault("after_status_v02", kw["after_status"])
    kw.setdefault("faulty_v02", kw["faulty"]); kw.setdefault("use_v02", kw["use"])
    kw.setdefault("before_v03", kw["before"]); kw.setdefault("after_v03", kw["after"])
    kw.setdefault("v03_form", SAME_V03)
    kw.setdefault("after_status_v03", kw["after_status"])
    kw.setdefault("faulty_v03", kw["faulty"]); kw.setdefault("use_v03", kw["use"])
    CASES.append(kw)


def nc_case(cid, part, order, project, url, title, source, sink, bound, bound_note, notes, cls="E1"):
    """The 'never checked' shape: the value is used without any validity check; the fix adds one.
    A one-line template so the twelve cases of this shape are written the same way."""
    src = {"value": source}
    snk = {sink: Sink(require_ms=bound, max_ms=None)}
    case(id=cid, order=order, part=part, project=project, commit=url, title=title,
         technique="check added", fix_class=cls, check_pattern="NC", bound_note=bound_note,
         before=P(cid, src, snk, {}, [("read", "v", "value"), ("sink", sink, "v")]),
         after=P(cid, src, snk, {}, [("read", "v", "value"),
                                     ("check", "v", bound, {"fresh": [("sink", sink, "v")],
                                                            "_": FAIL})]),
         faulty=("main", "sink", (sink, "v")), use=("main", "sink", (sink, "v")), note=notes)


# ===========================================================================
# PART A: commit histories
# ===========================================================================

# ---------------------------------------------------------------------------
# A#4 coredns/coredns 16061b8e: serve_stale verify mode serves stale while a refresh is in flight
# ---------------------------------------------------------------------------
# plugin/cache/handler.go ServeDNS (parent): an entry past its TTL but within the serve_stale
#   window is, in verify mode, supposed to be served only after the upstream was tried. If a
#   refresh of the entry was already in flight, the code served the stale entry at once.
# fix: awaitRefresh waits for the in-flight refresh (bounded by verifyStaleTimeout when set),
#   looks the entry up again and serves the refreshed one if it is no longer stale.
# Bounds: cache max TTL default 3600 s; serve_stale default window 1 h (README) -> 7200 s in all.
src = {"upstream": UPSTREAM}
snk = {"serve": Sink(require_ms=3_600_000, max_ms=None),
       "serve_stale": Sink(require_ms=7_200_000, max_ms=None)}
cells = {"cache": CELL_MONO}
case(id="S6-A4", order=4, part="A", project="coredns/coredns",
     commit=GH + "coredns/coredns/commit/16061b8e58",
     title="verify-mode serve_stale serves an expired entry while a refresh is in flight",
     technique="re-read after waiting for the refresh", fix_class="E2", check_pattern="OT",
     bound_note="3600 s max TTL and 1 h serve_stale window, CoreDNS cache defaults",
     before=P("S6-A4", src, snk, cells, [
         ("read", "r", "upstream"), ("store", "cache", "r"), ("await", None),
         ("load", "i", "cache"),
         ("check", "i", 3_600_000, {
             "fresh": [("sink", "serve", "i")],
             "_": [("check", "i", 7_200_000, {
                 "fresh": [("derive", "refreshing", [], "a refresh of i is in flight"),
                           ("if", "refreshing",
                            [("sink", "serve_stale", "i")],                 # served at once
                            [("read", "u", "upstream"),                   # verify upstream
                             ("check", "u", 3_600_000, {"fresh": [("sink", "serve", "u")],
                                                        "_": [("sink", "serve_stale", "i")]})])],
                 "_": FAIL})]}),
     ]),
     after=P("S6-A4", src, snk, cells, [
         ("read", "r", "upstream"), ("store", "cache", "r"), ("await", None),
         ("load", "i", "cache"),
         ("check", "i", 3_600_000, {
             "fresh": [("sink", "serve", "i")],
             "_": [("check", "i", 7_200_000, {
                 "fresh": [("derive", "refreshing", [], "a refresh of i is in flight"),
                           ("if", "refreshing",
                            [("await", None),                             # awaitRefresh
                             ("load", "j", "cache"),                      # look up again
                             ("check", "j", 3_600_000, {
                                 "fresh": [("sink", "serve", "j")],
                                 "_": [("check", "j", 7_200_000, {
                                     "fresh": [("sink", "serve_stale", "j")], "_": FAIL})]})],
                            [("read", "u", "upstream"),
                             ("check", "u", 3_600_000, {"fresh": [("sink", "serve", "u")],
                                                        "_": [("sink", "serve_stale", "i")]})])],
                 "_": FAIL})]}),
     ]),
     faulty=("main", "sink", ("serve_stale", "i")), use=("main", "sink", ("serve_stale", "i")),
     note="the bug is 'served without verifying', not an age violation: the stale entry is within "
          "its serve_stale window when served. A verify-first requirement has no counterpart in the "
          "model; the case is kept as converted (CONVERSION.md C4)")

# ---------------------------------------------------------------------------
# A#10 coredns/coredns ef3e93fb: transfers served from an expired secondary zone
# ---------------------------------------------------------------------------
# plugin/file/xfr.go Transfer (parent): takes the zone's apex and tree and streams them, whether or
#   not the zone has passed its SOA expire time (z.Expired, set by the refresh loop).
# fix: under the read lock, return ErrNotAuthoritative if z.Expired.
# Bound: the SOA expire value is per zone (data), so default 0 (CONVERSION.md C2).
src = {"primary": UPSTREAM}
snk = {"transfer": Sink(require_ms=0, max_ms=None)}
cells = {"zone": CELL_MONO}
case(id="S6-A10", order=10, part="A", project="coredns/coredns",
     commit=GH + "coredns/coredns/commit/ef3e93fb37",
     title="zone transfer served from a secondary zone past its SOA expire",
     technique="check added", fix_class="E1", check_pattern="NC",
     bound_note="SOA expire is per-zone data: default 0",
     before=P("S6-A10", src, snk, cells, [
         ("read", "z", "primary"), ("store", "zone", "z"), ("await", None),
         ("load", "t", "zone"), ("sink", "transfer", "t")]),
     after=P("S6-A10", src, snk, cells, [
         ("read", "z", "primary"), ("store", "zone", "z"), ("await", None),
         ("load", "t", "zone"),
         ("check", "t", 0, {"fresh": [("sink", "transfer", "t")], "_": FAIL})]),
     faulty=("main", "sink", ("transfer", "t")), use=("main", "sink", ("transfer", "t")),
     note="the Expired flag (set by the refresh loop from elapsed time) is modelled as a check")

# ---------------------------------------------------------------------------
# A#70 coredns/coredns c0adbae9: cache ages entries on the wall clock
# ---------------------------------------------------------------------------
# plugin/cache (parent): now := c.now().UTC(); i.stored = now.UTC(); remaining TTL =
#   origTTL - now.Sub(stored). UTC() strips Go's monotonic reading, so a backward wall-clock step
#   makes the stored time lie in the future and extends the entry; it is served as fresh.
# fix: keep the monotonic reading.
src_w = {"upstream": Source(clock="wall", skew_ms=0, max_ms=None)}
src_m = {"upstream": UPSTREAM}
snk = {"serve": Sink(require_ms=3_600_000, max_ms=None)}
case(id="S6-A70", order=70, part="A", project="coredns/coredns",
     commit=GH + "coredns/coredns/commit/c0adbae99b",
     title="wall-clock ageing serves cache entries past their TTL after a clock step",
     technique="other: age on the monotonic clock", fix_class="E3", check_pattern="OT",
     bound_note="3600 s max TTL, CoreDNS cache default",
     before=P("S6-A70", src_w, snk, {"cache": CELL_WALL}, [
         ("read", "r", "upstream"), ("store", "cache", "r"), ("await", None),
         ("load", "i", "cache"),
         ("check", "i", 3_600_000, {"fresh": [("sink", "serve", "i")],
                                    "Future": [("sink", "serve", "i")],   # negative age: longer TTL
                                    "_": FAIL})]),
     after=P("S6-A70", src_m, snk, {"cache": CELL_MONO}, [
         ("read", "r", "upstream"), ("store", "cache", "r"), ("await", None),
         ("load", "i", "cache"),
         ("check", "i", 3_600_000, {"fresh": [("sink", "serve", "i")], "_": FAIL})]),
     faulty=("main", "read", "r"), use=("main", "sink", ("serve", "i")),
     note="a stored time ahead of now (backward clock step) is the Future reason; the code treats "
          "it as fresh (the TTL arithmetic gives a longer TTL), written as a Future arm that serves")

# ---------------------------------------------------------------------------
# A#135 ben-manes/caffeine 49d9205d: a read revives an entry a write has just ended
# ---------------------------------------------------------------------------
# BoundedLocalCache (parent): a read that extends an entry's lifetime (Expiry.expireAfterRead)
#   checked the entry was not expired at its clock sample, then loaded the deadline and CASed in
#   sample + duration if the value was unchanged. A write that ended the entry (deadline = now)
#   between the sample and the CAS was undone.
# fix: sample the clock again before the CAS and skip it if the deadline is due.
# Bound: expiry durations are set by the user: default 0.
src = {"entry": INPROC}
snk = {"extend_lifetime": Sink(require_ms=0, max_ms=0)}
case(id="S6-A135", order=135, part="A", project="ben-manes/caffeine",
     commit=GH + "ben-manes/caffeine/commit/49d9205d17",
     title="read extends the lifetime of an entry that a concurrent write ended",
     technique="re-read the clock and check before acting", fix_class="E1", check_pattern="CW",
     bound_note="user-set expiry: default 0",
     before=P("S6-A135", src, snk, {}, [
         ("read", "e", "entry"),
         ("check", "e", 0, {"fresh": [("await", None),                  # see C3
                                      ("sink", "extend_lifetime", "e")],
                            "_": []})]),
     after=P("S6-A135", src, snk, {}, [
         ("read", "e", "entry"),
         ("check", "e", 0, {"fresh": [("await", None),
                                      ("check", "e", 0, {"fresh": [("sink", "extend_lifetime", "e")],
                                                         "_": []})],
                            "_": []})]),
     faulty=("main", "sink", ("extend_lifetime", "e")),
     use=("main", "sink", ("extend_lifetime", "e")),
     note="the gap between the clock sample and the CAS is not a wait in the code but a point "
          "where another thread's write can run; written as await None (CONVERSION.md C3)")

# ---------------------------------------------------------------------------
# A#137 ben-manes/caffeine 5603fd1f: a reload commits after its entry expired during the load
# ---------------------------------------------------------------------------
# jcache/.../JCacheLoaderAdapter.java reload (parent): checked the old value's JCache deadline
#   when the refresh started, ran the user's loader, then published UPDATED and returned the new
#   value for core to commit, though the deadline may have passed while the loader ran.
# fix: check hasExpired(oldValue) again after the loader returns; if expired, hand back the old
#   value unchanged (it then expires).
src = {"entry": INPROC}
snk = {"commit_reload": Sink(require_ms=0, max_ms=0)}
case(id="S6-A137", order=137, part="A", project="ben-manes/caffeine",
     commit=GH + "ben-manes/caffeine/commit/5603fd1f8a",
     title="reload commits for an entry whose deadline passed while the loader ran",
     technique="re-check after the slow call", fix_class="E1", check_pattern="CW",
     bound_note="user-set JCache expiry: default 0",
     before=P("S6-A137", src, snk, {}, [
         ("read", "e", "entry"),
         ("check", "e", 0, {"fresh": [("await", None),                  # the loader runs
                                      ("sink", "commit_reload", "e")],
                            "_": []})]),
     after=P("S6-A137", src, snk, {}, [
         ("read", "e", "entry"),
         ("check", "e", 0, {"fresh": [("await", None),
                                      ("check", "e", 0, {"fresh": [("sink", "commit_reload", "e")],
                                                         "_": []})],
                            "_": []})]),
     faulty=("main", "sink", ("commit_reload", "e")), use=("main", "sink", ("commit_reload", "e")),
     note="the loader is a call of unbounded length: await None")

# ---------------------------------------------------------------------------
# A#245 ben-manes/caffeine: value served past a shorter vendor Expiry
# ---------------------------------------------------------------------------
# jcache (parent): with a vendor Expiry beside a JCache ExpiryPolicy, every read moved the JCache
#   access deadline to now + access duration and the read path judged the entry by that deadline,
#   so the value was served after the vendor lifetime ended.
# fix: with a vendor Expiry configured, reads write only the wrapper, so the shorter lifetime wins.
# Bounds: the commit's own example, a 1-minute vendor Expiry under a 1-hour AccessedExpiryPolicy.
src = {"entry": INPROC}
snk = {"serve": Sink(require_ms=60_000, max_ms=0)}
case(id="S6-A245", order=245, part="A", project="ben-manes/caffeine",
     commit="(full hash filled in from candidates.csv)",
     title="read path judges a value by the longer JCache deadline, past the vendor lifetime",
     technique="check tightened (the shorter lifetime)", fix_class="E1", check_pattern="OT",
     bound_note="1 min vendor Expiry and 1 h access policy, from the commit message's example",
     before=P("S6-A245", src, snk, {}, [
         ("read", "e", "entry"),
         ("check", "e", 3_600_000, {"fresh": [("sink", "serve", "e")], "_": []})]),
     after=P("S6-A245", src, snk, {}, [
         ("read", "e", "entry"),
         ("check", "e", 60_000, {"fresh": [("sink", "serve", "e")], "_": []})]),
     faulty=("main", "check", "e"), use=("main", "sink", ("serve", "e")),
     note="the two lifetimes are the example values the commit gives")

# ---------------------------------------------------------------------------
# A#148 cockroachdb/cockroach 0e5a2c29: AWS credentials expire while a request is in flight
# ---------------------------------------------------------------------------
# pkg/cloud/amazon (parent): aws.NewCredentialsCache(creds) with ExpiryWindow 0: Retrieve returns
#   the cached credentials while now < Expires, the request is signed and sent, and S3 receives it
#   after they expired (ExpiredToken). Expired credentials are refreshed from the provider first.
# fix: ExpiryWindow 30 s with jitter 0.5 (refresh between 15 and 30 s before expiry).
# Bounds: STS credentials last 1 h by default (AWS docs); the request is bounded by
#   cloudstorage.timeout, default 10 min (pkg/cloud/cloud_io.go): sleep 600000.
L = 3_600_000
src = {"credentials_cache": TOKEN,                                   # in-process cache: instant
       "credentials_provider": Source(clock="wall@issuer", skew_ms=0, max_ms=None)}
snk = {"s3_request": Sink(require_ms=L, max_ms=None)}


def creds_prog(name, bound, snk=snk):
    return P(name, src, snk, {}, [
        ("read", "c", "credentials_cache"),
        ("check", "c", bound, {
            "fresh": [("sleep", 600_000), ("sink", "s3_request", "c")],
            "_": [("read", "c2", "credentials_provider"),
                  ("check", "c2", bound, {"fresh": [("sleep", 600_000), ("sink", "s3_request", "c2")],
                                          "_": FAIL})]})])


case(id="S6-A148", order=148, part="A", project="cockroachdb/cockroach",
     commit=GH + "cockroachdb/cockroach/commit/0e5a2c2901",
     title="credentials valid when a request is signed expire while it is in flight",
     technique="check tightened (refresh before expiry)", fix_class="E1", check_pattern="CW",
     bound_note="1 h STS credential lifetime (AWS default); 10 min cloudstorage.timeout",
     before=creds_prog("S6-A148", L),
     after=creds_prog("S6-A148", L - 15_000),
     faulty=("main", "check", "c"), use=("main", "sink", ("s3_request", "c")),
     note="the expiry window with jitter is at least 15 s; the request time is bounded by the "
          "storage timeout (10 min), which the fix's window does not cover; written as found")

# ---------------------------------------------------------------------------
# A#149 cockroachdb/cockroach 9186a31d: S3 rejections for expired credentials are not retried
# ---------------------------------------------------------------------------
# pkg/cloud/amazon/s3_storage.go newClient (parent, before #148): the same credential path; a
#   request that S3 refused with ExpiredToken / ExpiredTokenException / RequestExpired failed the
#   operation, since aws-sdk-go-v2's standard retryer does not retry those codes.
# fix: retry.AddWithErrorCodes(standard, "ExpiredToken", "ExpiredTokenException", "RequestExpired");
#   the retry re-signs with credentials the cache refreshes.
# v0.3: S3 refuses a request whose credentials have expired and says so (ExpiredToken), documented
#   in the S3 API error-code list; the after form relies on that refusal (sink_try, server_checks
#   {"age"}). The before form does not rely on it (the error ends the operation): a plain sink.
snk3 = {"s3_request": Sink3(require_ms=L, max_ms=None, server_checks=frozenset({"age"}))}
case(id="S6-A149", order=149, part="A", project="cockroachdb/cockroach",
     commit=GH + "cockroachdb/cockroach/commit/9186a31d70",
     title="requests refused for expired credentials are not retried",
     technique="refresh on rejection", fix_class="E2", check_pattern="CW",
     bound_note="as A#148",
     before=creds_prog("S6-A149", L),
     after=P("S6-A149", src, snk, {}, [
         ("read", "c", "credentials_cache"),
         ("check", "c", L, {
             "fresh": [("sleep", 600_000), ("sink", "s3_request", "c"),
                       ("derive", "refused", [], "ExpiredToken"),
                       ("if", "refused",
                        [("read", "c3", "credentials_provider"),
                         ("check", "c3", L, {"fresh": [("sleep", 600_000), ("sink", "s3_request", "c3")],
                                             "_": FAIL})], [])],
             "_": [("read", "c2", "credentials_provider"),
                   ("check", "c2", L, {"fresh": [("sleep", 600_000), ("sink", "s3_request", "c2")],
                                       "_": FAIL})]})]),
     after_v03=P("S6-A149", src, snk3, {}, [
         ("read", "c", "credentials_cache"),
         ("check", "c", L, {
             "fresh": [("sleep", 600_000),
                       ("sink_try", "s3_request", "c", {
                           "ok": [],
                           "Rejected": [("read", "c3", "credentials_provider"),
                                        ("check", "c3", L, {
                                            "fresh": [("sleep", 600_000),
                                                      ("sink_try", "s3_request", "c3",
                                                       {"ok": [], "Rejected": FAIL})],
                                            "_": FAIL})]})],
             "_": [("read", "c2", "credentials_provider"),
                   ("check", "c2", L, {"fresh": [("sleep", 600_000),
                                                 ("sink_try", "s3_request", "c2",
                                                  {"ok": [], "Rejected": FAIL})],
                                       "_": FAIL})]})]),
     v03_form="sink_try on the after form: S3's ExpiredToken refusal is relied on (C5)",
     faulty=("main", "sink", ("s3_request", "c")), use=("main", "sink", ("s3_request", "c")),
     note="in v0.1 the retry is written after the first request; the first request still uses "
          "the credentials checked before the flight")

# ---------------------------------------------------------------------------
# A#370 envoyproxy/envoy: responses served past s-maxage when the request allows max-stale
# ---------------------------------------------------------------------------
# source/extensions/filters/http/cache (parent): a cached response past its freshness lifetime is
#   served stale if the request's max-stale allows it, also when the freshness came from
#   s-maxage, which (RFC 9111 5.2.2.10) implies proxy-revalidate.
# fix: s-maxage sets no-stale; an expired s-maxage response must be revalidated.
# Bound: the response's own s-maxage (data): default 0.
src = {"origin": UPSTREAM}
snk = {"serve": Sink(require_ms=0, max_ms=None)}
cells = {"cache": CELL_MONO}
case(id="S6-A370", order=370, part="A", project="envoyproxy/envoy",
     commit="(full hash filled in from candidates.csv)",
     title="shared cache serves s-maxage responses stale when max-stale allows",
     technique="re-read (revalidate) instead of serving stale", fix_class="E2", check_pattern="OT",
     bound_note="s-maxage is per-response data: default 0",
     before=P("S6-A370", src, snk, cells, [
         ("read", "r", "origin"), ("store", "cache", "r"), ("await", None),
         ("load", "c", "cache"),
         ("check", "c", 0, {"fresh": [("sink", "serve", "c")],
                            "_": [("derive", "maxstale", [], "request allows max-stale"),
                                  ("if", "maxstale", [("sink", "serve", "c")],
                                   [("read", "u", "origin"),
                                    ("check", "u", 0, {"fresh": [("sink", "serve", "u")], "_": FAIL})])]})]),
     after=P("S6-A370", src, snk, cells, [
         ("read", "r", "origin"), ("store", "cache", "r"), ("await", None),
         ("load", "c", "cache"),
         ("check", "c", 0, {"fresh": [("sink", "serve", "c")],
                            "_": [("read", "u", "origin"),
                                  ("check", "u", 0, {"fresh": [("sink", "serve", "u")], "_": FAIL})]})]),
     faulty=("main", "sink", ("serve", "c")), use=("main", "sink", ("serve", "c")),
     note="revalidation is a new request to the origin, written as read + check")

# ---------------------------------------------------------------------------
# A#179 apache/cassandra 4f0ad22f: hint expiry measured from submission, not creation
# ---------------------------------------------------------------------------
# hints (parent): a hint's TTL window was counted from when the hint was submitted; the mutation
#   it carries may have been created long before (e.g. a slow write that timed out), so hints
#   were replayed after the mutation's gc_grace window.
# fix: use the mutation's creation time for the hint TTL (use_creation_time_for_hint_ttl).
# Bound: the hint TTL is the table's gc_grace_seconds, default 864000 s (10 days).
G = 864_000_000
src = {"mutation": STORE}
snk = {"replay_hint": Sink(require_ms=G, max_ms=None)}
cells = {"hints": CELL_WALL}
case(id="S6-A179", order=179, part="A", project="apache/cassandra",
     commit=GH + "apache/cassandra/commit/4f0ad22f12",
     title="hint replayed after its window because its age counted from submission",
     technique="other: measure age from the original observation", fix_class="E1",
     check_pattern="OT", bound_note="gc_grace_seconds default 10 days",
     before=P("S6-A179", src, snk, cells, [
         ("read", "m", "mutation"), ("await", None),                  # write times out
         ("stamp_now", "h", "m"),                                     # hint dated at submission
         ("store", "hints", "h"), ("await", None),
         ("load", "x", "hints"),
         ("check", "x", G, {"fresh": [("sink", "replay_hint", "x")], "_": []})]),
     after=P("S6-A179", src, snk, cells, [
         ("read", "m", "mutation"), ("await", None),
         ("store", "hints", "m"), ("await", None),
         ("load", "x", "hints"),
         ("check", "x", G, {"fresh": [("sink", "replay_hint", "x")], "_": []})]),
     faulty=("main", "stamp_now", "h"), use=("main", "sink", ("replay_hint", "x")),
     note="dating the hint at submission is the model's stamp_now pattern")

# ---------------------------------------------------------------------------
# A#380 apache/cassandra 53f8f095: Paxos acts on a most-recent commit already expired elsewhere
# ---------------------------------------------------------------------------
# service/paxos (parent): a Paxos round reads the most recent commit (MRC) from system.paxos and
#   acts on it (re-proposes / compares), although an MRC older than the paxos TTL may already
#   have expired on other replicas, so the round never completes.
# fix: ignore MRCs old enough to have expired (and read state and judge age with one timestamp).
src = {"paxos_state": STORE}
snk = {"act_on_mrc": Sink(require_ms=G, max_ms=None)}
case(id="S6-A380", order=380, part="A", project="apache/cassandra",
     commit=GH + "apache/cassandra/commit/53f8f09575",
     title="Paxos acts on a most-recent commit that has expired on other replicas",
     technique="check added", fix_class="E1", check_pattern="NC",
     bound_note="paxos state TTL = gc_grace_seconds, default 10 days",
     before=P("S6-A380", src, snk, {}, [
         ("read", "mrc", "paxos_state"), ("sink", "act_on_mrc", "mrc")]),
     after=P("S6-A380", src, snk, {}, [
         ("read", "mrc", "paxos_state"),
         ("check", "mrc", G, {"fresh": [("sink", "act_on_mrc", "mrc")], "_": []})]),
     faulty=("main", "sink", ("act_on_mrc", "mrc")), use=("main", "sink", ("act_on_mrc", "mrc")),
     note="'one timestamp for the read and the check' (the second part of the fix) is outside the "
          "scope modelled (C5 of study 4)")

# ===========================================================================
# PART B: security advisories
# ===========================================================================

nc_case("S6-B2", "B", 2, "@opena2a/aim-sdk",
        GH + "opena2a-org/agent-identity-management/commit/0a54fed47e3a8838650bd80da4204a5e0401389f",
        "delegation accepted without evaluating its signed expiry", TOKEN, "accept_delegation", 0,
        "per-delegation expiresAt (data): default 0",
        "verifyDelegation checked signature, identity and scope; the fix adds the time-window check")

# B#12 nearform/fast-jwt fc1ddbbe: verification result cached past the token's exp
# src/verifier.js (parent): a successful verification is cached with max = clockTimestamp +
#   clockTolerance + cacheTTL when the token has no iat (the exp bound was derived only with iat);
#   a later verify of the same token returns the cached payload while now < max.
# fix: the cache entry expires at the earliest of cacheTTL, exp (+ tolerance) and iat + maxAge.
# Bounds: cacheTTL default 600000 ms (src/verifier.js); token exp is per-token data: default 0.
src = {"token": TOKEN}
snk = {"accept_token": Sink(require_ms=0, max_ms=None)}
cells = {"verifier_cache": CELL_WALL}


def jwt_prog(name, cache_bound):
    return P(name, src, snk, cells, [
        ("read", "t", "token"),
        ("check", "t", 0, {"fresh": [("store", "verifier_cache", "t"), ("sink", "accept_token", "t")],
                           "_": FAIL}),
        ("await", None),                                             # the same token again
        ("load", "c", "verifier_cache"),
        ("check", "c", cache_bound, {
            "fresh": [("sink", "accept_token", "c")],
            "_": [("read", "t2", "token"),
                  ("check", "t2", 0, {"fresh": [("sink", "accept_token", "t2")], "_": FAIL})]})])


case(id="S6-B12", order=12, part="B", project="fast-jwt",
     commit=GH + "nearform/fast-jwt/commit/fc1ddbbe5ce38066ba2cea0b0ce0233932757167",
     title="cached verification returns a token's payload after the token expired",
     technique="check tightened (cache entry bounded by exp)", fix_class="E1", check_pattern="CW",
     bound_note="cacheTTL default 600 s; token exp per-token: default 0",
     before=jwt_prog("S6-B12", 600_000), after=jwt_prog("S6-B12", 0),
     faulty=("main", "check", "c"), use=("main", "sink", ("accept_token", "c")),
     note="the cached verification is a cache cell; loading it loses the earlier proof, as the "
          "model's storage rule says (CONVERSION.md C6)")

# B#15 zitadel/zitadel 4925fab8: tokens without exp or iat accepted
# internal/idp/providers/jwt/session.go (parent): exp and the 1-hour iat maxAge were validated
#   only if the claims were present. fix: both are always required.
src = {"token": Source(clock="wall@issuer", skew_ms=0, may_lack_ts=True, max_ms=0)}
snk = {"accept_token": Sink(require_ms=3_600_000, max_ms=None)}
case(id="S6-B15", order=15, part="B", project="zitadel",
     commit=GH + "zitadel/zitadel/commit/4925fab849d39a88674485d937b79e54318b48a8",
     title="IdP tokens without exp or iat accepted with no age limit",
     technique="check added (claims required)", fix_class="E1", check_pattern="NC",
     bound_note="1 h maxAge stated in the advisory",
     before=P("S6-B15", src, snk, {}, [
         ("read", "t", "token"),
         ("derive", "has", ["t"], "exp and iat present"),
         ("if", "has",
          [("check", "t", 3_600_000, {"fresh": [("sink", "accept_token", "t")], "_": FAIL})],
          [("sink", "accept_token", "t")])]),
     after=P("S6-B15", src, snk, {}, [
         ("read", "t", "token"),
         ("check", "t", 3_600_000, {"fresh": [("sink", "accept_token", "t")], "_": FAIL})]),
     faulty=("main", "sink", ("accept_token", "t")), use=("main", "sink", ("accept_token", "t")),
     note="a token without iat/exp has no usable timestamp: may_lack_ts, the Unknown reason")

nc_case("S6-B17", "B", 17, "sigstore-go",
        GH + "sigstore/sigstore-go/commit/4594ab4c779d08be1f4419803a8249188f35ed5f",
        "signature accepted without checking its time against the key's validity window",
        TOKEN, "accept_signature", 0, "key validity window from the trusted root (data): default 0",
        "the signature's timestamp against the key's window is modelled as an age check")
nc_case("S6-B25", "B", 25, "camel-keycloak",
        GH + "apache/camel/commit/39133b1ada37c60dea53f3b7db720dbd2ae73fa6",
        "access token accepted without the IS_ACTIVE (exp, nbf) check", TOKEN, "accept_token", 0,
        "token exp per-token: default 0", "TokenVerifier.withChecks without IS_ACTIVE")
nc_case("S6-B89", "B", 89, "authentik",
        GH + "goauthentik/authentik/commit/6672e6aaa41e0f2c9bfb1e4d8b51cf114969e830",
        "expired invitation accepted until the periodic clean-up deletes it", STORE,
        "accept_invitation", 0, "invitation expiry per invitation: default 0",
        "Invitation.objects.filter(pk=token) versus filter_not_expired; the clean-up task is outside "
        "the model")
nc_case("S6-B95", "B", 95, "infrahub",
        GH + "opsmill/infrahub/commit/215185f217e2f754f7c0a0aa4b77e11079a063a1",
        "expired API token accepted", STORE, "authenticate", 0,
        "token expiration per token: default 0",
        "the expiry part of the fix (deleted tokens are revocation, out of scope)")

# B#100 coder/coder 1a416080: API key accepted past the linked OIDC token's expiry
# coderd/httpmw/apikey.go (parent): the API key's own expiry was checked; for an OIDC-login key the
#   linked OIDC token's expiry was not enforced when there was no refresh token.
# fix: both the API key and the OIDC link must be valid.
src = {"api_key": STORE, "oidc_link": TOKEN}
snk = {"authenticate": Sink(require_ms=0, max_ms=None)}
case(id="S6-B100", order=100, part="B", project="coder",
     commit=GH + "coder/coder/commit/1a4160803589034ce1518e24a78f232c8d08f996",
     title="API key accepted after the linked OIDC token expired",
     technique="check added (second validity window)", fix_class="E1", check_pattern="OT",
     bound_note="API key lifetime default 24 h; OIDC expiry per token: default 0 (the stricter)",
     before=P("S6-B100", src, snk, {}, [
         ("read", "k", "api_key"), ("read", "o", "oidc_link"),
         ("check", "k", 0, {"fresh": [("derive", "auth", ["k", "o"], "session"),
                                      ("sink", "authenticate", "auth")], "_": FAIL})]),
     after=P("S6-B100", src, snk, {}, [
         ("read", "k", "api_key"), ("read", "o", "oidc_link"),
         ("check", "k", 0, {"fresh": [("check", "o", 0, {
             "fresh": [("derive", "auth", ["k", "o"], "session"), ("sink", "authenticate", "auth")],
             "_": FAIL})], "_": FAIL})]),
     faulty=("main", "derive", "auth"), use=("main", "sink", ("authenticate", "auth")),
     note="the API key's own expiry check is written with the common default bound 0")

nc_case("S6-B103", "B", 103, "nextjs-auth0",
        GH + "auth0/nextjs-auth0/commit/a4f061aed02ffa132feca8adfbd11704df17e1c3",
        "session token issued without an expiry, accepted after its intended lifetime", TOKEN,
        "accept_session", 259_200_000, "absoluteDuration default 3 days (SDK docs)",
        "setExpirationTime missing on the JWE; the decoder then has no exp to check")

# B#114 fastify/session 0495ce5b: restored session's expiry recomputed from maxAge
# lib/fastifySession.js (parent): restoring a session from the store rebuilt its cookie, and with
#   maxAge set the expires field was recomputed from now; the expiry check then used the new date.
# fix: keep originalExpires and check it.
src = {"session_store": STORE}
snk = {"accept_session": Sink(require_ms=0, max_ms=None)}
case(id="S6-B114", order=114, part="B", project="@fastify/session",
     commit=GH + "fastify/session/commit/0495ce5b534c4550f25228821db8098293439f2f",
     title="restored session re-dated from maxAge passes the expiry check",
     technique="other: check the original expiry", fix_class="E1", check_pattern="OT",
     bound_note="maxAge is user-set: default 0",
     before=P("S6-B114", src, snk, {}, [
         ("read", "s", "session_store"), ("stamp_now", "s2", "s"),
         ("check", "s2", 0, {"fresh": [("sink", "accept_session", "s2")], "_": FAIL})]),
     after=P("S6-B114", src, snk, {}, [
         ("read", "s", "session_store"),
         ("check", "s", 0, {"fresh": [("sink", "accept_session", "s")], "_": FAIL})]),
     faulty=("main", "stamp_now", "s2"), use=("main", "sink", ("accept_session", "s2")),
     note="recomputing expires from now is the model's stamp_now pattern")

nc_case("S6-B117", "B", 117, "zcap",
        GH + "digitalbazaar/zcap/commit/261eea040109b6e25159c88d8ed49d3c37f8fcfe",
        "delegated capability in a depth-2 chain accepted without its expiry check", TOKEN,
        "invoke_capability", 0, "capability expires per capability: default 0",
        "only the depth-2 chain path lacked the check")
nc_case("S6-B124", "B", 124, "node-saml",
        GH + "node-saml/node-saml/commit/045e3b9c54211fdb95f96edf363679845b195cec",
        "logout request accepted without checking its timestamps", TOKEN, "accept_logout", 0,
        "NotOnOrAfter per request: default 0", "validatePostRequestAsync did not call the "
        "timestamp validity check")


def _fill_hashes():
    """Replace short or placeholder commit references by the full hashes from candidates.csv."""
    import csv, os
    here = os.path.dirname(os.path.abspath(__file__))
    rows = {(r["part"], int(r["order"])): r for r in
            csv.DictReader(open(os.path.join(here, "..", "candidates.csv")))}
    for c in CASES:
        r = rows[(c["part"], c["order"])]
        if c["part"] == "A":
            c["commit"] = GH + r["repository"] + "/commit/" + r["commit"]
        c["source_id"] = r["project_id"] if c["part"] == "B" else r["commit"]


_fill_hashes()
