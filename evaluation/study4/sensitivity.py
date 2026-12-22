"""Study 4: sensitivity variants, written AFTER the first scoring run (22 December 2026).

    python3 evaluation/study4/sensitivity.py

Not results. Each variant changes one named thing in a frozen case's fix (or before) and
re-runs the frozen checker, to show which reported verdicts depend on that thing. The frozen
cases (cases/cases.py) and their verdicts (results.json) are unchanged.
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
from rf.checker import check_program as check1      # noqa: E402
from rf.checker2 import analyze as analyze2          # noqa: E402

FAIL = [("fail", "x")]


def load_cases():
    spec = importlib.util.spec_from_file_location("c4", os.path.join(HERE, "cases", "cases.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return {c["id"]: c for c in m.CASES}


def with_body(p, body, sources=None):
    q = copy.deepcopy(p)
    q.fns["main"].body = body
    if sources:
        q.sources.update(sources)
    return q


def v1(p):
    e = check1(p)
    return "accepted" if not e else f"rejected ({len(e)} errors)"


def v2(p):
    e, a = analyze2(p)
    return ("accepted" + (f" under {', '.join(sorted(a))}" if a else "")) if not e \
        else f"rejected ({len(e)} errors)"


def main():
    C = load_cases()
    out = []

    # S1. #110: a missing metadata file or a last-seen time in the future also refuses to start
    a = C["S4-110"]["after"]
    b = copy.deepcopy(a.fns["main"].body)
    b[4] = ("check", "s", 604_800_000, {"fresh": [("sink", "rejoin", "s")],
                                         "Expired": FAIL, "Unknown": FAIL, "Future": FAIL})
    out.append(("S4-110", "Unknown and Future arms refuse instead of rejoining", "v0.1",
                v1(a), v1(with_body(a, b))))

    # S2. #190: the first renewal is also guarded by the same check
    a = C["S4-190"]["after"]
    b = [("read", "sec", "lease_via_cache"),
         ("check", "sec", 1_600, {"fresh": [], "Expired": FAIL}),
         ("loop", [("sink", "renew", "sec"), ("read", "sec", "lease_via_cache"),
                   ("check", "sec", 1_600, {"fresh": [("sleep", 4_400)], "Expired": FAIL})])]
    out.append(("S4-190", "first renewal also guarded (check before the loop)", "v0.1",
                v1(a), v1(with_body(a, b))))

    # S3. #511 (v0.1): initial LIST checked, and no keep-old path (re-read always used)
    a = C["S4-511"]["after"]
    b = [("read", "pod", "pod_list"),
         ("check", "pod", 0, {"fresh": [], "Expired": FAIL}),
         ("derive", "active", ["pod"], "copy"),
         ("sink", "evict", "active"),
         ("loop", [("derive", "d", ["active"], "DeletionTimestamp set"),
                   ("if", "d", [], [("sleep", 5_000), ("read", "active", "pod_get"),
                                    ("check", "active", 0, {"fresh": [], "Expired": FAIL}),
                                    ("sink", "evict", "active")])])]
    out.append(("S4-511", "initial list checked; re-read always used (no keep-old path)", "v0.1",
                v1(a), v1(with_body(a, b))))
    b_keepold = copy.deepcopy(b)
    b_keepold[4] = ("loop", [("derive", "d", ["active"], "DeletionTimestamp set"),
                             ("if", "d", [], [("sleep", 5_000),
                                              ("derive", "ok", [], "getPodFn succeeded"),
                                              ("if", "ok", [("read", "active", "pod_get"),
                                                            ("check", "active", 0,
                                                             {"fresh": [], "Expired": FAIL})], []),
                                              ("sink", "evict", "active")])])
    out.append(("S4-511", "initial list checked; keep-old path kept as in the fix", "v0.1",
                v1(a), v1(with_body(a, b_keepold))))

    # S4. #511 (v0.2): no keep-old path
    a = C["S4-511"]["after_v02"]
    b = [("get", "pod", "pod"), ("act", "evict", None, "pod", None),
         ("loop", [("field", "d", "pod", "deleting"),
                   ("if", "d", [], [("sleep", 5_000), ("get", "pod", "pod"),
                                    ("check", "pod", 0, {"fresh": [], "Expired": FAIL,
                                                         "Superseded": FAIL}),
                                    ("act", "evict", None, "pod", None)])])]
    out.append(("S4-511", "re-read always used (no keep-old path)", "v0.2",
                v2(a), v2(with_body(a, b))))

    # S5. #5 (v0.2): the victim list read with no read time (in-memory snapshot)
    a = C["S4-5"]["after_v02"]
    q = copy.deepcopy(a)
    q.sources["victim"] = replace(q.sources["victim"], max_ms=0)
    out.append(("S4-5", "victim view read in 0 ms (in-memory snapshot)", "v0.2", v2(a), v2(q)))
    q2 = copy.deepcopy(q)
    q2.fns["main"].body = [
        ("read", "nnn", "nominator_memory"),
        ("check", "nnn", 0, {"fresh": [("if", "nnn", [("get", "v", "victim"),
                                                      ("act", "preempt", None, "v", "uid")], [])],
                             "Expired": FAIL})]
    out.append(("S4-5", "victim view in 0 ms and victims deleted with a UID precondition",
                "v0.2", v2(a), v2(q2)))

    rows = [dict(zip(("case", "variant", "checker", "frozen verdict", "variant verdict"), r))
            for r in out]
    for r in rows:
        print(f"{r['case']:7} {r['checker']}  {r['frozen verdict']:24} -> {r['variant verdict']:24}"
              f"  {r['variant']}")
    with open(os.path.join(HERE, "sensitivity.json"), "w") as f:
        json.dump(rows, f, indent=1)


if __name__ == "__main__":
    main()
