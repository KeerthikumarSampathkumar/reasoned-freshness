"""Run the v0.2 example programs: verdicts, assumptions, and simulated runs.

For every program: the v0.2 checker's verdict and assumptions must match the
expected ones; accepted programs must show no violation in RUNS simulated runs;
for rejected programs the number of runs with a violation is reported (a
rejection with no violation found is a place where v0.2 is stricter than the
model needs, which is allowed but worth knowing).
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from rf.checker2 import analyze     # noqa: E402
from rf.runtime2 import run         # noqa: E402
from examples.corpus2 import CORPUS2  # noqa: E402

RUNS = 400


def main():
    ok, rows = True, []
    for cid, desc, expect, p, assume in CORPUS2:
        errs, assumptions = analyze(p)
        verdict = "accept" if not errs else "reject"
        bad = sum(1 for s in range(RUNS) if run(p, s).violations)
        applied = sum(run(p, s).acts_applied for s in range(0, RUNS, 10))
        good = verdict == expect and (verdict == "reject" or (bad == 0 and tuple(assumptions) == assume))
        ok &= good
        rows.append({"id": cid, "description": desc, "expected": expect, "verdict": verdict,
                     "assumptions": assumptions, "runs": RUNS, "runs_with_violation": bad,
                     "errors": [str(e) for e in errs]})
        mark = "ok " if good else "BAD"
        print(f"{mark} {cid} {verdict:6} (expected {expect:6}) violations {bad:3}/{RUNS}"
              f"  acts applied (sample) {applied:3}  {', '.join(assumptions)}")
        if not good:
            for e in errs[:3]:
                print("      ", e)
    out = os.path.join(os.path.dirname(__file__), "..", "results", "corpus2.json")
    with open(out, "w") as f:
        json.dump(rows, f, indent=1)
    n = len(CORPUS2)
    print(f"{sum(1 for r in rows if r['verdict'] == r['expected'])}/{n} verdicts as expected; "
          f"accepted programs with violations: "
          f"{sum(1 for r in rows if r['verdict'] == 'accept' and r['runs_with_violation'])}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
