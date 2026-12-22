"""Study 5, phase 3 review: conversion errors found after the freeze, with corrected verdicts.

    python3 evaluation/study5/review.py

The frozen cases are not changed (METHOD 5.3). Each error found while reading the scores is
corrected here in a copy of the case, and the corrected verdict is reported separately in
review.json next to the frozen verdict.
"""
import importlib.util, json, os, sys
from dataclasses import replace
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..", "..")
sys.path.insert(0, ROOT)
from rf.checker import check_program as check1        # noqa: E402
from rf.checker3 import analyze as analyze3            # noqa: E402
from rf.ir import Cell                                 # noqa: E402
from rf.runtime import run as run1                     # noqa: E402
from rf.runtime3 import run as run3                    # noqa: E402

spec = importlib.util.spec_from_file_location("c5", os.path.join(HERE, "cases", "cases.py"))
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
C = {c["id"]: c for c in m.CASES}
FAIL = [("fail", "x")]


def with_body(p, body, cells=None):
    q = type(p)(p.name, p.sources, p.sinks, p.cells if cells is None else cells)
    q.fns = dict(p.fns); q.fns["main"] = replace(p.fns["main"], body=body)
    return q


def verdicts(p):
    e1 = check1(p); e3, a3 = analyze3(p)
    r = {"v0.1": "accepted" if not e1 else "rejected", "v0.3": "accepted" if not e3 else "rejected",
         "v0.1 errors": [str(x) for x in e1]}
    if not e1:
        r["simulator v0.1 (violating runs of 300)"] = sum(1 for s in range(300) if run1(p, s).violations)
    if not e3:
        r["simulator v0.3 (violating runs of 300)"] = sum(1 for s in range(300) if run3(p, s).violations)
    return r

out = {}
# E1 #221: the Superseded arm reads the newer context without a check; CONVERSION.md's own rule
# writes a re-read as read + check.
a = C["S5-221"]["after"]; body = list(a.fns["main"].body)
chk = body[2]
arms = dict(chk[3]); arms["Superseded"] = [("read", "pc2", "push_context"),
    ("check", "pc2", 0, {"fresh": [("sink", "push_to_proxy", "pc2")], "_": FAIL})]
fixed = with_body(a, body[:2] + [(chk[0], chk[1], chk[2], arms)])
out["S5-221"] = {"error": "E1: re-read in the Superseded arm written without a check (CONVERSION "
                 "rule: re-read = read + check)", "frozen fix verdict": "rejected (all three)",
                 "corrected": verdicts(fixed)}
# E2 #520 and #525: cells declared without the reasons every stored observation can have
# (Expired, Unknown), as study 4 #110 declared them.
for cid, cell in (("S5-520", "activity_info"), ("S5-525", "load_data")):
    res = {}
    for ver in ("before", "after"):
        p = C[cid][ver]
        cells = dict(p.cells); cells[cell] = Cell(frozenset({"Expired", "Unknown", "Superseded"}))
        res[ver] = verdicts(with_body(p, p.fns["main"].body, cells))
    out[cid] = {"error": f"E2: cell {cell} declared without Expired, Unknown",
                "frozen fix verdict": "rejected (all three)", "corrected": res}
json.dump(out, open(os.path.join(HERE, "review_corrections.json"), "w"), indent=1)
print(json.dumps(out, indent=1))
