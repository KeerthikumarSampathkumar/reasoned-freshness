"""Run every example program: checker verdict, then many simulated runs.

Expected: every verdict matches, and accepted programs never misbehave.
For rejected programs it also reports how often the misbehaviour the
checker warned about really happened in simulation.
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from rf.checker import check_program   # noqa: E402
from rf.runtime import run             # noqa: E402
from examples.corpus import CORPUS     # noqa: E402

RUNS = 300


def main():
    rows, ok_all, bad_accepted = [], True, 0
    for cid, desc, expect, p in CORPUS:
        errs = check_program(p)
        verdict = "accept" if not errs else "reject"
        viol = sum(1 for s in range(RUNS) if run(p, s).violations)
        if verdict == "accept" and viol:
            bad_accepted += 1
        match = verdict == expect
        ok_all &= match
        rows.append({"id": cid, "description": desc, "expected": expect, "verdict": verdict,
                     "match": match, "runs": RUNS, "runs_with_violation": viol,
                     "errors": [str(e) for e in errs]})
        print(f"{cid} {'OK ' if match else 'BAD'} {verdict:6} violations {viol:3}/{RUNS}  {desc}")
        for e in errs[:2]:
            print(f"      {e}")
    print(f"\n{sum(r['match'] for r in rows)}/{len(rows)} verdicts as expected; "
          f"accepted programs with violations: {bad_accepted}")
    out = os.path.join(os.path.dirname(__file__), "..", "results", "corpus_results.json")
    with open(out, "w") as f:
        json.dump(rows, f, indent=1)
    return 0 if ok_all and not bad_accepted else 1


if __name__ == "__main__":
    sys.exit(main())
