"""Re-score the 11 study-2 Kubernetes cases under v0.2. DESIGN DATA, NOT EVIDENCE.

For each case: the v0.2 verdict on `before` and `after`, the assumptions an
acceptance relies on, the same with no snapshot declared, 300 simulated runs of
each version, and, for each `after` that v0.2 rejects, a 3,000-run seeded search
for a run that breaks the action's requirement (separating "v0.2 cannot prove
it" from "it fails in the model"). Compared with the predictions registered in
DESIGN-v0.2.md section 8.

Writes results.json next to this file.
"""
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
from rf.checker2 import analyze   # noqa: E402
from rf.runtime2 import run       # noqa: E402

RUNS, SEARCH = 300, 3000


def load_cases():
    spec = importlib.util.spec_from_file_location("k8s_v02_cases", os.path.join(HERE, "cases.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def verdict(p):
    errs, assumptions = analyze(p)
    if errs:
        return "rejected", [], [str(e) for e in errs]
    return ("accepted under " + ", ".join(a.split(" (")[0] for a in assumptions)
            if any(a.startswith("A7") for a in assumptions) else "accepted"), assumptions, []


def violations(p, n, start=0):
    bad, example = 0, None
    for s in range(start, start + n):
        rep = run(p, s)
        if rep.violations:
            bad += 1
            if example is None:
                example = {"seed": s, "inc": [list(map(str, x)) for x in rep.inc_violations[:2]],
                           "rollback": [list(map(str, x)) for x in rep.rollback_violations[:2]],
                           "mono": [list(map(str, x)) for x in rep.mono_violations[:2]]}
    return bad, example


def main():
    m = load_cases()
    rows = []
    for c in m.CASES:
        vb, _, eb = verdict(c["before"])
        va, aa, ea = verdict(c["after"])
        vn, _, _ = verdict(m.without_snapshot(c["after"]))
        bad_b, _ = violations(c["before"], RUNS)
        bad_a, _ = violations(c["after"], RUNS)
        search = None
        if va == "rejected":
            n, ex = violations(c["after"], SEARCH, start=10_000)
            search = {"runs": SEARCH, "runs_with_violation": n, "first": ex}
        held = (va == c["predicted"] or (va.startswith("accepted under") and
                                         c["predicted"].startswith("accepted under")))
        rows.append({"id": c["id"], "kind": c["kind"], "project": c["project"], "commit": c["commit"],
                     "before": vb, "before_errors": eb, "after": va, "after_assumptions": aa,
                     "after_errors": ea, "after_without_snapshot": vn,
                     "predicted": c["predicted"], "predicted_why": c["predicted_why"],
                     "prediction_held": held, "note": c.get("note", ""),
                     "simulated_before": f"{bad_b}/{RUNS}", "simulated_after": f"{bad_a}/{RUNS}",
                     "search_after": search})
        s = f"  search {search['runs_with_violation']}/{SEARCH}" if search else ""
        print(f"{c['id']:10} {c['kind']:4} before: {vb:9} after: {va:26} no-snapshot: {vn:9} "
              f"predicted: {c['predicted']:18} {'held' if held else 'MISSED'}   "
              f"sim before {bad_b:3}/{RUNS} after {bad_a:3}/{RUNS}{s}")
    with open(os.path.join(HERE, "results.json"), "w") as f:
        json.dump(rows, f, indent=1)
    tally = {}
    for r in rows:
        tally[r["after"]] = tally.get(r["after"], 0) + 1
    print(f"before flagged: {sum(r['before'] == 'rejected' for r in rows)}/{len(rows)}; after: {tally}; "
          f"predictions held: {sum(r['prediction_held'] for r in rows)}/{len(rows)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
