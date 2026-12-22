"""v0.3 on design data: the predictions D1-D10 of DESIGN-v0.3.md section 8.

    python3 evaluation/v03-design-data/predictions.py

DESIGN DATA, NOT EVIDENCE. Every program here was read while v0.3 was designed.
The frozen cases of studies 1-4 are run unchanged. Where a prediction needs a fix
that was not expressible before, it is re-written here with v0.3's statements
(R14, R15) and marked "re-conversion"; these were written after v0.3's rules were
registered and are not frozen study cases.
"""
import copy
import importlib.util
import json
import os
import sys
from dataclasses import replace

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
sys.path.insert(0, ROOT)
from rf.ir import Program, Fn, Source                 # noqa: E402
from rf.ir2 import ObjSource, Act                     # noqa: E402
from rf.ir3 import Sink3, Act3                        # noqa: E402
from rf.checker2 import analyze as analyze2           # noqa: E402
from rf.checker3 import analyze as analyze3           # noqa: E402
from rf.runtime3 import run as run3                   # noqa: E402

FAIL = [("fail", "x")]


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, path))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def P(name, sources, sinks, main):
    p = Program(name, sources, sinks, {})
    p.fns["main"] = Fn("main", body=main)
    return p


def v3(p, opts=frozenset()):
    e, a = analyze3(p, opts)
    return e, a


def verdict(p):
    e, a = v3(p)
    return ("accepted" + (f" under {', '.join(a)}" if a else "")) if not e else "rejected"


def sim(p, n=300):
    return sum(1 for s in range(n) if run3(p, s).violations)


def all_cases():
    out = []
    for path, tag in [("evaluation/real-bugs/cases.py", "study 1"),
                      ("evaluation/kubernetes/cases/cases.py", "study 2"),
                      ("evaluation/study3/cases/cases.py", "study 3"),
                      ("evaluation/study4/cases/cases.py", "study 4")]:
        for c in _load(path, tag.replace(" ", "")).CASES:
            out.append((tag, c))
    return out


# ---------------------------------------------------------------------------
# re-conversions (design data; written 22 December 2026, after DESIGN-v0.3 was
# registered). Receivers' refusals are those the projects' fixes rely on.
# ---------------------------------------------------------------------------
def hive_fixed():
    # HIVE-20349 fix: query the split's locations in turn, then the broker; a historical node
    # that no longer serves the segment answers with an error, which the fix catches and moves
    # on (DruidQueryRecordReader, commit ce36c439)
    src = {"broker_locations": Source(clock="mono", may_lack_ts=True, versioned=True, max_ms=None)}
    snk = {"query_host": Sink3(require_ms=0, max_ms=None, server_checks=frozenset({"age"}))}
    return P("HIVE-20349 v0.3", src, snk, [
        ("read", "loc", "broker_locations"), ("await", None),
        ("loop", [("sink_try", "query_host", "loc", {
            "ok": [], "Rejected": [("read", "loc", "broker_locations")]})])])


def kafka_fixed():
    # KAFKA-8341 fix: the coordinator answers NOT_COORDINATOR when it no longer is one; the
    # admin client then looks the coordinator up again and retries (commit 46a02f32)
    src = {"coordinator_lookup": Source(clock="mono", may_lack_ts=True, versioned=True, max_ms=30_000)}
    snk = {"group_request": Sink3(require_ms=0, max_ms=30_000, server_checks=frozenset({"age"}))}
    return P("KAFKA-8341 v0.3", src, snk, [
        ("read", "coord", "coordinator_lookup"),
        ("loop", [("sink_try", "group_request", "coord", {
            "ok": [], "Rejected": [("read", "coord", "coordinator_lookup")]})])])


def etcd158_fixed():
    # etcd #158 fix: the server cancels a watch whose token is from an old auth revision
    # (ErrAuthOldRevision / ErrInvalidAuthToken); the client gets a new token and resends
    src = {"auth_token": Source(clock="mono", may_lack_ts=True, versioned=True, max_ms=None)}
    snk = {"watch": Sink3(require_ms=0, max_ms=None, server_checks=frozenset({"age"}))}
    return P("S4-158 v0.3", src, snk, [
        ("read", "tok", "auth_token"), ("await", None),
        ("loop", [("sink_try", "watch", "tok", {
            "ok": [], "Rejected": [("read", "tok", "auth_token")]})])])


def nomad43_fixed():
    # Nomad #43 fix: os.Root; the operating system refuses, at the time of use, a path that
    # leaves the root (Go os.Root documentation), and the snapshot skips the entry
    src = {"fs_lstat": Source(clock="mono", max_ms=None)}
    snk = {"archive_entry": Sink3(require_ms=0, max_ms=None, server_checks=frozenset({"age"}))}
    return P("S4-43 v0.3", src, snk, [
        ("read", "info", "fs_lstat"),
        ("derive", "inside", ["info"], "target inside sandbox"),
        ("if", "inside", [("sink_try", "archive_entry", "info", {"ok": [], "Rejected": []})], [])])


def eviction3(fixed):
    # #3: the controller decides from the informer that the eviction named N does not exist.
    # Before: server-side apply (a patch from the request's spec). Fix: Create, AlreadyExists
    # ignored, i.e. a create the server refuses if N exists (R15).
    src = {"eviction": ObjSource(fields=(), has_ts=False)}
    acts = {"apply_eviction": Act(require=frozenset({"inc"}), effect="update", max_ms=None),
            "create_eviction": Act3(require=frozenset({"inc"}), effect="create", max_ms=None)}
    act = ("act", "create_eviction", None, "e", "absent") if fixed else \
          ("act", "apply_eviction", None, "e", None)
    return P("S4-3 v0.3" + (" fix" if fixed else ""), src, acts, [
        ("get", "e", "eviction"), ("field", "u", "e", "uid"), ("if", "u", [], [act])])


def main():
    out = {}
    cases = all_cases()

    # D1, D2: on the frozen cases
    acc2_not3, befores_missed, befores = [], [], 0
    for tag, c in cases:
        for key in ("before", "after", "before_v02", "after_v02"):
            p = c.get(key)
            if p is None:
                continue
            e2, _ = analyze2(p)
            e3, _ = v3(p)
            if not e2 and e3:
                acc2_not3.append(f"{tag} {c['id']} {key}")
            if key.startswith("before"):
                befores += 1
                if not e3:
                    befores_missed.append(f"{tag} {c['id']} {key}")
    out["D1"] = {"prediction": "every program v0.2 accepts stays accepted",
                 "held": not acc2_not3, "counter_examples": acc2_not3}
    out["D2"] = {"prediction": "every buggy version of studies 1-4 is still flagged",
                 "held": not befores_missed, "buggy programs": befores, "missed": befores_missed}

    C4 = {c["id"]: c for t, c in cases if t == "study 4"}
    C3 = {c["id"]: c for t, c in cases if t == "study 3"}
    sens = _load("evaluation/study4/sensitivity.py", "sens")

    # D3: Vault
    a = C4["S4-190"]["after"]
    s2 = sens.with_body(a, [("read", "sec", "lease_via_cache"),
                            ("check", "sec", 1_600, {"fresh": [], "Expired": FAIL}),
                            ("loop", [("sink", "renew", "sec"), ("read", "sec", "lease_via_cache"),
                                      ("check", "sec", 1_600, {"fresh": [("sleep", 4_400)],
                                                               "Expired": FAIL})])])
    e_frozen, _ = v3(a)
    first = {e.loc for e in e_frozen}
    out["D3"] = {"prediction": "Vault S2 accepted; frozen fix rejected only at the unguarded first renewal",
                 "S2": verdict(s2), "S2 v0.2": "accepted" if not analyze2(s2)[0] else "rejected",
                 "frozen fix": verdict(a), "frozen fix error locations": sorted(first),
                 "held": verdict(s2) == "accepted" and bool(e_frozen) and first == {"1.0"}}

    # D4: kubectl
    e, _ = v3(C4["S4-511"]["after_v02"])
    msgs = [e_.msg for e_ in e]
    out["D4"] = {"prediction": "kubectl #511 frozen v0.2 fix rejected for Inc, no 'not an object'",
                 "errors": [str(x) for x in e],
                 "held": bool(e) and all("needs Inc" in m for m in msgs)
                 and not any("not an object" in m for m in msgs)}

    # D5: scheduler
    frozen5 = C4["S4-5"]["after_v02"]
    q = copy.deepcopy(frozen5)
    q.sources["victim"] = replace(q.sources["victim"], max_ms=0)
    q.fns["main"].body = [("read", "nnn", "nominator_memory"),
                          ("check", "nnn", 0, {"fresh": [("if", "nnn", [("get", "v", "victim"),
                                                                        ("act", "preempt", None, "v", "uid")],
                                                         [])], "Expired": FAIL})]
    out["D5"] = {"prediction": "#5 frozen v0.2 fix rejected; S5 (uid precondition) accepted",
                 "frozen": verdict(frozen5), "S5": verdict(q),
                 "S5 simulator violating runs (300)": sim(q),
                 "held": verdict(frozen5) == "rejected" and verdict(q) == "accepted"}

    # D6: eviction create (re-conversion)
    b6, f6 = eviction3(False), eviction3(True)
    out["D6"] = {"prediction": "#3 as create with pre absent accepted; buggy version flagged",
                 "re-conversion": True, "before": verdict(b6), "fix": verdict(f6),
                 "simulator before / fix violating runs (300)": [sim(b6), sim(f6)],
                 "held": verdict(b6) == "rejected" and verdict(f6) == "accepted"}

    # D7: refresh on rejection (re-conversions)
    d7 = {"HIVE-20349": hive_fixed(), "KAFKA-8341": kafka_fixed(), "S4-158": etcd158_fixed()}
    v7 = {k: verdict(p) for k, p in d7.items()}
    out["D7"] = {"prediction": "HIVE-20349, KAFKA-8341, etcd #158 with sink_try accepted under A9",
                 "re-conversion": True, "verdicts": v7,
                 "simulator violating runs (300 each)": {k: sim(p) for k, p in d7.items()},
                 "held": all(v.startswith("accepted under A9") for v in v7.values())}

    # D8: OS check and lock
    v43 = verdict(nomad43_fixed())
    out["D8"] = {"prediction": "#43 with OS-checked sink_try accepted under A9; #13 stays not expressible",
                 "re-conversion": True, "#43": v43, "#13": "not expressible (no lock in v0.3)",
                 "held": v43.startswith("accepted under A9")}

    # D9: study 4 part-T fixes as frozen
    v9 = {}
    for cid in ("S4-110", "S4-190", "S4-511"):
        c = C4[cid]
        v9[cid] = {"v0.1 form": verdict(c["after"]), "v0.2 form": verdict(c["after_v02"])}
    out["D9"] = {"prediction": "study 4 part-T fixes as frozen stay rejected (0 of 3)",
                 "verdicts": v9,
                 "held": all(v["v0.1 form"] == "rejected" and v["v0.2 form"] == "rejected"
                             for v in v9.values())}

    # D10: time rule on the buggy versions of all real bugs
    changed = []
    for tag, c in cases:
        for key in ("before", "before_v02"):
            p = c.get(key)
            if p is None:
                continue
            with_t = {(e.fn, e.loc) for e in v3(p)[0]}
            without = {(e.fn, e.loc) for e in v3(p, frozenset({"no_time"}))[0]}
            if bool(with_t) != bool(without):
                changed.append(f"{tag} {c['id']} {key}")
    out["D10"] = {"prediction": "the time rule changes no verdict on any real bug",
                  "buggy versions whose verdict depends on the time rule": changed,
                  "held": not changed}

    out["summary"] = {k: v["held"] for k, v in out.items() if k.startswith("D")}
    with open(os.path.join(HERE, "predictions.json"), "w") as f:
        json.dump(out, f, indent=1, default=str)
    for k, v in out.items():
        if k.startswith("D"):
            print(f"{k} {'held  ' if v['held'] else 'FAILED'} {v['prediction']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
