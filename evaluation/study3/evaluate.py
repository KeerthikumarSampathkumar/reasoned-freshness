"""Study 3, phase 3: score the frozen checkers on the frozen part-T cases.

    python3 evaluation/study3/evaluate.py

Refuses to run unless the v0.1 checker (evaluation/real-bugs/FROZEN_CHECKER.sha256), the v0.2
checker (FROZEN_CHECKER_V02.sha256) and the cases (CASES.sha256) all match their hashes.
Uses study 1's `score` and `locate` unchanged (METHOD section 3). Part V has no qualifying case
(SCREENING.md), so only part T is scored.

Measures (METHOD section 2): T-M1 (time rule needed), T-M2 verdicts, T-M3 fixes accepted,
T-M4 other weakenings, T-M5 simulator reproduction (300 seeded runs), T-M6 10x sensitivity
(every source's max_ms and every sink's requirement multiplied by 10), T-M7 v0.2 verdicts,
and the B0 baseline (METHOD section 6).
"""
import hashlib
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
from rf.runtime import run as run1                   # noqa: E402
from rf.runtime2 import run as run2                  # noqa: E402

RUNS = 300


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, path))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def hashes_ok(path):
    with open(os.path.join(ROOT, path)) as f:
        for line in f:
            h, p = line.split()
            with open(os.path.join(ROOT, p), "rb") as g:
                if hashlib.sha256(g.read()).hexdigest() != h:
                    return False, p
    return True, None


def scale(p, k):
    """T-M6: the same program with every source's read time and every sink's bound times k."""
    q = type(p)(p.name, {n: (replace(s, max_ms=None if s.max_ms is None else s.max_ms * k))
                         for n, s in p.sources.items()},
                {n: replace(s, require_ms=None if s.require_ms is None else s.require_ms * k,
                            max_ms=None if s.max_ms is None else s.max_ms * k)
                 for n, s in p.sinks.items()}, dict(p.cells))
    q.fns = dict(p.fns)
    return q


def baseline_b0(p):
    """B0: flag every sink that receives data from a read with no check on the same path, with
    no time rule, no identity rule and no preconditions (METHOD section 6)."""
    flagged = []

    def walk(stmts, checked, loc):
        checked = set(checked)
        for i, s in enumerate(stmts):
            l = f"{loc}{i}"
            if s[0] in ("read", "load"):
                checked.discard(s[1])
            elif s[0] == "check":
                for k, blk in s[3].items():
                    walk(blk, checked | ({s[1]} if k == "fresh" else set()), f"{l}.{k}.")
            elif s[0] == "if":
                walk(s[2], checked, f"{l}.then.")
                walk(s[3], checked, f"{l}.else.")
            elif s[0] == "sink" and s[2] not in checked:
                flagged.append(l)
    walk(p.fns["main"].body, set(), "")
    return flagged


def main():
    for path in ("evaluation/real-bugs/FROZEN_CHECKER.sha256",
                 "evaluation/study3/FROZEN_CHECKER_V02.sha256",
                 "evaluation/study3/CASES.sha256"):
        ok, bad = hashes_ok(path)
        if not ok:
            print(f"{bad} differs from {path}; refusing to score")
            return 1
    ev1 = _load("evaluation/real-bugs/evaluate.py", "study1_evaluate")
    cases = _load("evaluation/study3/cases/cases.py", "study3_cases").CASES
    rows, m1 = [], []
    for c in cases:
        verdict, errs, at_f, at_u = ev1.score(c)
        weak = {o: ev1.score(c, frozenset({o}))[0] for o in ("no_time", "no_pc", "min_derive")}
        rank = ["missed", "caught, other reason", "caught at stale use", "caught at faulty line"]
        time_needed = (verdict in ("caught at faulty line", "caught at stale use")
                       and rank.index(weak["no_time"]) < rank.index(verdict))
        if time_needed:
            m1.append(c["id"])
        big = dict(c, before=scale(c["before"], 10))
        v10 = ev1.score(big)[0]
        e2_before, a2_before = analyze2(c["before_v02"])
        after = c["after"]
        if after is None:
            after_v01 = after_v02 = "not expressible"
            sim_after = None
        else:
            after_v01 = "accepted" if not check1(after) else "rejected"
            e2, a2 = analyze2(c["after_v02"])
            after_v02 = ("accepted" if not e2 else "rejected") + (
                f" under {', '.join(a2)}" if (a2 and not e2) else "")
            sim_after = sum(1 for s in range(RUNS) if run1(after, s).violations)
        sim_before = sum(1 for s in range(RUNS) if run1(c["before"], s).violations)
        sim_before_v02 = sum(1 for s in range(RUNS) if run2(c["before_v02"], s).violations)
        row = {
            "id": c["id"], "project": c["project"], "commit": c["commit"], "title": c["title"],
            "mechanism": c["mechanism"],
            "T-M2 verdict (v0.1)": verdict, "errors": [str(e) for e in errs],
            "errors_at_faulty_line": at_f, "errors_at_stale_use": at_u,
            "T-M1 time rule needed": time_needed,
            "T-M4 weakenings": weak,
            "T-M3 fix (v0.1)": after_v01, "after_status": c["after_status"],
            "T-M5 simulator before (violating runs)": f"{sim_before}/{RUNS}",
            "T-M5 simulator after (violating runs)": None if sim_after is None else f"{sim_after}/{RUNS}",
            "T-M6 verdict at 10x": v10,
            "T-M7 before (v0.2)": "flagged" if e2_before else "accepted",
            "T-M7 before errors (v0.2)": [str(e) for e in e2_before],
            "T-M7 fix (v0.2)": after_v02,
            "T-M7 simulator before v0.2 (violating runs)": f"{sim_before_v02}/{RUNS}",
            "B0 flagged sinks (before)": baseline_b0(c["before"]),
            "B0 flagged sinks (after)": None if after is None else baseline_b0(after),
        }
        rows.append(row)
        print(f"{c['id']:12} v0.1: {verdict:22} no_time: {weak['no_time']:22} time rule needed: "
              f"{str(time_needed):5} fix v0.1: {after_v01:16} v0.2 before: {row['T-M7 before (v0.2)']:8} "
              f"fix v0.2: {after_v02:16} sim before {sim_before}/{RUNS}"
              + ("" if sim_after is None else f" after {sim_after}/{RUNS}")
              + f"  B0 before {len(row['B0 flagged sinks (before)'])}")
    summary = {"cases": len(rows), "T-M1": len(m1), "T-M1 cases": m1,
               "interpretation (METHOD section 2)":
                   ("the time rule caught at least one real bug the rest of the checker missed"
                    if m1 else ("clear negative result for the time rule" if len(rows) >= 5 else
                                "time rule still untested: T-M1 = 0 with fewer than 5 qualifying cases"))}
    with open(os.path.join(HERE, "results.json"), "w") as f:
        json.dump({"summary": summary, "cases": rows}, f, indent=1)
    print(json.dumps(summary, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
