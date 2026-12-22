"""Study 5: the 23 qualifying cases (SCREENING.md), each as `before` (the buggy logic, read
from the parent of the fix commit) and `after` (the project's fix), or `after=None` where the
fix is not expressible (METHOD 5.3, as studies 3 and 4).

Written on 22 December 2026, after candidates.csv and SCREENING.md were committed (c01af22)
and before any checker or simulator was run on any case. Frozen in CASES.sha256. Conversion
choices are in CONVERSION.md.

Each case has three forms (METHOD 5.2):
  v0.1  `before`, `after`
  v0.2  `before_v02`, `after_v02`  (the v0.1 program where no v0.2 construct applies, choice C1
        of study 4, repeated here)
  v0.3  `before_v03`, `after_v03`  (the v0.2 form, except where the code relies on a receiver
        that refuses and reports, written with sink_try/act_try only with a cited document, or
        creates only if absent, R15; DESIGN-v0.3 section 10)

Markers as in study 4: faulty = the statement the fix changed or replaces; use = the statement
that acted on the stale value; (function, op, key).

Case numbers are the `order` column of matches.csv / candidates.csv.
"""
from rf.ir import Program, Fn, Source, Sink, Cell
from rf.ir2 import ObjSource, Act
from rf.ir3 import Sink3, Act3

GH = "https://github.com/"
FAIL = [("fail", "x")]
CASES = []

# Reads through informers, listers, caches, event streams and other processes' messages:
# versioned, may lack a timestamp (study-2 default). Actions with no bound in the project:
# 0 ms (study-2 default, marked "default 0").
CACHE = dict(clock="mono", may_lack_ts=True, versioned=True, max_ms=0)
MSG = dict(clock="mono", may_lack_ts=True, versioned=True, max_ms=None)
SAME_V02 = "same program as v0.1 (no registered v0.2 requirement applies; CONVERSION.md C1)"
SAME_V03 = "same program as the v0.2 form (no documented refusal or create-if-absent is relied on)"


def P(name, sources, sinks, cells, main):
    p = Program(name, sources, sinks, cells)
    p.fns["main"] = Fn("main", body=main)
    return p


def case(**kw):
    kw.setdefault("after_status", "written")
    if "before_v02" not in kw:
        kw["before_v02"] = kw["before"]
        kw["after_v02"] = kw["after"]
        kw.setdefault("after_status_v02", kw["after_status"])
        kw.setdefault("v02_form", SAME_V02)
    kw.setdefault("after_status_v02", "written")
    kw.setdefault("faulty_v02", kw["faulty"])
    kw.setdefault("use_v02", kw["use"])
    if "before_v03" not in kw:
        kw["before_v03"] = kw["before_v02"]
        kw["after_v03"] = kw["after_v02"]
        kw.setdefault("after_status_v03", kw["after_status_v02"])
        kw.setdefault("v03_form", SAME_V03)
    kw.setdefault("after_status_v03", "written")
    kw.setdefault("faulty_v03", kw["faulty_v02"])
    kw.setdefault("use_v03", kw["use_v02"])
    CASES.append(kw)


# ===========================================================================
# PART T
# ===========================================================================

# ---------------------------------------------------------------------------
# #125 apache/kafka 5c0fd36e: response error resets a generation that has already moved on
# ---------------------------------------------------------------------------
# clients/.../AbstractCoordinator.java (parent): sendJoinGroupRequest / sendSyncGroupRequest /
#   commit / heartbeat build the request from the member's `generation`; the response handlers
#   (JoinGroupResponseHandler etc.) on ILLEGAL_GENERATION / UNKNOWN_MEMBER_ID call
#   resetGenerationOnResponseError(api, error), which resets the member's *current*
#   generation, although it may have rejoined (new generation) while the request was in flight.
# fix: each handler keeps `sentGeneration`; generationUnchanged() (sentGeneration equals the
#   current generation) is tested before resetting; otherwise the error is ignored or turned
#   into a retriable one.
src = {"member_generation": Source(clock="mono", versioned=True, max_ms=0)}   # own state
snk = {"send_request": Sink(require_ms=None, max_ms=None),         # the request itself
       "reset_generation": Sink(require_ms=0, max_ms=0)}           # default 0
case(id="S5-125", order=125, part="T", label="T", project="apache/kafka",
     issue="https://issues.apache.org/jira/browse/KAFKA-9823",
     commit=GH + "apache/kafka/commit/5c0fd36ee53052fa8a92dac1266fee3aaf16d7a1",
     title="error response for an earlier generation resets the member's current generation",
     technique="check added",
     before=P("S5-125", src, snk, {}, [
         ("read", "g", "member_generation"),         # generation used to build the request
         ("sink", "send_request", "g"),
         ("await", None),                            # round trip; the member may rejoin
         ("derive", "err", [], "response is ILLEGAL_GENERATION or UNKNOWN_MEMBER_ID"),
         ("if", "err", [("sink", "reset_generation", "g")], []),
     ]),
     after=P("S5-125", src, snk, {}, [
         ("read", "g", "member_generation"),
         ("sink", "send_request", "g"),
         ("await", None),
         ("derive", "err", [], "response is ILLEGAL_GENERATION or UNKNOWN_MEMBER_ID"),
         ("if", "err", [
             ("check", "g", 0, {                     # generationUnchanged()
                 "fresh": [("sink", "reset_generation", "g")],
                 "Superseded": [],                   # generation moved on: do not reset
                 "Expired": [], "Unknown": [],
             })], []),
     ]),
     faulty=("main", "sink", ("reset_generation", "g")),
     use=("main", "sink", ("reset_generation", "g")),
     # v0.3: the coordinator refuses a request from another generation and says so
     # (ILLEGAL_GENERATION, Kafka protocol error codes); the handler is the Rejected arm.
     # No server check discharges the reset (it is the client's own state), so server_checks
     # is empty (CONVERSION.md C7).
     before_v03=P("S5-125", src, {
         "send_request": Sink3(require_ms=None, max_ms=None, server_checks=frozenset()),
         "reset_generation": Sink(require_ms=0, max_ms=0)}, {}, [
         ("read", "g", "member_generation"),
         ("sink_try", "send_request", "g", {
             "ok": [],
             "Rejected": [("sink", "reset_generation", "g")]}),
     ]),
     after_v03=P("S5-125", src, {
         "send_request": Sink3(require_ms=None, max_ms=None, server_checks=frozenset()),
         "reset_generation": Sink(require_ms=0, max_ms=0)}, {}, [
         ("read", "g", "member_generation"),
         ("sink_try", "send_request", "g", {
             "ok": [],
             "Rejected": [("check", "g", 0, {
                 "fresh": [("sink", "reset_generation", "g")],
                 "Superseded": [], "Expired": [], "Unknown": []})]}),
     ]),
     v03_form="sink_try: the coordinator's ILLEGAL_GENERATION refusal is the Rejected arm",
     note="generationUnchanged() is modelled as the Superseded reason; the round trip as await")

# ---------------------------------------------------------------------------
# #221 istio/istio 50cf984d: merging push requests keeps the older push context
# ---------------------------------------------------------------------------
# pilot/pkg/model/push_context.go (parent): PushRequest.Merge sets pr.Push = other.Push when
#   other has one; CopyMerge takes other.Push. With PILOT_ENABLE_EDS_DEBOUNCE=false an EDS
#   request that read the old push context is queued and merged after a full push made with a
#   newer context, so the merged request carries the older context and computeProxyState
#   rebuilds SidecarScope from the old DestinationRule.
# fix: every PushContext gets a sequence number; Merge/CopyMerge keep the one with the larger
#   sequence (latestPushContext).
src = {"push_context": Source(**MSG)}
snk = {"push_to_proxy": Sink(require_ms=0, max_ms=None)}           # default 0
case(id="S5-221", order=221, part="T", label="T", project="istio/istio",
     issue=GH + "istio/istio/pull/62538",
     commit=GH + "istio/istio/commit/50cf984df2e89da946aeb9ac013fd605f172618b",
     title="queued push request merged after a newer one keeps the older push context",
     technique="check added",
     before=P("S5-221", src, snk, {}, [
         ("read", "pc", "push_context"),             # EDS request built with the context then
         ("await", None),                            # queued; a full push with a newer one
         ("sink", "push_to_proxy", "pc"),            # merged request keeps pc (other.Push)
     ]),
     after=P("S5-221", src, snk, {}, [
         ("read", "pc", "push_context"),
         ("await", None),
         ("check", "pc", 0, {                        # latestPushContext: larger seq wins
             "fresh": [("sink", "push_to_proxy", "pc")],
             "Superseded": [("read", "pc2", "push_context"),
                            ("sink", "push_to_proxy", "pc2")],
             "Expired": FAIL, "Unknown": FAIL,
         }),
     ]),
     faulty=("main", "sink", ("push_to_proxy", "pc")),
     use=("main", "sink", ("push_to_proxy", "pc")),
     note="the sequence comparison is modelled as the Superseded reason; taking the other "
          "request's (newer) context is a new read of the source")

# ---------------------------------------------------------------------------
# #356 apache/pulsar 075b6259: proxy reuses the client's auth data for a new broker connection
# ---------------------------------------------------------------------------
# pulsar-proxy/.../ProxyClientCnx.java (parent): the constructor stores `clientAuthData`, given
#   when the client connected; newConnectCommand sends it when the proxy opens a connection to a
#   broker. After time passes, a lookup redirected to another broker opens a new connection
#   with the stored data, which the broker rejects as expired (issue #10816).
# fix: ProxyClientCnx reads proxyConnection.getClientAuthData() (the connection's current data,
#   refreshed by a scheduled authRefreshTask that challenges the client) when it connects.
src = {"client_auth_data": Source(**MSG)}
snk = {"broker_connect": Sink(require_ms=0, max_ms=None)}          # default 0 (token expiry
cells = {"proxy_client_cnx": Cell(frozenset({"Expired", "Superseded"}))}   # is not stated)
case(id="S5-356", order=356, part="T", label="T", project="apache/pulsar",
     issue=GH + "apache/pulsar/issues/10816",
     commit=GH + "apache/pulsar/commit/075b625993746a6c2d72343cb969845aed2cd28a",
     title="proxy opens a new broker connection with the client's auth data from connect time",
     technique="re-read before acting",
     before=P("S5-356", src, snk, cells, [
         ("read", "ad", "client_auth_data"),         # client connects to the proxy
         ("store", "proxy_client_cnx", "ad"),        # kept in ProxyClientCnx.clientAuthData
         ("await", None),                            # time passes
         ("load", "a", "proxy_client_cnx"),
         ("sink", "broker_connect", "a"),            # new connection to broker 2
     ]),
     after=P("S5-356", src, snk, cells, [
         ("read", "ad", "client_auth_data"),
         ("await", None),
         ("read", "a", "client_auth_data"),          # proxyConnection.getClientAuthData()
         ("check", "a", 0, {"fresh": [("sink", "broker_connect", "a")],
                            "Expired": FAIL, "Superseded": FAIL, "Unknown": FAIL}),
     ]),
     faulty=("main", "load", "a"), use=("main", "sink", ("broker_connect", "a")),
     note="re-read before acting written as read + check (study 4 CONVERSION); the refresh task "
          "that keeps the connection's data current is outside the model (C5)")

# ---------------------------------------------------------------------------
# #421 and #422 vitessio/vitess: resilient topo server serves cached values of any age
# ---------------------------------------------------------------------------
# go/vt/srvtopo/resilient_server.go GetSrvKeyspaceNames. A value read from the topo server is
#   cached with entry.insertionTime (time.Now()); the background refresh replaces it.
#   Flags: srv_topo_cache_ttl default 1s, srv_topo_cache_refresh default 1s.
# #422 parent: cacheValid := value != nil && (age < cacheTTL || staleOK). With caching
#   disabled (cacheTTL = 0), callers that accept stale values still get any age.
# #422 fix: ... || (staleOK && cacheTTL > 0).
# #421 parent (= #422's fix): with cacheTTL > 0, staleOK still accepts any age.
# #421 fix: staleOK accepts only age < cacheTTL + 2*cacheRefresh (3 s with the defaults).
src = {"topo_server": Source(clock="mono", max_ms=None)}
cells = {"srv_cache": Cell(frozenset({"Expired"}))}
# #422 concerns cacheTTL = 0; its bound for both callers is 0.
snk422 = {"serve": Sink(require_ms=0, max_ms=0)}
case(id="S5-422", order=422, part="T", label="T", project="vitessio/vitess",
     issue=GH + "vitessio/vitess/commit/9267c75e02",
     commit=GH + "vitessio/vitess/commit/9267c75e02630e3d2334bcee5f68463dda001610",
     title="with caching disabled, stale-OK callers still get cached topology of any age",
     technique="check tightened (age bound)",
     before=P("S5-422", src, snk422, cells, [
         ("read", "v", "topo_server"),               # refresh: insertionTime = now
         ("store", "srv_cache", "v"),
         ("await", None),                            # refreshes fail; time passes
         ("load", "e", "srv_cache"),
         ("derive", "staleOK", [], "caller passes staleOK"),
         ("if", "staleOK", [("sink", "serve", "e")],
          [("check", "e", 0, {"fresh": [("sink", "serve", "e")], "_": FAIL})]),
     ]),
     after=P("S5-422", src, snk422, cells, [
         ("read", "v", "topo_server"),
         ("store", "srv_cache", "v"),
         ("await", None),
         ("load", "e", "srv_cache"),
         ("check", "e", 0, {"fresh": [("sink", "serve", "e")], "_": FAIL}),   # TTL 0
     ]),
     faulty=("main", "sink", ("serve", "e")), use=("main", "sink", ("serve", "e")),
     note="cacheTTL = 0, the configuration the fix concerns; '_' is: wait for the refresh "
          "or return the last error")

snk421 = {"serve": Sink(require_ms=1_000, max_ms=0),               # cacheTTL default 1 s
          "serve_stale_ok": Sink(require_ms=3_000, max_ms=0)}      # the fix's bound
case(id="S5-421", order=421, part="T", label="T", project="vitessio/vitess",
     issue=GH + "vitessio/vitess/commit/356a160183",
     commit=GH + "vitessio/vitess/commit/356a160183c0466804dfb6bb100929a502a1923a",
     title="stale-OK callers get cached topology of any age after the TTL expires",
     technique="check added (age bound)",
     before=P("S5-421", src, snk421, cells, [
         ("read", "v", "topo_server"),
         ("store", "srv_cache", "v"),
         ("await", None),
         ("load", "e", "srv_cache"),
         ("derive", "staleOK", [], "caller passes staleOK"),
         ("if", "staleOK", [("sink", "serve_stale_ok", "e")],
          [("check", "e", 1_000, {"fresh": [("sink", "serve", "e")], "_": FAIL})]),
     ]),
     after=P("S5-421", src, snk421, cells, [
         ("read", "v", "topo_server"),
         ("store", "srv_cache", "v"),
         ("await", None),
         ("load", "e", "srv_cache"),
         ("derive", "staleOK", [], "caller passes staleOK"),
         ("if", "staleOK",
          [("check", "e", 3_000, {"fresh": [("sink", "serve_stale_ok", "e")], "_": FAIL})],
          [("check", "e", 1_000, {"fresh": [("sink", "serve", "e")], "_": FAIL})]),
     ]),
     faulty=("main", "sink", ("serve_stale_ok", "e")),
     use=("main", "sink", ("serve_stale_ok", "e")),
     note="bounds from the flag defaults (1 s, 1 s); the stale-OK bound is the fix's own "
          "TTL + 2 x refresh, as study 4 took Consul's bound from its fix")

# ---------------------------------------------------------------------------
# #480 istio/istio 6bbb8519: istio-cni keeps using a service-account token after it expires
# ---------------------------------------------------------------------------
# cni/pkg/install/install.go (parent): install() reads the token once
#   (readServiceAccountToken) and writes it into the kubeconfig the CNI plugin uses for API
#   calls; Run then loops in sleepCheckInstall, reinstalling only when watched CNI files change.
#   Bound service-account tokens expire (one hour, per the commit message), so the plugin's API
#   calls use an expired token.
# fix: watchSAToken re-reads the token file every minute and, if it changed, signals
#   fileModified, which makes Run reinstall (new kubeconfig with the new token).
src = {"sa_token_file": Source(clock="mono", max_ms=None)}
snk = {"plugin_api_call": Sink(require_ms=3_600_000, max_ms=None)}  # token lifetime, 1 h
cells = {"kubeconfig": Cell(frozenset({"Expired"}))}
case(id="S5-480", order=480, part="T", label="T", project="istio/istio",
     issue=GH + "istio/istio/issues/38077",
     commit=GH + "istio/istio/commit/6bbb8519b98a578cbbed657916417b7a440962db",
     title="CNI kubeconfig keeps a service-account token read once at install",
     technique="other: re-read periodically",
     before=P("S5-480", src, snk, cells, [
         ("read", "tok", "sa_token_file"),
         ("store", "kubeconfig", "tok"),             # createKubeconfigFile
         ("loop", [
             ("await", None),                        # sleepCheckInstall
             ("load", "k", "kubeconfig"),            # the CNI plugin, on a pod event
             ("sink", "plugin_api_call", "k"),
         ]),
     ]),
     after=None,
     after_status="fix not expressible: it bounds the token's age by re-reading the file every "
                  "minute and rewriting the kubeconfig, while the action is taken later by "
                  "another program (the CNI plugin) from that file; whether the token is still "
                  "valid then depends on the kubelet's rotation schedule, outside the program. "
                  "No check precedes the action in either version (CONVERSION.md C8)",
     faulty=("main", "load", "k"), use=("main", "sink", ("plugin_api_call", "k")))

# ---------------------------------------------------------------------------
# #520 temporalio/temporal 81535bfb: cancel dispatched from a finished attempt's StartedClock
# ---------------------------------------------------------------------------
# service/history (parent): when an activity attempt starts, ActivityInfo.StartedClock is set
#   (recordactivitytaskstarted). UpdateActivityInfoForRetries and the pause paths clear
#   StartedEventId, StartVersion, RequestId, StartedTime, but not StartedClock. During retry
#   back-off, handleCommandRequestCancelActivity sees StartedClock != nil and dispatches a cancel
#   command to the worker for an attempt that is no longer running.
# fix: ClearActivityStartedState also clears StartedClock, on retry and on pause.
src = {"attempt_started": Source(**MSG)}                            # started event from matching
snk = {"dispatch_cancel": Sink(require_ms=0, max_ms=None)}         # default 0
cells = {"activity_info": Cell(frozenset({"Superseded"}))}
case(id="S5-520", order=520, part="T", label="T", project="temporalio/temporal",
     issue=GH + "temporalio/temporal/pull/10232",
     commit=GH + "temporalio/temporal/commit/81535bfb50f3d7f3885706c709bdfa46e8feb29c",
     title="cancel command dispatched from the StartedClock of an attempt in retry back-off",
     technique="other: discard the per-attempt observation when the attempt ends",
     before=P("S5-520", src, snk, cells, [
         ("read", "sc", "attempt_started"),
         ("store", "activity_info", "sc"),           # ai.StartedClock
         ("derive", "retried", [], "attempt failed or paused"),
         ("if", "retried", [("await", None)], []),   # retry back-off; StartedClock kept
         ("load", "c", "activity_info"),
         ("derive", "has", ["c"], "StartedClock != nil"),
         ("if", "has", [("sink", "dispatch_cancel", "c")], []),
     ]),
     after=P("S5-520", src, snk, cells, [
         ("read", "sc", "attempt_started"),
         ("store", "activity_info", "sc"),
         ("derive", "retried", [], "attempt failed or paused"),
         ("if", "retried", [("const", "nil", None),           # ClearActivityStartedState
                            ("store", "activity_info", "nil"),
                            ("await", None)], []),
         ("load", "c", "activity_info"),
         ("derive", "has", ["c"], "StartedClock != nil"),
         ("if", "has", [("sink", "dispatch_cancel", "c")], []),
     ]),
     faulty=("main", "store", "activity_info"),
     use=("main", "sink", ("dispatch_cancel", "c")),
     note="the cleared field is a timeless constant; on the path where it was cleared the "
          "real code does not reach the sink (StartedClock == nil), which the model cannot "
          "express (it does not track values), so the sink stays reachable on that path")

# ---------------------------------------------------------------------------
# #525 apache/pulsar 21a142a6: load manager keeps splitting a bundle that no longer exists
# ---------------------------------------------------------------------------
# pulsar-broker/.../ModularLoadManagerImpl.java checkNamespaceBundleSplit (parent): for each
#   bundle chosen from loadData (built from load reports), calls splitNamespaceBundle (admin
#   call with a timeout) and only after it returns removes the bundle from loadData. When the
#   call times out although the split happened, the old bundle stays in loadData and is chosen
#   again on the next run; the split fails (ZK bad version), again leaving it.
# fix: remove the bundle's load data before calling split; the next load report re-adds it if
#   the split did not happen.
src = {"load_report": Source(**MSG)}
snk = {"split_bundle": Sink(require_ms=0, max_ms=None)}            # default 0
cells = {"load_data": Cell(frozenset({"Superseded"}))}
case(id="S5-525", order=525, part="T", label="T", project="apache/pulsar",
     issue=GH + "apache/pulsar/pull/7065",
     commit=GH + "apache/pulsar/commit/21a142a62a3b9d02b95a2f8f4b89c3fe53aae564",
     title="bundle kept in load data after a timed-out split is split again",
     technique="other: drop the observation before the slow call",
     before=P("S5-525", src, snk, cells, [
         ("read", "b", "load_report"),
         ("store", "load_data", "b"),
         ("loop", [
             ("load", "x", "load_data"),             # bundle chosen for splitting
             ("sink", "split_bundle", "x"),          # may time out after succeeding
             ("derive", "ok", [], "split call returned without error"),
             ("if", "ok", [("const", "gone", None), ("store", "load_data", "gone")], []),
             ("await", None),                        # next checkNamespaceBundleSplit run
         ]),
     ]),
     after=P("S5-525", src, snk, cells, [
         ("read", "b", "load_report"),
         ("store", "load_data", "b"),
         ("loop", [
             ("load", "x", "load_data"),
             ("const", "gone", None), ("store", "load_data", "gone"),   # removed first
             ("sink", "split_bundle", "x"),
             ("await", None),
             ("read", "b2", "load_report"),          # next report re-adds it if not split
             ("store", "load_data", "b2"),
         ]),
     ]),
     faulty=("main", "sink", ("split_bundle", "x")),
     use=("main", "sink", ("split_bundle", "x")),
     note="as #520, the removed entry is a timeless constant; the model does not track that "
          "a removed bundle is not chosen")


# ===========================================================================
# PART V
# ===========================================================================
NOT_V01_PRE = ("fix not expressible (METHOD 5.3): a conditional write; v0.1 has no precondition, "
               "and no registered v0.2 requirement applies to this write, so the v0.2 and v0.3 "
               "forms are the v0.1 program (CONVERSION.md C1, C9)")

# ---------------------------------------------------------------------------
# #8 kubernetes/kubernetes 8d19c000: vSphere GetNode answers "no VM" from its own cache
# ---------------------------------------------------------------------------
# staging/.../legacy-cloud-providers/vsphere/nodemanager.go GetNode (parent): looks up
#   nm.registeredNodes (filled from node informer events); if absent returns
#   vclib.ErrNoVMFound.
# fix: if absent, try the node lister, then the API server (Nodes().Get); return not found only
#   if both say not found.
# Scope (C5): the fix concerns the not-found answer; the found path is unchanged and left out.
src = {"registered_nodes": Source(**CACHE),
       "node_lister": Source(**CACHE),
       "api_server": Source(clock="mono", max_ms=None)}
snk = {"return_not_found": Sink(require_ms=0, max_ms=None)}        # default 0
case(id="S5-8", order=8, part="V", label="V", project="kubernetes/kubernetes",
     issue=GH + "kubernetes/kubernetes/commit/8d19c0002b",
     commit=GH + "kubernetes/kubernetes/commit/8d19c0002bb0b05744a21b997bf7ee3095024d25",
     title="vSphere provider reports a node as missing because its own cache has not seen it",
     technique="re-read before acting",
     before=P("S5-8", src, snk, {}, [
         ("read", "n", "registered_nodes"),
         ("derive", "miss", ["n"], "node == nil"),
         ("if", "miss", [("sink", "return_not_found", "n")], []),   # ErrNoVMFound
     ]),
     after=P("S5-8", src, snk, {}, [
         ("read", "n", "registered_nodes"),
         ("derive", "miss", ["n"], "node == nil"),
         ("if", "miss", [
             ("read", "l", "node_lister"),
             ("derive", "miss2", ["l"], "IsNotFound"),
             ("if", "miss2", [
                 ("read", "a", "api_server"),        # Nodes().Get
                 ("derive", "miss3", ["a"], "IsNotFound"),
                 ("if", "miss3", [
                     ("check", "a", 0, {"fresh": [("sink", "return_not_found", "a")],
                                        "_": FAIL})], []),
             ], []),
         ], []),
     ]),
     faulty=("main", "sink", ("return_not_found", "n")),
     use=("main", "sink", ("return_not_found", "n")),
     note="re-read before acting written as read + check (study 4 CONVERSION)")

# ---------------------------------------------------------------------------
# #12 kubernetes/kubernetes 7bcc3e00: DeltaFIFO.Replace reports a superseded object as deleted
# ---------------------------------------------------------------------------
# staging/src/k8s.io/client-go/tools/cache/delta_fifo.go Replace (parent): for keys in
#   knownObjects but not in the new list, queues DeletedFinalStateUnknown{k, obj} with obj from
#   knownObjects.GetByKey(k), although a newer object with the same key (re-created, B) may
#   already be queued in f.items; the client is told A was deleted after being given B.
# fix: first, for queued keys not in the list, use the newest queued object; knownObjects only
#   for keys with nothing queued.
src = {"known_objects": Source(**CACHE),                           # the indexer
       "queued_items": Source(**CACHE)}                            # the FIFO's own queue
snk = {"deliver_deleted": Sink(require_ms=0, max_ms=None)}         # default 0
case(id="S5-12", order=12, part="V", label="V", project="kubernetes/kubernetes",
     issue=GH + "kubernetes/kubernetes/commit/7bcc3e00fc",
     commit=GH + "kubernetes/kubernetes/commit/7bcc3e00fc28b2548886d04639a2e352ab37fb55",
     title="Replace reports the older object as deleted although a newer one is queued",
     technique="other: take the newest queued version",
     before=P("S5-12", src, snk, {}, [
         ("read", "old", "known_objects"),
         ("sink", "deliver_deleted", "old"),         # DeletedFinalStateUnknown{k, A}
     ]),
     after=P("S5-12", src, snk, {}, [
         ("read", "q", "queued_items"),
         ("derive", "queued", ["q"], "len(f.items[k]) > 0"),
         ("if", "queued", [("sink", "deliver_deleted", "q")],      # newest queued (B)
          [("read", "old", "known_objects"), ("sink", "deliver_deleted", "old")]),
     ]),
     faulty=("main", "read", "old"), use=("main", "sink", ("deliver_deleted", "old")),
     note="both views are caches of the API server; the fix takes the newer view and adds no "
          "check, so it is written without one")

# ---------------------------------------------------------------------------
# #31 kubernetes/kubernetes b2c39798: DRA controller acts on its informer's copy of a claim
# ---------------------------------------------------------------------------
# staging/src/k8s.io/dynamic-resource-allocation/controller/controller.go syncKey (parent):
#   claim from claimLister (informer). Right after the controller updated the claim, the
#   informer still has the old version; the controller may try to allocate again, and the
#   following update fails with a conflict.
# fix: read through cache.NewIntegerResourceVersionMutationCache(informer, ..., 60s), which
#   returns the controller's own updated copy until the informer catches up.
src = {"claim_informer": Source(**CACHE),
       "claim_mutation_cache": Source(**CACHE)}
snk = {"allocate_and_update": Sink(require_ms=0, max_ms=None)}     # default 0
case(id="S5-31", order=31, part="V", label="V", project="kubernetes/kubernetes",
     issue=GH + "kubernetes/kubernetes/commit/b2c39798f4",
     commit=GH + "kubernetes/kubernetes/commit/b2c39798f4cbf432547d70c30b7c2ea9a86c060d",
     title="right after updating a claim, the controller decides from the informer's old copy",
     technique="other: keep the controller's own written copy (mutation cache)",
     before=P("S5-31", src, snk, {}, [
         ("read", "c", "claim_informer"),
         ("sink", "allocate_and_update", "c"),
     ]),
     after=P("S5-31", src, snk, {}, [
         ("read", "c", "claim_mutation_cache"),
         ("sink", "allocate_and_update", "c"),
     ]),
     faulty=("main", "read", "c"), use=("main", "sink", ("allocate_and_update", "c")),
     note="the claim update carries a resourceVersion (conflict on mismatch), in both "
          "versions; no registered v0.2 requirement applies to an allocation update (C1)")

# ---------------------------------------------------------------------------
# #17 apache/kafka d46781d4 (KAFKA-15221): fetch from before a follower's reboot updates replica state
# ---------------------------------------------------------------------------
# core/.../cluster/Partition.scala updateFollowerFetchState -> Replica.updateFetchState
#   (parent) records the fetch offset and the fetch's brokerEpoch with no comparison; a fetch
#   sent before the follower rebooted (old broker epoch) can make it look caught up, and the
#   ISR expansion's two eligibility checks and its AlterPartition read the replica state
#   separately.
# fix: Replica.updateFetchStateOrThrow (under leaderIsrUpdateLock) throws
#   NotLeaderOrFollowerException when the metadata cache's alive broker epoch is newer than the
#   fetch's; the ISR expansion uses one replica state.
# Scope (C5): the fetch-state update the fix guards.
src = {"follower_fetch": Source(**MSG),
       "metadata_cache_epoch": Source(clock="mono", max_ms=0)}
snk = {"update_fetch_state": Sink(require_ms=0, max_ms=0)}         # default 0
# v0.2: the broker epoch is the follower's incarnation (a new one at every registration);
# the fetch names the follower incarnation it came from. Inc fits (C1).
src2 = {"follower": ObjSource(fields=(), has_ts=False, max_ms=None),
        "registration": ObjSource(fields=(), has_ts=False, max_ms=0)}
acts2 = {"update_fetch_state": Act(require=frozenset({"inc"}), effect="update", max_ms=0)}
case(id="S5-17", order=17, part="V", label="V", project="apache/kafka",
     issue="https://issues.apache.org/jira/browse/KAFKA-15221",
     commit=GH + "apache/kafka/commit/d46781d4db3f9330c64a01078b96637f75a02419",
     title="fetch sent before the follower rebooted updates its replica state",
     technique="check added",
     before=P("S5-17", src, snk, {}, [
         ("read", "f", "follower_fetch"),
         ("sink", "update_fetch_state", "f"),
     ]),
     after=P("S5-17", src, snk, {}, [
         ("read", "f", "follower_fetch"),
         ("check", "f", 0, {                         # cached broker epoch > fetch's: throw
             "fresh": [("sink", "update_fetch_state", "f")],
             "Superseded": FAIL, "Expired": FAIL, "Unknown": FAIL}),
     ]),
     faulty=("main", "sink", ("update_fetch_state", "f")),
     use=("main", "sink", ("update_fetch_state", "f")),
     before_v02=P("S5-17", src2, acts2, {}, [
         ("get", "fo", "follower"),
         ("field", "st", "fo", "uid"),
         ("act", "update_fetch_state", "st", "fo", None),
     ]),
     after_v02=P("S5-17", src2, acts2, {}, [
         ("get", "fo", "follower"),
         ("get", "rg", "registration"),
         ("field", "e1", "fo", "uid"),
         ("field", "e2", "rg", "uid"),
         ("derive", "same", ["e1", "e2"], "cached epoch not newer than fetch epoch"),
         ("if", "same", [("act", "update_fetch_state", "e1", "fo", None)], FAIL),
     ]),
     v02_form="v0.2 objects (broker epoch as the follower's incarnation; Inc)",
     faulty_v02=("main", "act", ("update_fetch_state", "fo")),
     use_v02=("main", "act", ("update_fetch_state", "fo")),
     note="the epoch comparison is modelled as the Superseded reason in v0.1, and as a "
          "comparison of the two views' incarnations in v0.2")

# ---------------------------------------------------------------------------
# #18 apache/kafka 6d762480: new leader keeps a log start offset whose data the old leader deleted
# ---------------------------------------------------------------------------
# core/.../log/remote/RemoteLogManager.java RLMTask (parent): on becoming leader only the copied
#   offset is refreshed (maybeUpdateReadOffset); the log start offset stays the one the replica
#   had as a follower, while the old leader already deleted that data from remote storage.
# fix: maybeUpdateLogStartOffsetOnBecomingLeader: findLogStartOffset from remote storage
#   (listRemoteLogSegments by leader epoch) and updateRemoteLogStartOffset, once per leadership.
src = {"local_log_start_offset": Source(**MSG),
       "remote_storage": Source(clock="mono", max_ms=None)}
snk = {"serve_from_start_offset": Sink(require_ms=0, max_ms=None)}  # default 0
case(id="S5-18", order=18, part="V", label="V", project="apache/kafka",
     issue="https://issues.apache.org/jira/browse/KAFKA-15351",
     commit=GH + "apache/kafka/commit/6d762480c94d826a434eaa7b7688e22d92b28072",
     title="after failover the leader advertises a start offset whose remote data is gone",
     technique="re-read before acting",
     before=P("S5-18", src, snk, {}, [
         ("read", "lso", "local_log_start_offset"),  # set while it was a follower
         ("await", None),                            # becomes leader
         ("sink", "serve_from_start_offset", "lso"),
     ]),
     after=P("S5-18", src, snk, {}, [
         ("read", "lso", "local_log_start_offset"),
         ("await", None),
         ("read", "r", "remote_storage"),            # findLogStartOffset
         ("check", "r", 0, {"fresh": [("sink", "serve_from_start_offset", "r")],
                            "_": FAIL}),
     ]),
     faulty=("main", "sink", ("serve_from_start_offset", "lso")),
     use=("main", "sink", ("serve_from_start_offset", "lso")),
     note="re-read before acting written as read + check (study 4 CONVERSION)")

# ---------------------------------------------------------------------------
# #24 apache/kafka adacfea2: Connect applies a delayed status record of an earlier generation
# ---------------------------------------------------------------------------
# connect/.../storage/KafkaStatusBackingStore.java readTaskStatus (parent): every status
#   record read from the status topic replaces the cached status of the task.
# fix: ignore an UNASSIGNED record when the cached status is RUNNING with a generation >= the
#   record's.
src = {"status_topic_record": Source(**MSG)}
snk = {"update_task_status": Sink(require_ms=0, max_ms=None)}      # default 0
case(id="S5-24", order=24, part="V", label="V", project="apache/kafka",
     issue="https://issues.apache.org/jira/browse/KAFKA-12525",
     commit=GH + "apache/kafka/commit/adacfea2d6c133c9bb2a7ac3891dc69eb6f91e03",
     title="delayed UNASSIGNED record of an earlier generation replaces a RUNNING status",
     technique="check added",
     before=P("S5-24", src, snk, {}, [
         ("read", "st", "status_topic_record"),
         ("sink", "update_task_status", "st"),
     ]),
     after=P("S5-24", src, snk, {}, [
         ("read", "st", "status_topic_record"),
         ("check", "st", 0, {"fresh": [("sink", "update_task_status", "st")],
                             "Superseded": [],      # ignore the stale status
                             "Expired": [("sink", "update_task_status", "st")],
                             "Unknown": [("sink", "update_task_status", "st")]}),
     ]),
     faulty=("main", "sink", ("update_task_status", "st")),
     use=("main", "sink", ("update_task_status", "st")),
     note="the generation comparison is modelled as the Superseded reason; records that are "
          "not detected as stale are applied as before, as the fix does")

# ---------------------------------------------------------------------------
# #206 argoproj/argo-cd ab571eff: operation state written over a Terminating request
# ---------------------------------------------------------------------------
# controller/appcontroller.go processRequestedAppOperation (parent): for a Running operation it
#   re-GETs the application and, if the phase is Terminating, keeps it; then setOperationState
#   patches /status/operationState unconditionally (JSON patch "add"). A terminate request made
#   after that GET is overwritten.
# fix: setOperationStateIfPhase adds a JSON-patch "test" of the expected phase (a conditional
#   patch); if the server rejects it (Invalid), it re-GETs, keeps Terminating and patches again.
src = {"app_api_get": Source(clock="mono", max_ms=None)}
snk = {"patch_operation_state": Sink(require_ms=0, max_ms=None)}   # default 0
case(id="S5-206", order=206, part="V", label="V", project="argoproj/argo-cd",
     issue=GH + "argoproj/argo-cd/pull/30293",
     commit=GH + "argoproj/argo-cd/commit/ab571eff8b6192d9ddef82cf892ae2ce4c9dcafc",
     title="controller overwrites a terminate request with a running operation state",
     technique="conditional write",
     before=P("S5-206", src, snk, {}, [
         ("read", "fresh", "app_api_get"),           # freshApp
         ("derive", "state", ["fresh"], "keep Terminating if set"),
         ("sink", "patch_operation_state", "state"),
     ]),
     after=None, after_status=NOT_V01_PRE,
     faulty=("main", "sink", ("patch_operation_state", "state")),
     use=("main", "sink", ("patch_operation_state", "state")),
     note="the fix has the shape act, observe the refusal, refresh, retry; its refusal is a "
          "JSON-patch test on a field value, which no v0.3 server check (age, inc) covers (C9)")

# ---------------------------------------------------------------------------
# #209 argoproj/argo-cd f1a05217: stale cached manifests returned instead of the CMP result
# ---------------------------------------------------------------------------
# reposerver/repository/repository.go GenerateManifest (parent): cacheFn sets `res` from
#   getManifestCacheEntry even when it reports a miss; the operation then starts generation in
#   the CMP server (tarDoneCh) and, because res != nil, the code skips receiving the CMP
#   response and returns the old cached response.
# fix: when tarDone fired, always receive the CMP result (responseCh or errCh).
src = {"manifest_cache": Source(**CACHE),
       "cmp_generation": Source(clock="mono", max_ms=None)}
snk = {"return_manifests": Sink(require_ms=0, max_ms=None)}        # default 0
case(id="S5-209", order=209, part="V", label="V", project="argoproj/argo-cd",
     issue=GH + "argoproj/argo-cd/issues/29870",
     commit=GH + "argoproj/argo-cd/commit/f1a052174809948c67eab2d43c95d45963627f31",
     title="a cache miss leaves an old cached response that is returned instead of the new one",
     technique="other: always take the fresh result over the earlier cache read",
     before=P("S5-209", src, snk, {}, [
         ("read", "res", "manifest_cache"),          # cacheFn: res = resp (even on a miss)
         ("derive", "hit", ["res"], "cache hit"),
         ("if", "hit", [("sink", "return_manifests", "res")],
          [("sink", "return_manifests", "res")]),    # tarConcluded && res != nil: res kept
     ]),
     after=P("S5-209", src, snk, {}, [
         ("read", "res", "manifest_cache"),
         ("derive", "hit", ["res"], "cache hit"),
         ("if", "hit", [("sink", "return_manifests", "res")],
          [("read", "g", "cmp_generation"),         # <-promise.responseCh
           ("check", "g", 0, {"fresh": [("sink", "return_manifests", "g")], "_": FAIL})]),
     ]),
     faulty=("main", "sink", ("return_manifests", "res")),
     use=("main", "sink", ("return_manifests", "res")),
     note="the cache-hit path is unchanged by the fix and kept as written; the fresh result "
          "is written as read + check (study 4 CONVERSION)")

# ---------------------------------------------------------------------------
# #211 argoproj/argo-cd 102ff9f1: GRPCRoute health from conditions of an older generation
# ---------------------------------------------------------------------------
# resource_customizations/gateway.networking.k8s.io/GRPCRoute/health.lua (parent): health is
#   decided from status.parents[].conditions regardless of their observedGeneration.
# fix: isParentGenerationObserved skips parents whose conditions' observedGeneration differs
#   from metadata.generation; without a current parent the route is not reported Healthy.
src = {"route_live_state": Source(**CACHE)}
snk = {"report_health": Sink(require_ms=0, max_ms=None)}           # default 0
case(id="S5-211", order=211, part="V", label="V", project="argoproj/argo-cd",
     issue=GH + "argoproj/argo-cd/issues/28086",
     commit=GH + "argoproj/argo-cd/commit/102ff9f1982bab8d60d3d3fcb5d73b9e34eb7af0",
     title="route reported healthy from conditions written for an older generation",
     technique="check added",
     before=P("S5-211", src, snk, {}, [
         ("read", "st", "route_live_state"),
         ("sink", "report_health", "st"),
     ]),
     after=P("S5-211", src, snk, {}, [
         ("read", "st", "route_live_state"),
         ("check", "st", 0, {"fresh": [("sink", "report_health", "st")],
                             "Superseded": [("const", "p", "Progressing"),
                                            ("sink", "report_health", "p")],
                             "Expired": [("sink", "report_health", "st")],
                             "Unknown": [("sink", "report_health", "st")]}),
     ]),
     faulty=("main", "sink", ("report_health", "st")),
     use=("main", "sink", ("report_health", "st")),
     note="observedGeneration != generation is modelled as the Superseded reason; conditions "
          "without observedGeneration are accepted as before (the Lua accepts them)")

# ---------------------------------------------------------------------------
# #216 istio/istio 99cf50db: global collections built from a remote cluster's previous generation
# ---------------------------------------------------------------------------
# pilot/pkg/serviceregistry/ambient (parent): per-cluster collections are fetched with
#   krt.FetchOne(ctx, gateways, FilterIndex(byCluster, c.ID())), which can return the collection
#   of the previous generation of the cluster (before a remote secret update), cached.
# fix: multicluster.FetchClusterCollection returns only a collection whose metadata has the
#   same cluster generation; the previous global result is kept until it is ready.
src = {"cluster_collection": Source(**CACHE)}
snk = {"build_global": Sink(require_ms=0, max_ms=None)}            # default 0
case(id="S5-216", order=216, part="V", label="V", project="istio/istio",
     issue=GH + "istio/istio/pull/63053",
     commit=GH + "istio/istio/commit/99cf50db67e9d46eae7279e72ea5b79861bbf9de",
     title="global collections built from a remote cluster's previous-generation collections",
     technique="check added",
     before=P("S5-216", src, snk, {}, [
         ("read", "cc", "cluster_collection"),
         ("sink", "build_global", "cc"),
     ]),
     after=P("S5-216", src, snk, {}, [
         ("read", "cc", "cluster_collection"),
         ("check", "cc", 0, {"fresh": [("sink", "build_global", "cc")],
                             "Superseded": [],      # keep the previous result
                             "Expired": [("sink", "build_global", "cc")],
                             "Unknown": [("sink", "build_global", "cc")]}),
     ]),
     faulty=("main", "sink", ("build_global", "cc")),
     use=("main", "sink", ("build_global", "cc")),
     note="the generation comparison is modelled as the Superseded reason")

# ---------------------------------------------------------------------------
# #217 istio/istio 5422e8ac: endpoint locality kept after the node is relabelled
# ---------------------------------------------------------------------------
# pilot/pkg/serviceregistry/kube/controller/controller.go (parent): an endpoint's locality is
#   computed from its node's labels when the pod is processed; onNodeEvent ignores label
#   changes, so the endpoints keep the old locality until the pod changes.
# fix: on a node update with a changed locality (or a node add after sync), onNodeLocalityChange
#   recomputes the endpoints of the pods on that node (podsByNode index).
src = {"node_labels": Source(**CACHE)}
snk = {"push_endpoints": Sink(require_ms=0, max_ms=None)}          # default 0
case(id="S5-217", order=217, part="V", label="V", project="istio/istio",
     issue=GH + "istio/istio/pull/62985",
     commit=GH + "istio/istio/commit/5422e8ac8687af5acf111c7b8c678d7233be4ba8",
     title="endpoint locality from node labels kept after the node is relabelled",
     technique="other: recompute on change",
     before=P("S5-217", src, snk, {}, [
         ("read", "n", "node_labels"),
         ("derive", "loc", ["n"], "nodeLocality"),
         ("await", None),                            # node relabelled
         ("sink", "push_endpoints", "loc"),
     ]),
     after=P("S5-217", src, snk, {}, [
         ("read", "n", "node_labels"),
         ("derive", "loc", ["n"], "nodeLocality"),
         ("await", None),
         ("read", "n2", "node_labels"),              # onNodeLocalityChange
         ("check", "n2", 0, {"fresh": [("derive", "loc2", ["n2"], "nodeLocality"),
                                       ("sink", "push_endpoints", "loc2")],
                             "_": FAIL}),
     ]),
     faulty=("main", "derive", "loc"), use=("main", "sink", ("push_endpoints", "loc")),
     note="recomputation on change written as read + check (study 4 #73, #107)")

# ---------------------------------------------------------------------------
# #218 istio/istio 8d670202: EDS from the live index with SANs from the push's snapshot
# ---------------------------------------------------------------------------
# pilot/pkg/xds/eds.go buildEndpoints (parent): an in-flight full push builds CDS (with the SAN
#   list) from its PushContext snapshot but EDS from the live EndpointIndex; endpoints that
#   switched to a new service account are sent with the old SAN list.
# fix: EndpointBuilder.HasUnknownIdentity: skip such clusters in this push (the service account
#   change triggers a full push); the EDS cache key includes the push's service accounts.
src = {"push_context": Source(**MSG),
       "endpoint_index": Source(clock="mono", max_ms=0)}           # live, in process
snk = {"send_eds": Sink(require_ms=0, max_ms=None)}                # default 0
case(id="S5-218", order=218, part="V", label="V", project="istio/istio",
     issue=GH + "istio/istio/pull/62767",
     commit=GH + "istio/istio/commit/8d6702022d65f4d56e6cef676c3807091a6406cb",
     title="EDS with identities missing from the SAN list of the push's snapshot",
     technique="check added",
     before=P("S5-218", src, snk, {}, [
         ("read", "pc", "push_context"),
         ("read", "ep", "endpoint_index"),
         ("derive", "eds", ["pc", "ep"], "EDS for clusters whose CDS came from pc"),
         ("sink", "send_eds", "eds"),
     ]),
     after=P("S5-218", src, snk, {}, [
         ("read", "pc", "push_context"),
         ("read", "ep", "endpoint_index"),
         ("check", "pc", 0, {                        # HasUnknownIdentity: skip this cluster
             "fresh": [("derive", "eds", ["pc", "ep"], "EDS"),
                       ("sink", "send_eds", "eds")],
             "Superseded": [],
             "Expired": [("derive", "eds", ["pc", "ep"], "EDS"), ("sink", "send_eds", "eds")],
             "Unknown": [("derive", "eds", ["pc", "ep"], "EDS"), ("sink", "send_eds", "eds")]}),
     ]),
     faulty=("main", "sink", ("send_eds", "eds")), use=("main", "sink", ("send_eds", "eds")),
     note="'endpoints use an identity not in this push's SAN list' is modelled as the "
          "Superseded reason of the push context")

# ---------------------------------------------------------------------------
# #237 apache/pulsar 1483e7cf: namespace policy update writes back an earlier copy
# ---------------------------------------------------------------------------
# pulsar-broker/.../admin/impl/NamespacesBase.java (parent), e.g. internalSetRetention: policies
#   = getPolicies(ns) (metadata cache), change one field, setPolicies(ns, p -> policies): the
#   update function ignores the current value p, so changes made since the read are lost.
# fix: updatePolicies(ns, policies -> {...}) applies the change to the current value inside the
#   metadata store's read-modify-update (version-checked, retried on BadVersion).
src = {"policies_cache": Source(**CACHE)}
snk = {"set_policies": Sink(require_ms=0, max_ms=None)}            # default 0
case(id="S5-237", order=237, part="V", label="V", project="apache/pulsar",
     issue=GH + "apache/pulsar/pull/27624",
     commit=GH + "apache/pulsar/commit/1483e7cfa80c98ef23785bed790636e0d61cb98a",
     title="namespace policy update writes back the copy it read, losing concurrent changes",
     technique="conditional write",
     before=P("S5-237", src, snk, {}, [
         ("read", "pol", "policies_cache"),
         ("derive", "new", ["pol"], "set one field"),
         ("sink", "set_policies", "new"),            # setPolicies(ns, p -> policies)
     ]),
     after=None, after_status=NOT_V01_PRE,
     faulty=("main", "sink", ("set_policies", "new")),
     use=("main", "sink", ("set_policies", "new")))

# ---------------------------------------------------------------------------
# #238 apache/pulsar fb8916a2: point reads bounded by an older read-only ledger's inventory
# ---------------------------------------------------------------------------
# managed-ledger/.../impl/cache/ReadEntryUtils.java readAsync (parent): a read through a shared
#   entry cache is bounded by the managed ledger's inventory (getOptionalLedgerInfo) or, for a
#   handle outside it, by the handle's LAC; the cache may belong to an older read-only instance
#   whose inventory predates the ledger, and an open handle's piggyback LAC lags, so reads of
#   published positions fail.
# fix: for a ReadOnlyManagedLedgerImpl point read: if the handle is closed, readAsync (final
#   LAC); otherwise readUnconfirmedAsync (no bound from the inventory or the piggyback LAC).
src = {"inventory_or_lac": Source(**CACHE),
       "bookie_read": Source(clock="mono", max_ms=None)}
snk = {"decide_read": Sink(require_ms=0, max_ms=None)}             # default 0
case(id="S5-238", order=238, part="V", label="V", project="apache/pulsar",
     issue=GH + "apache/pulsar/pull/27223",
     commit=GH + "apache/pulsar/commit/fb8916a266f8ed64203eb2e0241efe0e37307762",
     title="read of a published position refused by an older instance's inventory or LAC",
     technique="other: read without the stale bound",
     before=P("S5-238", src, snk, {}, [
         ("read", "b", "inventory_or_lac"),
         ("sink", "decide_read", "b"),               # read refused beyond the bound
     ]),
     after=P("S5-238", src, snk, {}, [
         ("derive", "closed", [], "handle.isClosed()"),
         ("if", "closed",
          [("const", "lac", "final LAC"),            # a closed ledger's LAC never changes
           ("sink", "decide_read", "lac")],
          [("read", "e", "bookie_read"),             # readUnconfirmedAsync
           ("check", "e", 0, {"fresh": [("sink", "decide_read", "e")], "_": FAIL})]),
     ]),
     faulty=("main", "read", "b"), use=("main", "sink", ("decide_read", "b")),
     note="a closed ledger's last-add-confirmed is final, written as a timeless constant; the "
          "unconfirmed read is written as read + check (study 4 CONVERSION)")

# ---------------------------------------------------------------------------
# #239 apache/pulsar 2a4d1589: partition rejected using cached partitioned-topic metadata
# ---------------------------------------------------------------------------
# pulsar-broker/.../service/BrokerService.java (parent): topic loading compares the partition
#   index with the partition count from fetchPartitionedTopicMetadataAsync (cached); after the
#   topic was expanded the cache can be behind and the partition is rejected.
# fix: if index >= partitions, fetch the metadata again with refresh=true before rejecting.
src = {"partition_metadata_cache": Source(**CACHE),
       "partition_metadata_store": Source(clock="mono", max_ms=None)}
snk = {"reject_partition": Sink(require_ms=0, max_ms=None)}        # default 0
case(id="S5-239", order=239, part="V", label="V", project="apache/pulsar",
     issue=GH + "apache/pulsar/pull/27105",
     commit=GH + "apache/pulsar/commit/2a4d158948cb4bacb0d99be9520a83502427f962",
     title="partition of an expanded topic rejected using cached partition metadata",
     technique="re-read before acting",
     before=P("S5-239", src, snk, {}, [
         ("read", "md", "partition_metadata_cache"),
         ("derive", "bad", ["md"], "index >= partitions"),
         ("if", "bad", [("sink", "reject_partition", "md")], []),
     ]),
     after=P("S5-239", src, snk, {}, [
         ("read", "md", "partition_metadata_cache"),
         ("derive", "bad", ["md"], "index >= partitions"),
         ("if", "bad", [
             ("read", "md2", "partition_metadata_store"),    # refresh = true
             ("check", "md2", 0, {"fresh": [
                 ("derive", "bad2", ["md2"], "index >= partitions"),
                 ("if", "bad2", [("sink", "reject_partition", "md2")], [])],
                 "_": FAIL})], []),
     ]),
     faulty=("main", "sink", ("reject_partition", "md")),
     use=("main", "sink", ("reject_partition", "md")),
     note="re-read before acting written as read + check (study 4 CONVERSION)")
