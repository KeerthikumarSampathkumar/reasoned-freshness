"""Score the frozen Reasoned Freshness 0.1.0 checker on the Kubernetes controller cases.

    python3 evaluation/kubernetes/evaluate.py

Uses the `score` function and categories of evaluation/real-bugs/evaluate.py unchanged
(METHOD 3). Adds only: the case list, the after-status for fixes not expressible in v0.1
(METHOD 5.4), the M1 computation, and the 10x sensitivity run (METHOD 2, M6).
Refuses to run if the checker or the case files differ from their registered hashes.
"""
import copy
import hashlib
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
RB = os.path.join(ROOT, "evaluation", "real-bugs")


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


rb = _load("real_bugs_evaluate", os.path.join(RB, "evaluate.py"))   # score, frozen_ok, RUNS
from rf.checker import check_program   # noqa: E402  (path set up by the module above)
from rf.runtime import run             # noqa: E402

RUNS = rb.RUNS
WEAKENINGS = ("no_time", "no_pc", "min_derive")
RANK = {"caught at faulty line": 0, "caught at stale use": 0, "caught, other reason": 1, "missed": 2}


def cases_ok():
    with open(os.path.join(HERE, "CASES.sha256")) as f:
        for line in f:
            h, path = line.split()
            with open(os.path.join(ROOT, path), "rb") as g:
                if hashlib.sha256(g.read()).hexdigest() != h:
                    return False
    return True


def scaled(prog, factor):
    p = copy.deepcopy(prog)
    for k, s in p.sinks.items():
        if s.require_ms is not None:
            p.sinks[k] = type(s)(require_ms=s.require_ms * factor, max_ms=s.max_ms)
    return p


def main():
    if not rb.frozen_ok():
        print("checker files differ from FROZEN_CHECKER.sha256; refusing to score")
        return 1
    if not cases_ok():
        print("case files differ from CASES.sha256; refusing to score")
        return 1
    CASES = _load("k8s_cases", os.path.join(HERE, "cases", "cases.py")).CASES

    rows = []
    for c in CASES:
        verdict, errs, at_f, at_u = rb.score(c)
        weak = {o: rb.score(c, frozenset({o}))[0] for o in WEAKENINGS}
        c10 = dict(c, before=scaled(c["before"], 10))
        sens = rb.score(c10)[0]
        if c["after"] is None:
            after_state, after_errs, va = "not expressible", [], None
        else:
            after_errs = [str(e) for e in check_program(c["after"])]
            after_state = "accepted" if not after_errs else "rejected"
            va = sum(1 for s in range(RUNS) if run(c["after"], s).violations)
        vb = sum(1 for s in range(RUNS) if run(c["before"], s).violations)
        m1 = RANK[verdict] == 0 and RANK[weak["no_time"]] > 0
        rows.append({
            "id": c["id"], "project": c["project"], "issue": c["issue"], "commit": c["commit"],
            "title": c["title"], "mechanism": c["mechanism"], "fix_group": c["fix_group"],
            "fix_reverted": c["reverted"], "after_status_declared": c["after_status"],
            "verdict": verdict, "errors_at_faulty_line": at_f, "errors_at_stale_use": at_u,
            "all_errors_before": [str(e) for e in errs],
            "after": after_state, "after_errors": after_errs,
            "weakenings": weak, "sensitivity_10x": sens, "time_rule_needed": m1,
            "simulated_runs": RUNS, "before_runs_with_violation": vb,
            "after_runs_with_violation": va,
        })
        print(f"{c['id']:9} {verdict:22} after {after_state:15} M1 {str(m1):5} "
              f"weak {weak} 10x {sens}  sim before {vb:3}/{RUNS}"
              + (f" after {va:3}/{RUNS}" if va is not None else ""))
        for e in (at_f + at_u)[:2]:
            print(f"          {e}")
        for e in after_errs[:2]:
            print(f"          after: {e}")

    with open(os.path.join(HERE, "results.json"), "w") as f:
        json.dump(rows, f, indent=1)
    tally = {}
    for r in rows:
        tally[r["verdict"]] = tally.get(r["verdict"], 0) + 1
    after = {}
    for r in rows:
        after[r["after"]] = after.get(r["after"], 0) + 1
    m1 = [r["id"] for r in rows if r["time_rule_needed"]]
    print("\nM1 (time rule needed):", len(m1), m1)
    print("M2:", tally)
    print("M3:", after)
    written = [r for r in rows if r["after_runs_with_violation"] is not None]
    print("M5 strict (violations before, none after; written fixes only):",
          sum(1 for r in written if r["before_runs_with_violation"] > 0
              and r["after_runs_with_violation"] == 0), "of", len(written),
          "| cases with violations before:",
          sum(1 for r in rows if r["before_runs_with_violation"] > 0), "of", len(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main())
