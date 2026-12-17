"""The 18 real bugs, each as `before` (buggy logic, read from the parent of the fix
commit) and `after` (the project's fix, written with `check`).

Markers, fixed before the checker was run on any case:
  faulty = (function, op, key): the statement the project's fix changed
  use    = (function, op, key): the statement that consumed the stale value
  reason_matches: False only where the stale use is not what the checker would
           complain about (decided from the diff, see review.json)
Every source and sink declaration says where its numbers come from.
"""
from rf.ir import Program, Fn, Source, Sink, Cell

GH = "https://github.com/"
ALL = frozenset({"Expired", "Unknown", "Future", "Superseded"})
FAIL = [("fail", "x")]


def P(name, sources, sinks, cells, main, *fns):
    p = Program(name, sources, sinks, cells)
    p.fns["main"] = Fn("main", body=main)
    for f in fns:
        p.fns[f.name] = f
    return p


CASES = []


def case(**kw):
    kw.setdefault("reason_matches", True)
    CASES.append(kw)


# ---------------------------------------------------------------------------
# google-auth: ID token expiry read with local time, compared with UTC
# ---------------------------------------------------------------------------
def _gauth(name):
    # token issued by Google; `exp` claim is a UTC epoch timestamp on Google's
    # clock. google/auth/_helpers.py allows 20 s of skew (REFRESH_THRESHOLD).
    src = {"iam": Source(clock="wall@google", skew_ms=20_000, max_ms=None)}
    # the token is sent with API requests; ID tokens live one hour
    snk = {"api_request": Sink(require_ms=3_600_000, max_ms=None)}
    cells = {"creds": Cell(frozenset({"Expired", "Future"}))}
    before = P(name, src, snk, cells, [
        ("read", "tok", "iam"),                 # refresh(): fetch token
        ("store", "creds", "tok"),             # self.token, self.expiry = ...fromtimestamp(exp)
        ("await", None),                        # later request
        ("load", "t", "creds"),
        ("now", "n", "wall"),                   # _helpers.utcnow()
        ("ts", "e", "t"),                       # expiry as local time (BUG)
        ("sub", "left", "e", "n"),              # expiry - now  (Credentials.expired)
        ("const", "thr", 20_000),
        ("derive", "valid", ["left", "thr"], "gt"),
        ("if", "valid", [("sink", "api_request", "t")], [("read", "t2", "iam")]),
    ])
    after = P(name, src, snk, cells, [
        ("read", "tok", "iam"), ("store", "creds", "tok"), ("await", None),
        ("load", "t", "creds"),
        ("check", "t", 3_580_000, {"fresh": [("sink", "api_request", "t")],
                                   "Expired": [("read", "t2", "iam")],
                                   "Unknown": FAIL, "Future": FAIL}),
    ])
    return before, after


b, a = _gauth("GA1")
case(id="GA1", project="google-auth-library-python", commit=GH + "googleapis/google-auth-library-python/commit/d1b887c",
     title="impersonated IDTokenCredentials: `exp` converted with local-time fromtimestamp, compared with utcnow",
     bug_class="wrong clock", before=b, after=a,
     faulty=("main", "sub", "left"), use=("main", "sink", ("api_request", "t")))

b, a = _gauth("GA2")
case(id="GA2", project="google-auth-library-python", commit=GH + "googleapis/google-auth-library-python/commit/56a6159",
     title="compute_engine IDTokenCredentials: same local-time/UTC mix-up",
     bug_class="wrong clock", before=b, after=a,
     faulty=("main", "sub", "left"), use=("main", "sink", ("api_request", "t")))

# downscoped token: STS response may omit expires_in -> crash
src = {"sts": Source(clock="wall@google", skew_ms=20_000, may_lack_ts=True, max_ms=None),
       "source_creds": Source(clock="wall@google", skew_ms=20_000, max_ms=None)}
snk = {"api_request": Sink(require_ms=3_600_000, max_ms=None)}
case(id="GA3", project="google-auth-library-python", commit=GH + "googleapis/google-auth-library-python/commit/dfad661",
     title="downscoped credentials: response without `expires_in` -> timedelta(None) crash",
     bug_class="unknown age", reason_matches=True,
     before=P("GA3", src, snk, {}, [
         ("read", "tok", "sts"),
         ("ts", "exp", "tok"),                  # now + timedelta(seconds=expires_in) (BUG)
         ("sink", "api_request", "tok")]),
     after=P("GA3", src, snk, {}, [
         ("read", "tok", "sts"), ("read", "sc", "source_creds"),
         ("check", "tok", 3_580_000, {
             "fresh": [("sink", "api_request", "tok")],
             # fallback: the downscoped token expires with the source credentials
             "Unknown": [("derive", "tok2", ["tok", "sc"], "first"),
                         ("check", "sc", 3_580_000, {"fresh": [("sink", "api_request", "sc")],
                                                     "Expired": FAIL, "Future": FAIL})],
             "Expired": FAIL, "Future": FAIL})]),
     faulty=("main", "ts", "exp"), use=("main", "sink", ("api_request", "tok")))

# ---------------------------------------------------------------------------
# botocore: SigV4 timestamp taken once in __init__, reused for every request
# ---------------------------------------------------------------------------
src = {"clock": Source(clock="mono", max_ms=0)}            # datetime.utcnow()
# AWS rejects signatures whose timestamp is more than 5 minutes off (issue #149)
snk = {"aws_request": Sink(require_ms=300_000, max_ms=None)}
cells = {"signer_ts": Cell(frozenset({"Expired"}))}
case(id="BC1", project="botocore", commit=GH + "boto/botocore/commit/49aa86af",
     title="SigV4Auth stored self.timestamp at construction; endpoints held > 5 min sent expired signatures",
     bug_class="stored proof", before=P("BC1", src, snk, cells, [
         ("read", "t", "clock"), ("store", "signer_ts", "t"),       # __init__
         ("loop", [("await", None), ("call", None, "add_auth", [])])],
         Fn("add_auth", body=[("load", "ts", "signer_ts"), ("sink", "aws_request", "ts")])),
     after=P("BC1", src, snk, cells, [
         ("loop", [("await", None), ("call", None, "add_auth", [])])],
         Fn("add_auth", body=[("read", "ts", "clock"),
                              ("check", "ts", 1000, {"fresh": [("sink", "aws_request", "ts")],
                                                     "Expired": FAIL})])),
     faulty=("main", "store", "signer_ts"), use=("add_auth", "sink", ("aws_request", "ts")))

# ---------------------------------------------------------------------------
# cachecontrol: response already stale on arrival -> SETEX with TTL <= 0
# ---------------------------------------------------------------------------
src = {"origin": Source(clock="wall@origin", skew_ms=1000, max_ms=None)}
# redis SETEX needs a positive TTL, i.e. the response must still be within its
# freshness lifetime when stored (scenario lifetime: 60 s)
snk = {"redis_setex": Sink(require_ms=60_000, max_ms=None)}
case(id="CC1", project="cachecontrol", commit=GH + "psf/cachecontrol/commit/6b223e4",
     title="RedisCache.set called SETEX with a non-positive TTL for responses already expired on arrival",
     bug_class="unchecked use", before=P("CC1", src, snk, {}, [
         ("read", "resp", "origin"),
         ("sink", "redis_setex", "resp")]),                       # setex(key, ttl, value)
     after=P("CC1", src, snk, {}, [
         ("read", "resp", "origin"),
         ("check", "resp", 59_000, {"fresh": [("sink", "redis_setex", "resp")],
                                    "Expired": [],              # purge: already stale
                                    "Future": FAIL})]),
     faulty=("main", "sink", ("redis_setex", "resp")), use=("main", "sink", ("redis_setex", "resp")))

# ---------------------------------------------------------------------------
# requests-cache
# ---------------------------------------------------------------------------
src = {"origin": Source(clock="wall@origin", skew_ms=1000, max_ms=None)}
snk = {"serve": Sink(require_ms=60_000, max_ms=5), "redis_ttl": Sink(require_ms=60_000, max_ms=5)}
cells = {"cache": Cell(frozenset({"Expired", "Unknown", "Future"}))}
case(id="RC1", project="requests-cache", commit=GH + "requests-cache/requests-cache/commit/b1d1740",
     title="expires_unix rebuilt as time() + round(expires - utcnow()): two clocks and rounding",
     bug_class="wrong clock", before=P("RC1", src, snk, cells, [
         ("load", "r", "cache"),
         ("now", "n", "wall"), ("ts", "e", "r"),
         ("sub", "delta", "e", "n"),                 # expires_delta (BUG)
         ("derive", "exp_unix", ["delta"], "first"), # time() + seconds
         ("sink", "redis_ttl", "r")]),
     after=P("RC1", src, snk, cells, [
         ("load", "r", "cache"),
         ("check", "r", 59_000, {"fresh": [("sink", "redis_ttl", "r")],
                                 "Expired": [], "Unknown": [], "Future": []})]),
     faulty=("main", "sub", "delta"), use=("main", "sink", ("redis_ttl", "r")))

src = {"origin": Source(clock="wall@origin", skew_ms=1000, may_lack_ts=True, max_ms=None)}
snk = {"serve": Sink(require_ms=0, max_ms=5)}         # Expires: 0 -> must not be served from cache
case(id="RC2", project="requests-cache", commit=GH + "requests-cache/requests-cache/commit/7ed709a",
     title="`Expires: 0` parsed as no expiration; response served from cache indefinitely",
     bug_class="unknown age", before=P("RC2", src, snk, cells, [
         ("read", "r", "origin"), ("store", "cache", "r"),
         ("await", None),
         ("load", "c", "cache"),
         ("sink", "serve", "c")]),               # expiration None -> treated as fresh
     after=P("RC2", src, snk, cells, [
         ("read", "r", "origin"), ("store", "cache", "r"), ("await", None),
         ("load", "c", "cache"),
         ("check", "c", 0, {"fresh": [("sink", "serve", "c")],
                            "Expired": [("read", "r2", "origin")], "Unknown": [("read", "r3", "origin")],
                            "Future": [("read", "r4", "origin")]})]),
     faulty=("main", "sink", ("serve", "c")), use=("main", "sink", ("serve", "c")))

# ---------------------------------------------------------------------------
# aiohttp: cookie Expires (wall epoch) compared with loop.time() (monotonic)
# ---------------------------------------------------------------------------
src = {"set_cookie": Source(clock="wall@server", skew_ms=60_000, max_ms=None)}
snk = {"send_cookie": Sink(require_ms=86_400_000, max_ms=None)}  # scenario lifetime: 1 day
cells = {"jar": Cell(frozenset({"Expired", "Future"}))}
case(id="AIO1", project="aiohttp", commit=GH + "aio-libs/aiohttp/commit/d65f5cb",
     title="CookieJar stored Expires as epoch seconds but expired cookies against loop.time()",
     bug_class="wrong clock", before=P("AIO1", src, snk, cells, [
         ("read", "ck", "set_cookie"), ("store", "jar", "ck"),
         ("await", None),
         ("load", "c", "jar"),
         ("now", "n", "mono"), ("ts", "e", "c"),       # loop.time() vs expire_time.timestamp()
         ("sub", "left", "e", "n"),                    # _do_expiration: when < now  (BUG)
         ("const", "zero", 0), ("derive", "alive", ["left", "zero"], "gt"),
         ("if", "alive", [("sink", "send_cookie", "c")], [])]),
     after=P("AIO1", src, snk, cells, [
         ("read", "ck", "set_cookie"), ("store", "jar", "ck"), ("await", None),
         ("load", "c", "jar"),
         ("check", "c", 86_400_000, {"fresh": [("sink", "send_cookie", "c")],
                                     "Expired": [], "Unknown": [], "Future": []})]),
     faulty=("main", "sub", "left"), use=("main", "sink", ("send_cookie", "c")))

# ---------------------------------------------------------------------------
# SWR: suspense + cacheData never revalidated on remount
# ---------------------------------------------------------------------------
src = {"api": Source(clock="wall@server", skew_ms=1000, max_ms=None)}
snk = {"render": Sink(require_ms=None, max_ms=16)}     # stale-while-revalidate: any age shown
cells = {"swr_cache": Cell(frozenset({"Expired", "Unknown", "Future"}))}
case(id="SWR1", project="swr", commit=GH + "vercel/swr/commit/a33fba7",
     title="with suspense and cacheData, remounts never revalidated: stale data shown indefinitely",
     bug_class="missing refresh (liveness)", before=P("SWR1", src, snk, cells, [
         ("loop", [("await", None), ("load", "d", "swr_cache"),
                   ("sink", "render", "d")])]),                # shouldDoInitialRevalidation -> false
     after=P("SWR1", src, snk, cells, [
         ("loop", [("await", None), ("load", "d", "swr_cache"),
                   ("sink", "render", "d"),
                   ("read", "fresh_d", "api"), ("store", "swr_cache", "fresh_d")])]),
     faulty=("main", "sink", ("render", "d")), use=("main", "sink", ("render", "d")))

# ---------------------------------------------------------------------------
# TanStack Query
# ---------------------------------------------------------------------------
# queries are replaced in the cache under the same hash: model as a versioned source
src = {"query_cache": Source(clock="mono", versioned=True, max_ms=0)}
snk = {"remove_and_notify": Sink(require_ms=3_600_000, max_ms=1)}
cells = {"held_query": Cell(ALL)}
case(id="TQ1", project="TanStack Query", commit=GH + "TanStack/query/commit/8a28904",
     title="QueryCache.remove() destroyed and announced removal of a query already replaced under its hash",
     bug_class="superseded", before=P("TQ1", src, snk, cells, [
         ("read", "q", "query_cache"), ("store", "held_query", "q"),
         ("await", None),
         ("load", "old", "held_query"),
         ("sink", "remove_and_notify", "old")]),     # if (queryInMap) { destroy; notify }
     after=P("TQ1", src, snk, cells, [
         ("read", "q", "query_cache"), ("store", "held_query", "q"), ("await", None),
         ("load", "old", "held_query"),
         ("check", "old", 3_600_000, {"fresh": [("sink", "remove_and_notify", "old")],
                                      "Superseded": [], "Expired": [], "Unknown": [], "Future": []})]),
     faulty=("main", "sink", ("remove_and_notify", "old")), use=("main", "sink", ("remove_and_notify", "old")))

src = {"query_data": Source(clock="mono", versioned=True, max_ms=0)}
snk = {"observer_result": Sink(require_ms=3_600_000, max_ms=1)}
cells = {"select_error": Cell(ALL)}
case(id="TQ2", project="TanStack Query", commit=GH + "TanStack/query/commit/34f7cee",
     title="select error computed from the previous query's data leaked into the new query's result",
     bug_class="derived value outlives input", before=P("TQ2", src, snk, cells, [
         ("read", "d1", "query_data"), ("derive", "err", ["d1"], "first"),
         ("store", "select_error", "err"),
         ("await", None),                              # observer switches query
         ("read", "d2", "query_data"),
         ("load", "e", "select_error"),
         ("sink", "observer_result", "e")]),           # if (this.#selectError) result.error = ...
     after=P("TQ2", src, snk, cells, [
         ("read", "d1", "query_data"), ("derive", "err", ["d1"], "first"),
         ("store", "select_error", "err"), ("await", None), ("read", "d2", "query_data"),
         ("load", "e", "select_error"),
         ("check", "e", 3_600_000, {"fresh": [("sink", "observer_result", "e")],
                                    "Superseded": [], "Expired": [], "Unknown": [], "Future": []})]),
     faulty=("main", "sink", ("observer_result", "e")), use=("main", "sink", ("observer_result", "e")))

# ---------------------------------------------------------------------------
# PX4: airspeed timeout only evaluated when new airspeed data arrives
# ---------------------------------------------------------------------------
src = {"airspeed_validated": Source(clock="mono", max_ms=0)}     # uORB, hrt timestamps
snk = {"vtol_control": Sink(require_ms=1_000, max_ms=1),            # 1_s timeout in the fix
       "vtol_control_no_airspeed": Sink(require_ms=None, max_ms=1)}
cells = {"calibrated_airspeed": Cell(frozenset({"Expired", "Unknown"}))}
case(id="PX1", project="PX4-Autopilot", commit=GH + "PX4/PX4-Autopilot/commit/4f69ba40",
     title="vtol_att_control: stale-airspeed timeout sat inside `if (updated())`, so it never fired when data stopped",
     bug_class="stored proof", before=P("PX1", src, snk, cells, [
         ("loop", [
             ("await", 4),                                       # Run() each rate-loop cycle
             ("read", "upd", "airspeed_validated"),
             ("if", "upd", [("store", "calibrated_airspeed", "upd")], []),   # timeout only here (BUG)
             ("load", "as", "calibrated_airspeed"),
             ("sink", "vtol_control", "as")])]),
     after=P("PX1", src, snk, cells, [
         ("loop", [
             ("await", 4),
             ("read", "upd", "airspeed_validated"),
             ("if", "upd", [("store", "calibrated_airspeed", "upd")], []),
             ("load", "as", "calibrated_airspeed"),
             ("check", "as", 1_000, {"fresh": [("sink", "vtol_control", "as")],
                                     "Expired": [("sink", "vtol_control_no_airspeed", "as")],
                                     "Unknown": [("sink", "vtol_control_no_airspeed", "as")]})])]),
     faulty=("main", "load", "as"), use=("main", "sink", ("vtol_control", "as")))

# ---------------------------------------------------------------------------
# ArduPilot
# ---------------------------------------------------------------------------
# terrain DAT files: data generated before the 2026 database fix is superseded
src = {"terrain_dat": Source(clock="mono", versioned=True, max_ms=50)}
snk = {"terrain_following": Sink(require_ms=10 * 365 * 86_400_000, max_ms=1)}
case(id="AP1", project="ArduPilot", commit=GH + "ArduPilot/ardupilot/commit/b534a42ed",
     title="terrain data from DAT files made before the database fix was used without a version check",
     bug_class="superseded", before=P("AP1", src, snk, {}, [
         ("read", "blk", "terrain_dat"), ("sink", "terrain_following", "blk")]),
     after=P("AP1", src, snk, {}, [
         ("read", "blk", "terrain_dat"),
         ("check", "blk", 10 * 365 * 86_400_000, {"fresh": [("sink", "terrain_following", "blk")],
                                                  "Superseded": FAIL,    # pre-arm failure
                                                  "Expired": FAIL})]),
     faulty=("main", "sink", ("terrain_following", "blk")), use=("main", "sink", ("terrain_following", "blk")))

src = {"rc_input": Source(clock="mono", may_lack_ts=True, max_ms=0)}   # bind-time values: no real input yet
# requirement: the RC failsafe timeout; 500 ms is an assumed scenario value
snk = {"pilot_lean_angles": Sink(require_ms=500, max_ms=1)}
cells = {"failsafe_radio": Cell(frozenset({"Expired", "Unknown"}))}
case(id="AP2", project="ArduPilot", commit=GH + "ArduPilot/ardupilot/commit/3b2820e9b",
     title="Copter used RC inputs until the radio failsafe flag was raised, including bind-time values",
     bug_class="unchecked use", before=P("AP2", src, snk, cells, [
         ("loop", [("await", 3),
                   ("read", "rc", "rc_input"),
                   ("load", "fs", "failsafe_radio"),        # failsafe.radio, set elsewhere later
                   ("if", "fs", [], [("sink", "pilot_lean_angles", "rc")])])]),
     after=P("AP2", src, snk, cells, [
         ("loop", [("await", 3),
                   ("read", "rc", "rc_input"),
                   ("check", "rc", 400, {"fresh": [("sink", "pilot_lean_angles", "rc")],
                                         "Expired": [], "Unknown": []})])]),
     faulty=("main", "load", "fs"), use=("main", "sink", ("pilot_lean_angles", "rc")))

src = {"esc_rpm": Source(clock="mono", max_ms=0)}      # micros(): uint32, wraps after ~71 min
snk = {"motor_frequencies": Sink(require_ms=1_000, max_ms=1)}
cells = {"rpm_data": Cell(frozenset({"Expired", "Unknown"}))}
case(id="AP3", project="ArduPilot", commit=GH + "ArduPilot/ardupilot/commit/935fad54a",
     title="ESC telemetry: time-wrap and `last_update_us > 0` tests let a silent ESC's old RPM be used",
     bug_class="manual age test", before=P("AP3", src, snk, cells, [
         ("read", "r", "esc_rpm"), ("store", "rpm_data", "r"),
         ("loop", [("await", 10),
                   ("load", "rd", "rpm_data"),
                   ("now", "n", "mono"), ("ts", "t", "rd"),
                   ("sub", "age", "n", "t"),                     # now - last_update_us (wraps)
                   ("const", "lim", 1_000), ("derive", "ok", ["age", "lim"], "lt"),
                   ("if", "ok", [("sink", "motor_frequencies", "rd")], [])])]),
     after=P("AP3", src, snk, cells, [
         ("read", "r", "esc_rpm"), ("store", "rpm_data", "r"),
         ("loop", [("await", 10),
                   ("load", "rd", "rpm_data"),
                   ("check", "rd", 1_000, {"fresh": [("sink", "motor_frequencies", "rd")],
                                           "Expired": [], "Unknown": []})])]),
     faulty=("main", "derive", "ok"), use=("main", "sink", ("motor_frequencies", "rd")))

# ---------------------------------------------------------------------------
# Home Assistant
# ---------------------------------------------------------------------------
src = {"here_api": Source(clock="wall@here", skew_ms=1000, max_ms=None)}
snk = {"entity_state": Sink(require_ms=600_000, max_ms=5)}   # 2 x DEFAULT_SCAN_INTERVAL (300 s)
cells = {"restored": Cell(frozenset({"Expired", "Unknown", "Future"}))}
case(id="HA1", project="Home Assistant (here_travel_time)", commit=GH + "home-assistant/core/commit/872d804eb",
     title="restored readings from before a restart stayed published as current when updates failed",
     bug_class="stored proof", before=P("HA1", src, snk, cells, [
         ("load", "v", "restored"),                          # RestoreSensor
         ("read", "data", "here_api"),                       # coordinator update (may fail)
         ("if", "data", [("derive", "v", ["data"], "first")], []),
         ("sink", "entity_state", "v")]),                    # written as available
     after=P("HA1", src, snk, cells, [
         ("load", "v", "restored"),
         ("read", "data", "here_api"),
         ("check", "data", 600_000, {"fresh": [("sink", "entity_state", "data")],
                                     "Expired": [], "Future": []})]),
     faulty=("main", "if", "data"), use=("main", "sink", ("entity_state", "v")))

src = {"appliance_events": Source(clock="wall@bsh", skew_ms=1000, versioned=True, max_ms=None)}
snk = {"entity_state": Sink(require_ms=3_600_000, max_ms=5)}
cells = {"events": Cell(frozenset({"Expired", "Unknown", "Future", "Superseded"}))}
case(id="HA2", project="Home Assistant (home_connect)", commit=GH + "home-assistant/core/commit/d11c5f7d2",
     title="program progress and finish time from the previous run survived the data merge",
     bug_class="superseded", before=P("HA2", src, snk, cells, [
         ("read", "ev1", "appliance_events"), ("store", "events", "ev1"),  # run 1
         ("await", None),
         ("read", "ev2", "appliance_events"),                               # run 2, no progress key
         ("load", "prog", "events"),                                        # self.events.update(...)
         ("sink", "entity_state", "prog")]),
     after=P("HA2", src, snk, cells, [
         ("read", "ev1", "appliance_events"), ("store", "events", "ev1"), ("await", None),
         ("read", "ev2", "appliance_events"),
         ("load", "prog", "events"),
         ("check", "prog", 3_600_000, {"fresh": [("sink", "entity_state", "prog")],
                                       "Superseded": [], "Expired": [], "Unknown": [], "Future": []})]),
     faulty=("main", "load", "prog"), use=("main", "sink", ("entity_state", "prog")))

src = {"errors_endpoint": Source(clock="wall@smarttub", skew_ms=1000, max_ms=None),
       "status_endpoint": Source(clock="wall@smarttub", skew_ms=1000, max_ms=None)}
snk = {"entity_state": Sink(require_ms=600_000, max_ms=5)}
case(id="HA3", project="Home Assistant (smarttub)", commit=GH + "home-assistant/core/commit/3cb08289a",
     title="error sensor reported past errors whose `active` flag the server had left set",
     bug_class="stale at the source", reason_matches=False,
     before=P("HA3", src, snk, {}, [
         ("read", "errs", "errors_endpoint"),
         ("derive", "first", ["errs"], "first"),            # errors[0]
         ("sink", "entity_state", "first")]),
     after=P("HA3", src, snk, {}, [
         ("read", "st", "status_endpoint"), ("read", "errs", "errors_endpoint"),
         ("derive", "cur", ["st", "errs"], "first"),        # look up the status's error code
         ("check", "cur", 600_000, {"fresh": [("sink", "entity_state", "cur")],
                                    "Expired": [], "Future": []})]),
     faulty=("main", "derive", "first"), use=("main", "sink", ("entity_state", "first")))
