"""Study 4: the 18 qualifying cases (SCREENING.md), each as `before` (the buggy logic, read
from the parent of the fix commit) and `after` (the project's fix), or `after=None` where the
fix is not expressible (METHOD 5.3, as study 3 section 5.4).

Written on 22 December 2026, before either checker or the simulator was run on any case.
Frozen in CASES.sha256. Conversion choices are in CONVERSION.md.

Each case has a v0.1 form (`before`, `after`) and a v0.2 form (`before_v02`, `after_v02`).
Where no v0.2 construct applies (no identity, version or monotone requirement in the case),
the v0.2 form is the v0.1 program, as in study 3 (v0.2 gives v0.1 programs the same meaning,
FORMAL-v0.2.md Theorem 2).

Markers (as in studies 1 to 3):
  faulty = (function, op, key): the statement the project's fix changed or replaces
  use    = (function, op, key): the statement that acted on the stale value
  key: the destination for read/derive/load/get/stamp_now; (sink, var) for sink;
       (act, target) for act. `faulty_v02` / `use_v02` where the v0.2 form differs.

Case numbers are the `order` column of matches.csv / candidates.csv.
"""
from rf.ir import Program, Fn, Source, Sink, Cell
from rf.ir2 import ObjSource, Act

GH = "https://github.com/"
FAIL = [("fail", "x")]
CASES = []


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
        kw.setdefault("v02_form", "same program as v0.1 (no registered v0.2 requirement applies; "
                                  "CONVERSION.md)")
    kw.setdefault("after_status_v02", "written")
    kw.setdefault("faulty_v02", kw["faulty"])
    kw.setdefault("use_v02", kw["use"])
    CASES.append(kw)


# ===========================================================================
# PART T
# ===========================================================================

# ---------------------------------------------------------------------------
# #110 hashicorp/consul 95f462d5 (parent 95f462d5^): servers rejoining with stale data
# ---------------------------------------------------------------------------
# A Consul server keeps the cluster's replicated raft state in its data_dir. If it is stopped
# and started again much later, it rejoins the cluster with that old state (agent/agent.go
# Start, parent: no check before joining Serf/Raft).
# fix: agent/agent.go persistServerMetadata writes time.Now().Unix() to
#     data_dir/server_metadata.json every hour while the server runs;
#     checkServerLastSeen at start: if the file is missing -> return nil (treated as a first
#     start, server proceeds); if IsLastSeenStale(server_rejoin_age_max) -> refuse to start;
#     IsLastSeenStale = lastSeen.Before(now - maxAge), so a last-seen time in the future is
#     not stale and the server proceeds.
#     server_rejoin_age_max default "168h" (agent/config/default.go), minimum 6h (docs).
src = {
    # the replicated raft state, current while the server runs; the time the fix records is
    # this host's wall clock (time.Now().Unix()); no skew is stated by the project (0 declared)
    "raft_state": Source(clock="wall", skew_ms=0, max_ms=None),
}
# rejoining Serf/Raft and serving with the stored state: the project's bound is
# server_rejoin_age_max, default 168h = 604,800,000 ms
snk = {"rejoin": Sink(require_ms=604_800_000, max_ms=None)}
# data_dir: Unknown because state written by versions before the fix has no last-seen file
cells = {"data_dir": Cell(frozenset({"Expired", "Unknown", "Future"}))}
case(id="S4-110", order=110, part="T", label="T", project="hashicorp/consul",
     issue=GH + "hashicorp/consul/pull/17171",
     commit=GH + "hashicorp/consul/commit/95f462d5f10571494760b7e64478846dc8741806",
     title="server offline for a long time rejoins the cluster with its stored, old state",
     technique="check added (age bound)",
     before=P("S4-110", src, snk, cells, [
         ("read", "st", "raft_state"),        # state replicated while the server runs
         ("store", "data_dir", "st"),         # kept in data_dir (raft.db, snapshots)
         ("await", None),                     # server stopped; restarted after any time
         ("load", "s", "data_dir"),           # Start: the server opens its data_dir
         ("sink", "rejoin", "s"),             # joins Serf/Raft with that state
     ]),
     after=P("S4-110", src, snk, cells, [
         ("read", "st", "raft_state"),
         ("store", "data_dir", "st"),         # + server_metadata.json last_seen (hourly)
         ("await", None),
         ("load", "s", "data_dir"),
         ("check", "s", 604_800_000, {        # checkServerLastSeen(ReadServerMetadata)
             "fresh": [("sink", "rejoin", "s")],
             "Expired": FAIL,                 # refuse to rejoin, return error
             "Unknown": [("sink", "rejoin", "s")],   # file missing: treated as first start
             "Future": [("sink", "rejoin", "s")],    # lastSeen after now-maxAge: not stale
         }),
     ]),
     faulty=("main", "sink", ("rejoin", "s")), use=("main", "sink", ("rejoin", "s")))

# ---------------------------------------------------------------------------
# #190 hashicorp/vault 2574caa9 (parent 2574caa9^): lease watcher ignores the HTTP Age header
# ---------------------------------------------------------------------------
# api/lifetime_watcher.go doRenewWithOptions (parent):
#   :272 initialTime := time.Now()                     -- the lease is timed from arrival
#   loop: renewal, err = renew(credString, r.increment) -- the renewal is sent at the top
#         :345 initialTime = time.Now(); remainingLeaseDuration = renewal.LeaseDuration
#         sleepDuration = 2/3 * remaining + grace/3 (calculateSleepDuration)
#         if remaining <= grace || remaining - sleep <= grace { return nil }  -> DoneCh
#         timer(sleepDuration); continue
#   ParseSecret discards the Age header, so a lease served by a caching proxy is treated as
#   new although part of it is spent.
# fix: Secret.Age from the Age header (api/response.go cacheAge, toSecret);
#   initialTime = time.Now().Add(-Age); remaining = remainingLease(duration, Age).
# The first renewal at the top of the loop is sent before any test in both versions.
# Constants are the project's own test (api/lifetime_watcher_cache_age_test.go): a 6 s lease
# served with Age 5 s. grace is 10-20% of the lease (calculateGrace): 600..1200 ms; the
# longest sleep is 2/3*6000 + 1200/3 = 4400 ms. A lease that passes an age bound of
# 6000 - 4400 = 1600 ms before that sleep is still within 6000 ms when renewed.
src = {
    # the lease as delivered, possibly by a caching proxy; its observation time is issuance
    # (arrival minus Age, measured on this host); client timeout 60 s (api/client.go:260)
    "lease_via_cache": Source(clock="mono", max_ms=60_000),
}
# renewing must happen within the lease's lifetime (renewing an expired lease is the second
# consequence in the commit message); client timeout 60 s
snk = {"renew": Sink(require_ms=6_000, max_ms=60_000)}
case(id="S4-190", order=190, part="T", label="T", project="hashicorp/vault",
     issue=GH + "hashicorp/vault/issues/19227",
     commit=GH + "hashicorp/vault/commit/2574caa9ebb602f0cc5851b8cc440005df238b0c",
     title="lease watcher ignores the cache's Age header, sleeps on the full lease and renews "
           "after it expired",
     technique="check added (age at receipt)",
     before=P("S4-190", src, snk, {}, [
         ("read", "sec", "lease_via_cache"),  # LifetimeWatcherInput.Secret
         ("stamp_now", "s", "sec"),           # :272 initialTime := time.Now()
         ("loop", [
             ("sink", "renew", "s"),          # renew(credString, r.increment)
             ("read", "sec", "lease_via_cache"),   # the renewal response, via the cache
             ("stamp_now", "s", "sec"),       # :345 initialTime = time.Now()
             ("now", "n", "mono"),            # manual test on the re-stamped time
             ("ts", "t", "s"),
             ("sub", "e", "n", "t"),
             ("derive", "cont", ["e"], "remaining - sleep > grace"),
             ("if", "cont", [("sleep", 4_400)],   # timer(sleepDuration)
                            FAIL),            # return nil: DoneCh, caller re-reads
         ]),
     ]),
     after=P("S4-190", src, snk, {}, [
         ("read", "sec", "lease_via_cache"),  # initialTime = now - secret.Age
         ("loop", [
             ("sink", "renew", "sec"),        # first renewal still sent before any test
             ("read", "sec", "lease_via_cache"),   # renewal response; Age kept
             ("check", "sec", 1_600, {        # remainingLease(duration, Age) vs sleep+grace
                 "fresh": [("sleep", 4_400)],
                 "Expired": FAIL,             # return nil: DoneCh, caller re-reads
             }),
         ]),
     ]),
     faulty=("main", "stamp_now", "s"), use=("main", "sink", ("renew", "s")),
     note="the first renewal (top of the loop) is sent before any test in the fix too; only "
          "the watcher's renewals are modelled, not the application's use of the credential")

# ---------------------------------------------------------------------------
# #511 kubernetes/kubernetes 66fdbe10 (parent 66fdbe10^): kubectl drain retries with a stale pod
# ---------------------------------------------------------------------------
# staging/src/k8s.io/kubectl/pkg/drain/drain.go evictPods (parent): refreshPod := false and is
#   never set to true, so every attempt uses activePod := pod, the pod listed by
#   GetPodsForDeletion when drain started. On 429 or a terminating-namespace error the loop
#   sleeps 5 s and retries; it stops retrying only if the (stale) activePod shows a
#   deletionTimestamp, so a pod deleted meanwhile is never seen as deleted.
# fix: after each failed attempt and its sleep, freshPod, err := getPodFn(ns, name); on error
#   the old pod is kept ("we ignore errors and let eviction sort it out with the original pod").
# The loop's unknown number of iterations stands for "retry until the eviction goes through or
# the pod is seen deleting".
# Reads are direct GET/LIST calls to the API server (study-2 default: clock mono, observed when
# the call returns); kubectl sets no request timeout by default (--request-timeout 0): max None.
src = {
    "pod_list": Source(clock="mono", max_ms=None),   # GetPodsForDeletion (LIST)
    "pod_get": Source(clock="mono", max_ms=None),    # getPodFn (GET)
}
# the eviction and the decision to retry it: no freshness bound in the project, study-2
# default 0 ms (marked); no request timeout
snk = {"evict": Sink(require_ms=0, max_ms=None)}
# v0.2: an eviction is a Kubernetes delete -> Inc (DESIGN section 10); sent by name with no
# precondition (EvictPod: ObjectMeta{Name, Namespace}, DeleteOptions without Preconditions);
# metadata.deletionTimestamp is stable (section 10); direct reads have a timestamp
src2 = {"pod": ObjSource(fields=(("deleting", "stable"),), has_ts=True, max_ms=None)}
acts2 = {"evict": Act(require=frozenset({"inc"}), effect="delete", max_ms=None)}
case(id="S4-511", order=511, part="T", label="T", project="kubernetes/kubernetes",
     issue=GH + "kubernetes/kubernetes/pull/133461",
     commit=GH + "kubernetes/kubernetes/commit/66fdbe105831e08b588dd01039a7e3130fd2d36f",
     title="kubectl drain retries eviction after a 5 s sleep using the pod read at the start",
     technique="re-read before acting",
     before=P("S4-511", src, snk, {}, [
         ("read", "pod", "pod_list"),
         ("derive", "active", ["pod"], "copy"),  # activePod := pod
         ("sink", "evict", "active"),         # d.EvictPod(activePod, ...) fails (429 / ns)
         ("loop", [
             ("derive", "d", ["active"], "DeletionTimestamp set"),  # decides from activePod
             ("if", "d", [], [                # set: stop retrying (break)
                 ("sleep", 5_000),            # time.Sleep(5 * time.Second)
                 ("derive", "active", ["pod"], "copy"),  # activePod := pod (never refreshed)
                 ("sink", "evict", "active"),
             ]),
         ]),
     ]),
     after=P("S4-511", src, snk, {}, [
         ("read", "pod", "pod_list"),
         ("derive", "active", ["pod"], "copy"),  # activePod := pod (before the loop)
         ("sink", "evict", "active"),
         ("loop", [
             ("derive", "d", ["active"], "DeletionTimestamp set"),
             ("if", "d", [], [
                 ("sleep", 5_000),            # time.Sleep(d.EvictErrorRetryDelay) = 5 s
                 ("derive", "ok", [], "getPodFn succeeded"),
                 ("if", "ok", [("read", "active", "pod_get"),   # activePod = *freshPod
                               ("check", "active", 0, {"fresh": [], "Expired": FAIL})],
                              []),            # on error: keep the old pod
                 ("sink", "evict", "active"),
             ]),
         ]),
     ]),
     faulty=("main", "derive", "active"), use=("main", "sink", ("evict", "active")),
     # the stale decision: activePod.DeletionTimestamp read from the pod listed at the start
     before_v02=P("S4-511", src2, acts2, {}, [
         ("get", "pod", "pod"),
         ("act", "evict", None, "pod", None),
         ("loop", [
             ("field", "d", "pod", "deleting"),
             ("if", "d", [], [
                 ("sleep", 5_000),
                 ("act", "evict", None, "pod", None),
             ]),
         ]),
     ]),
     after_v02=P("S4-511", src2, acts2, {}, [
         ("get", "pod", "pod"),
         ("act", "evict", None, "pod", None),
         ("loop", [
             ("field", "d", "pod", "deleting"),
             ("if", "d", [], [
                 ("sleep", 5_000),
                 ("derive", "ok", [], "getPodFn succeeded"),
                 ("if", "ok", [("get", "pod", "pod"),
                               ("check", "pod", 0, {"fresh": [], "Expired": FAIL,
                                                    "Superseded": FAIL})], []),
                 ("act", "evict", None, "pod", None),
             ]),
         ]),
     ]),
     v02_form="v0.2 objects: the eviction is a delete by name (Inc), deletionTimestamp stable",
     faulty_v02=("main", "act", ("evict", "pod")), use_v02=("main", "act", ("evict", "pod")),
     note="the fix keeps the old pod when the re-read fails; that path is modelled as written")


# ===========================================================================
# PART V
# ===========================================================================
# Kubernetes reads through informers/listers/caches: versioned, no timestamp (study-2 default);
# direct API calls: clock mono, observed when the call returns. Actions with no bound in the
# project: 0 ms (study-2 default, marked "default 0"). v0.2 forms for Kubernetes follow
# DESIGN-v0.2.md section 10 (Age dropped for cache views; delete -> Inc; caches has_ts=False).
CACHE = dict(clock="mono", may_lack_ts=True, versioned=True, max_ms=0)
NOT_V01_PRE = "fix not expressible in v0.1 (METHOD 5.3: a conditional write; v0.1 has no precondition)"

# ---------------------------------------------------------------------------
# #3 kubernetes/kubernetes 42203413: evictionrequest apply overwrites another worker's eviction
# ---------------------------------------------------------------------------
# pkg/controller/evictionrequest/evictionrequest_controller.go syncEvictionRequest (parent):
#   allEvictions come from the informer; newEvictionName(target, allEvictions); then
#   c.applyEviction(server-side apply) of an Eviction owned by this request, unconditionally.
#   fix comment: "The informer may not have observed another worker's creation yet. Applying
#   here would replace its owners and labels with this request's metadata."
# fix: Evictions(ns).Create(...) and ignore IsAlreadyExists (a create-only write).
src = {"eviction_cache": Source(**CACHE)}
snk = {"apply_eviction": Sink(require_ms=0, max_ms=None)}          # default 0
# v0.2: the apply is a patch whose content comes from the owner (the EvictionRequest's spec):
# NoRollback + Inc (section 10). The create-only write is not listed in section 10: it is a
# write the server refuses if the object exists, written as a precondition on the observed
# state ("ver") with requirement Inc (CONVERSION.md, choice C3).
# Scope (choice C5): the stale fact the fix concerns is the cached list of evictions (from
# which the new name and "no eviction exists yet" are decided); the request's own spec is
# left out.
src2 = {"evictions": ObjSource(fields=(("names", "plain"),), has_ts=False)}
acts2b = {"apply_eviction": Act(require=frozenset({"norollback", "inc"}), effect="update",
                                witness_from="request", max_ms=None)}
acts2a = {"create_eviction": Act(require=frozenset({"inc"}), effect="update", max_ms=None)}
case(id="S4-3", order=3, part="V", label="V", project="kubernetes/kubernetes",
     issue=GH + "kubernetes/kubernetes/commit/4220341362bdf07b166d762774ee723c94728b50",
     commit=GH + "kubernetes/kubernetes/commit/4220341362bdf07b166d762774ee723c94728b50",
     title="informer has not seen another worker's eviction; apply overwrites its owners and labels",
     technique="conditional write",
     before=P("S4-3", src, snk, {}, [
         ("read", "evs", "eviction_cache"),          # allEvictions from the informer
         ("derive", "name", ["evs"], "newEvictionName"),
         ("sink", "apply_eviction", "name"),         # applyEviction (server-side apply)
     ]),
     after=None, after_status=NOT_V01_PRE,
     faulty=("main", "sink", ("apply_eviction", "name")),
     use=("main", "sink", ("apply_eviction", "name")),
     before_v02=P("S4-3", src2, acts2b, {}, [
         ("get", "l", "evictions"),                  # allEvictions (informer)
         ("field", "ns", "l", "names"),
         ("derive", "name", ["ns"], "newEvictionName"),
         ("act", "apply_eviction", "name", "l", None),
     ]),
     after_v02=P("S4-3", src2, acts2a, {}, [
         ("get", "l", "evictions"),
         ("field", "ns", "l", "names"),
         ("derive", "name", ["ns"], "newEvictionName"),
         ("act", "create_eviction", "name", "l", "ver"),   # Create; AlreadyExists ignored
     ]),
     v02_form="v0.2 objects (section 10; create-only written as pre ver, choice C3)",
     faulty_v02=("main", "act", ("apply_eviction", "l")),
     use_v02=("main", "act", ("apply_eviction", "l")))

# ---------------------------------------------------------------------------
# #5 kubernetes/kubernetes 1efdf39a: preemption eligibility from the informer's nomination
# ---------------------------------------------------------------------------
# pkg/scheduler/framework/plugins/defaultpreemption/default_preemption.go
#   PodEligibleToPreemptOthers (parent): nomNodeName := pod.Status.NominatedNodeName (the
#   informer copy, which lags the scheduler's own nomination); preemption then deletes victims
#   (pkg/scheduler/util/utils.go DeletePod: Delete(ctx, pod.Name, DeleteOptions{}), by name).
# fix: nomNodeName := preemption.NominatedNodeName(pl.fh, pod), read from the nominator's
#   in-memory map (nominatedPodToNode[pod.UID]) under its lock.
src = {"pod_informer": Source(**CACHE),
       # the scheduler's own in-memory nomination: current when read (in-process, under lock)
       "nominator_memory": Source(clock="mono", max_ms=0)}
snk = {"preempt": Sink(require_ms=0, max_ms=None)}                 # default 0
src2 = {"preemptor": ObjSource(fields=(("nominated", "plain"),), has_ts=False),
        "victim": ObjSource(fields=(), has_ts=False),            # scheduler snapshot (cache)
        "nominator_memory": Source(clock="mono", max_ms=0)}
acts2 = {"preempt": Act(require=frozenset({"inc"}), effect="delete", max_ms=None)}
case(id="S4-5", order=5, part="V", label="V", project="kubernetes/kubernetes",
     issue=GH + "kubernetes/kubernetes/commit/1efdf39a5e33af76f8644d6b25adfe151ea17761",
     commit=GH + "kubernetes/kubernetes/commit/1efdf39a5e33af76f8644d6b25adfe151ea17761",
     title="preemption eligibility read from the informer's lagging nomination; second set of "
           "victims preempted",
     technique="other: read the authoritative in-memory source",
     before=P("S4-5", src, snk, {}, [
         ("read", "nnn", "pod_informer"),            # pod.Status.NominatedNodeName
         ("derive", "eligible", ["nnn"], "PodEligibleToPreemptOthers"),
         ("if", "eligible", [("sink", "preempt", "eligible")], []),
     ]),
     after=P("S4-5", src, snk, {}, [
         ("read", "nnn", "nominator_memory"),        # NominatedNodeName(pl.fh, pod)
         ("check", "nnn", 0, {
             "fresh": [("derive", "eligible", ["nnn"], "PodEligibleToPreemptOthers"),
                       ("if", "eligible", [("sink", "preempt", "eligible")], [])],
             "Expired": FAIL,
         }),
     ]),
     faulty=("main", "read", "nnn"), use=("main", "sink", ("preempt", "eligible")),
     before_v02=P("S4-5", src2, acts2, {}, [
         ("get", "p", "preemptor"),
         ("field", "nnn", "p", "nominated"),
         ("if", "nnn", [("get", "v", "victim"), ("act", "preempt", None, "v", None)], []),
     ]),
     after_v02=P("S4-5", src2, acts2, {}, [
         ("read", "nnn", "nominator_memory"),
         ("check", "nnn", 0, {
             "fresh": [("if", "nnn", [("get", "v", "victim"),
                                      ("act", "preempt", None, "v", None)], [])],
             "Expired": FAIL,
         }),
     ]),
     v02_form="v0.2 objects (section 10: victims deleted by name -> Inc)",
     faulty_v02=("main", "field", "nnn"), use_v02=("main", "act", ("preempt", "v")),
     note="victims are deleted by name in both versions (DeletePod); the fix changes only where "
          "the nomination is read")

# ---------------------------------------------------------------------------
# #6 kubernetes/kubernetes 0323d3ca: scoring uses a status field left by a failed PreBind
# ---------------------------------------------------------------------------
# pkg/scheduler/framework/plugins/noderesources/{fit.go, resource_allocation.go},
#   framework/types.go (parent): pod requests include Status.ExtraNodeAllocatableResources
#   whenever the DRANodeAllocatableResources gate is on, also for a pod whose earlier PreBind
#   failed (field written for that attempt, not cleared; superseded attempt, rule 3).
# fix: use the field only if pod.Spec.NodeName != "" (the pod is bound).
# Binding: DefaultBinder sends a Binding with ObjectMeta{Name, Namespace, UID: pod.UID}
#   (a UID precondition, pre "uid" in v0.2).
src = {"sched_cache": Source(**CACHE)}
snk = {"score_and_bind": Sink(require_ms=0, max_ms=None)}          # default 0
# v0.2: spec.nodeName is immutable once set (Kubernetes API: pod updates may not change fields
# other than a listed few; nodeName is set only by binding) -> stable; the extra resources
# field is plain.
src2 = {"pod": ObjSource(fields=(("node_name", "stable"), ("extra", "plain")), has_ts=False)}
acts2 = {"bind": Act(require=frozenset({"inc"}), effect="update", max_ms=None)}
case(id="S4-6", order=6, part="V", label="V", project="kubernetes/kubernetes",
     issue=GH + "kubernetes/kubernetes/commit/0323d3cac57d40d509328d692ed8d2420ce2674c",
     commit=GH + "kubernetes/kubernetes/commit/0323d3cac57d40d509328d692ed8d2420ce2674c",
     title="scoring counts extra allocatable resources left by an earlier failed PreBind",
     technique="check added",
     before=P("S4-6", src, snk, {}, [
         ("read", "pod", "sched_cache"),
         ("derive", "req", ["pod"], "requests incl. ExtraNodeAllocatableResources"),
         ("sink", "score_and_bind", "req"),
     ]),
     after=P("S4-6", src, snk, {}, [
         ("read", "pod", "sched_cache"),
         ("derive", "bound", ["pod"], "pod.Spec.NodeName != \"\""),
         ("if", "bound", [("derive", "req", ["pod"], "requests incl. extra")],
                         [("derive", "req", ["pod"], "requests without extra")]),
         ("sink", "score_and_bind", "req"),
     ]),
     faulty=("main", "derive", "req"), use=("main", "sink", ("score_and_bind", "req")),
     before_v02=P("S4-6", src2, acts2, {}, [
         ("get", "p", "pod"),
         ("field", "x", "p", "extra"),
         ("act", "bind", "x", "p", "uid"),
     ]),
     after_v02=P("S4-6", src2, acts2, {}, [
         ("get", "p", "pod"),
         ("field", "b", "p", "node_name"),
         ("if", "b", [("field", "x", "p", "extra"), ("act", "bind", "x", "p", "uid")],
                     [("act", "bind", None, "p", "uid")]),
     ]),
     v02_form="v0.2 objects (nodeName stable, cited; Binding carries the pod UID)",
     faulty_v02=("main", "field", "x"), use_v02=("main", "act", ("bind", "p")))

# ---------------------------------------------------------------------------
# #13 kubernetes-sigs/controller-runtime e6435716: fake client read-modify-write race
# ---------------------------------------------------------------------------
# pkg/client/fake/client.go (parent): Create/Update/Patch/Delete read the current object from
#   the tracker, decide (resourceVersion, defaults, patch), then write it back, with no lock
#   held across read and write; a concurrent call can change the object in between.
# fix: trackerWriteLock held across the read and the write (mutual exclusion).
src = {"tracker": Source(clock="mono", may_lack_ts=True, versioned=True, max_ms=0)}
snk = {"tracker_write": Sink(require_ms=0, max_ms=0)}             # default 0
case(id="S4-13", order=13, part="V", label="V", project="kubernetes-sigs/controller-runtime",
     issue=GH + "kubernetes-sigs/controller-runtime/commit/e64357168e8a19b5bb5668e50bea501457884b9a",
     commit=GH + "kubernetes-sigs/controller-runtime/commit/e64357168e8a19b5bb5668e50bea501457884b9a",
     title="fake client decides a write from an object another call may change before the write",
     technique="other: mutual exclusion (lock)",
     before=P("S4-13", src, snk, {}, [
         ("read", "cur", "tracker"),                 # tracker Get of the current object
         ("derive", "upd", ["cur"], "apply update / patch / rv"),
         ("sink", "tracker_write", "upd"),           # tracker update
     ]),
     after=None, after_status="fix not expressible (METHOD 5.3): a lock held across read and "
                              "write; neither v0.1 nor v0.2 has mutual exclusion",
     faulty=("main", "sink", ("tracker_write", "upd")), use=("main", "sink", ("tracker_write", "upd")))

# ---------------------------------------------------------------------------
# #17 kubernetes-sigs/controller-runtime 8f9d0dfc: decoding into a reused object keeps old fields
# ---------------------------------------------------------------------------
# pkg/client/apiutil/apimachinery.go createRestConfig (parent): the JSON decoders do not zero
#   the target, so decoding the server's response into a non-empty object leaves fields from
#   its previous content ("a mixture of previous content and what is on the server").
# fix: serializerWithTargetZeroingDecode zeroes the target before decoding.
src = {"api_get": Source(clock="mono", max_ms=None)}               # direct GET, no timeout
snk = {"use_object": Sink(require_ms=0, max_ms=None)}              # default 0
case(id="S4-17", order=17, part="V", label="V", project="kubernetes-sigs/controller-runtime",
     issue=GH + "kubernetes-sigs/controller-runtime/issues/1639",
     commit=GH + "kubernetes-sigs/controller-runtime/commit/8f9d0dfc84464e8a8fd5f5def0837d748be3bb8f",
     title="Get into a reused object leaves fields from its earlier content",
     technique="other: discard the earlier observation before re-reading",
     before=P("S4-17", src, snk, {}, [
         ("read", "old", "api_get"),                 # an earlier call filled obj
         ("await", None),                            # the caller reuses obj later
         ("read", "new", "api_get"),
         ("check", "new", 0, {"fresh": [
             ("derive", "obj", ["old", "new"], "decode into non-empty obj"),
             ("sink", "use_object", "obj")], "Expired": FAIL}),
     ]),
     after=P("S4-17", src, snk, {}, [
         ("read", "old", "api_get"),
         ("await", None),
         ("read", "new", "api_get"),
         ("check", "new", 0, {"fresh": [
             ("derive", "obj", ["new"], "zero, then decode"),
             ("sink", "use_object", "obj")], "Expired": FAIL}),
     ]),
     faulty=("main", "derive", "obj"), use=("main", "sink", ("use_object", "obj")),
     note="the server response itself is current; the check stands for 'the response just "
          "arrived' and is the same in both versions")

# ---------------------------------------------------------------------------
# #26 etcd-io/etcd 9f83a29b: read index used after a leader change
# ---------------------------------------------------------------------------
# server/etcdserver/v3_server.go requestCurrentIndex (parent): select { case rs :=
#   <-s.r.readStateC: ... return rs.Index } races with leaderChangedNotifier; when both are
#   ready, select may take the read state of the old leader's term -> stale read.
# fix: inside the readStateC case, first test leaderChangedNotifier; if closed, return
#   ErrLeaderChanged.
src = {"read_state": Source(clock="mono", may_lack_ts=True, versioned=True, max_ms=None)}
snk = {"serve_read": Sink(require_ms=0, max_ms=None)}              # default 0
case(id="S4-26", order=26, part="V", label="V", project="etcd-io/etcd",
     issue=GH + "etcd-io/etcd/commit/9f83a29b3b654efbe72078613ea839164f536a21",
     commit=GH + "etcd-io/etcd/commit/9f83a29b3b654efbe72078613ea839164f536a21",
     title="read index from before a leader change used to serve a linearizable read",
     technique="check added",
     before=P("S4-26", src, snk, {}, [
         ("read", "rs", "read_state"),               # rs := <-s.r.readStateC
         ("sink", "serve_read", "rs"),               # return rs.Index; read served at it
     ]),
     after=P("S4-26", src, snk, {}, [
         ("read", "rs", "read_state"),
         ("check", "rs", 0, {                        # leader changed? -> ErrLeaderChanged
             "fresh": [("sink", "serve_read", "rs")],
             "Superseded": FAIL, "Expired": FAIL, "Unknown": FAIL,
         }),
     ]),
     faulty=("main", "sink", ("serve_read", "rs")), use=("main", "sink", ("serve_read", "rs")),
     note="the leader-change notification is modelled as the Superseded reason")

# ---------------------------------------------------------------------------
# #43 hashicorp/nomad 81504bce: symlink checked, then archived through its path
# ---------------------------------------------------------------------------
# client/allocdir/alloc_dir.go Snapshot (parent): walkFn Lstat/Readlink checks that a symlink
#   target stays inside the sandbox, then writes the entry by path; a running task can replace
#   the link in between (time of check to time of use).
# fix: os.Root for each top-level directory; Readlink/Open relative to it, so the OS refuses
#   any path that leaves the root at the time of use.
src = {"fs_lstat": Source(clock="mono", max_ms=None)}
snk = {"archive_entry": Sink(require_ms=0, max_ms=None)}           # default 0
case(id="S4-43", order=43, part="V", label="U", project="hashicorp/nomad",
     issue=GH + "hashicorp/nomad/commit/81504bce76b2b61e913ab711cb5836d7936903b8",
     commit=GH + "hashicorp/nomad/commit/81504bce76b2b61e913ab711cb5836d7936903b8",
     title="symlink target checked, then archived by path after a task could replace it",
     technique="other: root-relative file access",
     before=P("S4-43", src, snk, {}, [
         ("read", "info", "fs_lstat"),               # Lstat / Readlink of the entry
         ("derive", "inside", ["info"], "target inside sandbox"),
         ("if", "inside", [("sink", "archive_entry", "info")], []),
     ]),
     after=None, after_status="fix not expressible (METHOD 5.3): the OS checks containment "
                              "when the file is used (os.Root); neither version has a "
                              "use-time condition other than a uid or version precondition",
     faulty=("main", "sink", ("archive_entry", "info")),
     use=("main", "sink", ("archive_entry", "info")))

# ---------------------------------------------------------------------------
# #73 apache/kafka e487d888: classic group upgrade takes last generation's assignment as target
# ---------------------------------------------------------------------------
# group-coordinator/.../modern/consumer/ConsumerGroup.java fromClassicGroup (parent):
#   setGroupEpoch(classic generation); setTargetAssignmentMetadata(generation); the members'
#   last assignments become the target assignment, also while the classic group is
#   rebalancing, when that assignment is outdated (commit message).
# fix: bump the group epoch when the classic group is PREPARING/COMPLETING_REBALANCE, so a new
#   target assignment is computed (and keep new members out of epoch 0).
src = {"classic_group": Source(clock="mono", may_lack_ts=True, versioned=True, max_ms=0)}
snk = {"set_target": Sink(require_ms=0, max_ms=0)}                 # default 0
case(id="S4-73", order=73, part="V", label="V", project="apache/kafka",
     issue="https://issues.apache.org/jira/browse/KAFKA-21581",
     commit=GH + "apache/kafka/commit/e487d88812745efcf6188f97abf81547a6812cb4",
     title="upgrade of a rebalancing classic group treats last generation's assignment as current",
     technique="other: force recomputation (epoch bump)",
     before=P("S4-73", src, snk, {}, [
         ("read", "asg", "classic_group"),           # members' last assignments
         ("sink", "set_target", "asg"),              # target assignment = those
     ]),
     after=P("S4-73", src, snk, {}, [
         ("read", "asg", "classic_group"),
         ("check", "asg", 0, {                       # classic group state: rebalancing?
             "fresh": [("sink", "set_target", "asg")],
             "Superseded": FAIL,                     # epoch bumped: new assignment computed
             "Expired": FAIL, "Unknown": FAIL,
         }),
     ]),
     faulty=("main", "sink", ("set_target", "asg")), use=("main", "sink", ("set_target", "asg")),
     note="'rebalancing' is modelled as the Superseded reason; the epoch-0 part of the fix is "
          "not modelled")

# ---------------------------------------------------------------------------
# #76 apache/kafka 19b61135: partitions of a re-created topic assigned on upgrade
# ---------------------------------------------------------------------------
# group-coordinator/.../Utils.java toTopicPartitionMap (parent): the classic assignment names
#   topics by name; each name is mapped to the id of the current topic and the partition
#   numbers copied unchecked, so after a topic was re-created with fewer partitions, partitions
#   that no longer exist are assigned.
# fix: drop partitions >= the current partitionCount from the metadata image, and topics left
#   empty.
src = {"classic_assignment": Source(clock="mono", may_lack_ts=True, versioned=True, max_ms=0),
       "metadata_image": Source(clock="mono", max_ms=0)}            # coordinator's current image
snk = {"assign": Sink(require_ms=0, max_ms=0)}                     # default 0
# v0.2: topics have an identity (topic id, KIP-516) beyond their name; the classic assignment
# refers to topics by name only -> link_weak to the topic.
src2 = {"topic": ObjSource(fields=(("partitions", "plain"),), has_ts=True, max_ms=0),
        "classic_assignment": ObjSource(fields=(("topic", "link_weak"), ("partitions", "plain")),
                                        owner="topic", has_ts=False, max_ms=0)}
acts2 = {"assign": Act(require=frozenset({"inc"}), effect="update", max_ms=0)}
case(id="S4-76", order=76, part="V", label="V", project="apache/kafka",
     issue="https://issues.apache.org/jira/browse/KAFKA-21649",
     commit=GH + "apache/kafka/commit/19b61135aa626342c3402daba6c092f4e4b7fa2f",
     title="assignment by topic name keeps partitions a re-created topic no longer has",
     technique="check added",
     before=P("S4-76", src, snk, {}, [
         ("read", "asg", "classic_assignment"),
         ("sink", "assign", "asg"),
     ]),
     after=P("S4-76", src, snk, {}, [
         ("read", "asg", "classic_assignment"),
         ("read", "img", "metadata_image"),
         ("check", "img", 0, {"fresh": [
             ("derive", "kept", ["asg", "img"], "drop partitions not in the image"),
             ("sink", "assign", "kept")], "Expired": FAIL}),
     ]),
     faulty=("main", "sink", ("assign", "asg")), use=("main", "sink", ("assign", "asg")),
     before_v02=P("S4-76", src2, acts2, {}, [
         ("get", "a", "classic_assignment"),
         ("field", "ps", "a", "partitions"),
         ("act", "assign", "ps", "a", None),
     ]),
     after_v02=P("S4-76", src2, acts2, {}, [
         ("get", "a", "classic_assignment"),
         ("get", "t", "topic"),
         ("field", "ps", "a", "partitions"),
         ("field", "n", "t", "partitions"),
         ("derive", "kept", ["ps", "n"], "drop partitions not in the image"),
         ("act", "assign", "kept", "a", None),
     ]),
     v02_form="v0.2 objects (topic identity; assignment links by name, weak)",
     faulty_v02=("main", "act", ("assign", "a")), use_v02=("main", "act", ("assign", "a")))

# ---------------------------------------------------------------------------
# #77 apache/kafka 7c46508d: DescribeGroups reports last generation's assignment while rebalancing
# ---------------------------------------------------------------------------
# group-coordinator/.../classic/ClassicGroupMember.java describeNoMetadata (parent): sets the
#   member's assignment for a group in any state but Stable, although eager members revoke
#   their partitions before rejoining.
# fix: describeNoMetadata sets EMPTY_ASSIGNMENT; describe (Stable only) sets the assignment.
src = {"member_assignment": Source(clock="mono", may_lack_ts=True, versioned=True, max_ms=0)}
snk = {"describe_response": Sink(require_ms=0, max_ms=0)}          # default 0
case(id="S4-77", order=77, part="V", label="V", project="apache/kafka",
     issue="https://issues.apache.org/jira/browse/KAFKA-21648",
     commit=GH + "apache/kafka/commit/7c46508d6c1a6a7c9f757e9c087f6e00e053e460",
     title="DescribeGroups reports partitions eager members already revoked",
     technique="check added",
     before=P("S4-77", src, snk, {}, [
         ("read", "asg", "member_assignment"),
         ("sink", "describe_response", "asg"),
     ]),
     after=P("S4-77", src, snk, {}, [
         ("read", "asg", "member_assignment"),
         ("check", "asg", 0, {                       # group Stable?
             "fresh": [("sink", "describe_response", "asg")],
             "Superseded": [("const", "e", "EMPTY_ASSIGNMENT"),
                            ("sink", "describe_response", "e")],
             "Expired": FAIL, "Unknown": FAIL,
         }),
     ]),
     faulty=("main", "sink", ("describe_response", "asg")),
     use=("main", "sink", ("describe_response", "asg")),
     note="'rebalancing' is modelled as the Superseded reason")

# ---------------------------------------------------------------------------
# #103 hashicorp/consul 958227eb: ACL policies replicated from a lagging follower's batch read
# ---------------------------------------------------------------------------
# agent/consul/acl_replication.go replicateACLType (parent): list remote policies (index and
#   hash), diff with local, FetchUpdated(batch read, may be served by a lagging follower), then
#   UpdateLocal: the fetched policies are applied through raft in the secondary datacenter.
# fix: ensureRemoteConsistent compares each fetched policy with the listed stub: hash differs
#   and fetched ModifyIndex < listed ModifyIndex -> errContainsStaleData; the round fails and
#   replication retries later.
# v0.2: the comparison is between two remote reads, neither of which is the target of the write,
#   so no registered v0.2 construct (check_version needs a witness on the target) applies.
src = {"remote_list": Source(clock="mono", may_lack_ts=True, versioned=True, max_ms=None),
       "remote_batch": Source(clock="mono", may_lack_ts=True, versioned=True, max_ms=None)}
snk = {"apply_local": Sink(require_ms=0, max_ms=None)}             # default 0
case(id="S4-103", order=103, part="V", label="V", project="hashicorp/consul",
     issue=GH + "hashicorp/consul/commit/958227ebd6c980acd7d611c289b4551c519ee39d",
     commit=GH + "hashicorp/consul/commit/958227ebd6c980acd7d611c289b4551c519ee39d",
     title="secondary datacenter commits an older ACL policy read from a lagging follower",
     technique="check added",
     before=P("S4-103", src, snk, {}, [
         ("read", "stubs", "remote_list"),
         ("derive", "upserts", ["stubs"], "diff with local"),
         ("read", "pols", "remote_batch"),           # FetchUpdated(upserts)
         ("sink", "apply_local", "pols"),            # UpdateLocal (raft apply)
     ]),
     after=P("S4-103", src, snk, {}, [
         ("read", "stubs", "remote_list"),
         ("derive", "upserts", ["stubs"], "diff with local"),
         ("read", "pols", "remote_batch"),
         ("check", "pols", 0, {                      # ensureRemoteConsistent
             "fresh": [("sink", "apply_local", "pols")],
             "Superseded": FAIL, "Expired": FAIL, "Unknown": FAIL,   # error: retry later
         }),
     ]),
     faulty=("main", "sink", ("apply_local", "pols")), use=("main", "sink", ("apply_local", "pols")),
     note="the ModifyIndex comparison against the list is modelled as the Superseded reason")

# ---------------------------------------------------------------------------
# #107 hashicorp/consul 9f7626d5: subscribers keep a view of state replaced by a snapshot restore
# ---------------------------------------------------------------------------
# agent/consul/fsm/fsm.go Restore (parent): RefreshTopic only for ServiceHealth,
#   ServiceHealthConnect and CARoots; other topics' subscriptions stay open, so controllers keep
#   reconciling from the state before the restore. agent/consul/controller/controller.go Run:
#   a closed subscription ends the controller (no re-subscribe).
# fix: RefreshAllTopics closes every topic's subscriptions; the controller re-subscribes in a
#   loop (watchSubscription) and gets a new snapshot.
src = {"event_stream": Source(clock="mono", may_lack_ts=True, versioned=True, max_ms=None)}
snk = {"reconcile": Sink(require_ms=0, max_ms=None)}               # default 0
case(id="S4-107", order=107, part="V", label="V", project="hashicorp/consul",
     issue=GH + "hashicorp/consul/commit/9f7626d50180f057f4361ebf33c1440be8150ac7",
     commit=GH + "hashicorp/consul/commit/9f7626d50180f057f4361ebf33c1440be8150ac7",
     title="after a snapshot restore, controllers keep reconciling from the replaced state",
     technique="other: invalidate subscriptions so consumers re-read",
     before=P("S4-107", src, snk, {}, [
         ("read", "view", "event_stream"),           # Subscribe: snapshot + events
         ("loop", [
             ("sink", "reconcile", "view"),          # processEvent -> reconcile
             ("await", None),                        # Next(ctx); a restore may happen
         ]),
     ]),
     after=P("S4-107", src, snk, {}, [
         ("loop", [                                  # for groupCtx.Err() == nil
             ("read", "view", "event_stream"),       # watchSubscription: Subscribe
             ("check", "view", 0, {
                 "fresh": [("sink", "reconcile", "view")],
                 "Superseded": [], "Expired": [], "Unknown": [],   # force closed: re-subscribe
             }),
             ("await", None),
         ]),
     ]),
     faulty=("main", "read", "view"), use=("main", "sink", ("reconcile", "view")),
     note="a force-closed subscription is modelled as the Superseded reason")

# ---------------------------------------------------------------------------
# #112 hashicorp/nomad c6f64ed1: UI keeps the previous region's data after a region switch
# ---------------------------------------------------------------------------
# ui/app/components/region-switcher.js gotoRegion (parent): sets activeRegion, fetches the token
#   (for whatever region is active when the request runs), transitions; the store keeps
#   allocations, evaluations and jobs loaded for the previous region.
# fix: fetch the token for the new region first (findSelf(regionOverride)), then reload the
#   data for the new region.
src = {"ui_store": Source(clock="mono", may_lack_ts=True, versioned=True, max_ms=None),
       "region_api": Source(clock="mono", max_ms=None)}
snk = {"render": Sink(require_ms=0, max_ms=None)}                  # default 0
case(id="S4-112", order=112, part="V", label="V", project="hashicorp/nomad",
     issue=GH + "hashicorp/nomad/pull/27886",
     commit=GH + "hashicorp/nomad/commit/c6f64ed19d1716a24e9a3463824ae203d4d03c51",
     title="after a region switch the UI shows data loaded for the previous region",
     technique="re-read before acting",
     before=P("S4-112", src, snk, {}, [
         ("read", "data", "ui_store"),               # loaded for the previous region
         ("await", None),                            # user switches region
         ("sink", "render", "data"),
     ]),
     after=P("S4-112", src, snk, {}, [
         ("read", "data", "ui_store"),
         ("await", None),
         ("read", "data", "region_api"),             # reload for the new region
         ("check", "data", 0, {"fresh": [("sink", "render", "data")], "Expired": FAIL}),
     ]),
     faulty=("main", "sink", ("render", "data")), use=("main", "sink", ("render", "data")))

# ---------------------------------------------------------------------------
# #119 hashicorp/nomad 4b91c340 (second fix): claims read outside the write transaction
# ---------------------------------------------------------------------------
# nomad/state/state_store.go upsertAllocsImpl (parent): GetTaskGroupHostVolumeClaim(nil, ...)
#   opens a separate read transaction inside the write transaction, which cannot see this
#   transaction's own writes (go-memdb has no dirty reads), so a claim upserted earlier in the
#   same write is missed and written again.
# fix: updateStickyVolumeClaimsFromAlloc reads existing claims through the write txn.
# Only this part of the commit is converted (SCREENING.md point 5).
src = {"committed_view": Source(clock="mono", may_lack_ts=True, versioned=True, max_ms=0),
       "txn_view": Source(clock="mono", max_ms=0)}
snk = {"upsert_claim": Sink(require_ms=0, max_ms=0)}               # default 0
case(id="S4-119", order=119, part="V", label="V", project="hashicorp/nomad",
     issue=GH + "hashicorp/nomad/pull/27613",
     commit=GH + "hashicorp/nomad/commit/4b91c3407825c67312961dd12ab3dd5098e7d04e",
     title="existing claims read outside the write transaction miss its own writes",
     technique="re-read before acting",
     before=P("S4-119", src, snk, {}, [
         ("read", "existing", "committed_view"),     # GetTaskGroupHostVolumeClaim(nil, ...)
         ("derive", "missing", ["existing"], "existingClaim == nil"),
         ("if", "missing", [("sink", "upsert_claim", "missing")], []),
     ]),
     after=P("S4-119", src, snk, {}, [
         ("read", "existing", "txn_view"),           # read through txn
         ("check", "existing", 0, {"fresh": [
             ("derive", "missing", ["existing"], "existingClaim == nil"),
             ("if", "missing", [("sink", "upsert_claim", "missing")], [])],
             "Expired": FAIL}),
     ]),
     faulty=("main", "read", "existing"), use=("main", "sink", ("upsert_claim", "missing")))

# ---------------------------------------------------------------------------
# #158 etcd-io/etcd 2dcfa830: watch keeps a token from an earlier auth revision
# ---------------------------------------------------------------------------
# client watch (parent): the watch stream uses the token obtained earlier; after an auth change
#   the server cancels the watch (invalid token / auth old revision) and the client does not
#   recover.
# fix: on these errors, close the watch client, create a new one (which gets a new token) and
#   resend the watch: act on the old value, observe the rejection, refresh, retry.
src = {"auth_token": Source(clock="mono", may_lack_ts=True, versioned=True, max_ms=None)}
snk = {"watch": Sink(require_ms=0, max_ms=None)}                   # default 0
case(id="S4-158", order=158, part="V", label="V", project="etcd-io/etcd",
     issue=GH + "etcd-io/etcd/commit/2dcfa83094fa0f396c10467090d31208a574f920",
     commit=GH + "etcd-io/etcd/commit/2dcfa83094fa0f396c10467090d31208a574f920",
     title="watch uses a token from an earlier auth revision; server cancels, client stuck",
     technique="refresh on rejection",
     before=P("S4-158", src, snk, {}, [
         ("read", "tok", "auth_token"),              # token obtained at authentication
         ("await", None),                            # auth state may change
         ("sink", "watch", "tok"),                   # watch request with that token
     ]),
     after=None, after_status="fix not expressible (METHOD 5.3, as study 3): it sends with the "
                              "old token, observes the rejection, gets a new token and resends; "
                              "neither version has an action whose rejection is observed",
     faulty=("main", "sink", ("watch", "tok")), use=("main", "sink", ("watch", "tok")))
