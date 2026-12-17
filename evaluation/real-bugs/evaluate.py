"""Score the frozen checker on the 18 real-bug cases.

    python3 evaluation/real-bugs/evaluate.py
"""
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)
from rf.checker import check_program   # noqa: E402
from rf.runtime import run             # noqa: E402
from cases import CASES                # noqa: E402

RUNS = 300


def frozen_ok():
    want = {}
    with open(os.path.join(HERE, "FROZEN_CHECKER.sha256")) as f:
        for line in f:
            h, path = line.split()
            want[path] = h
    for path, h in want.items():
        with open(os.path.join(ROOT, path), "rb") as f:
            if hashlib.sha256(f.read()).hexdigest() != h:
                return False
    return True


def locate(prog, marker):
    fn, op, key = marker
    found = []

    def match(s):
        if s[0] != op:
            return False
        if op == "sink":
            return (s[1], s[2]) == tuple(key)
        return s[1] == key

    def walk(stmts, prefix):
        for i, s in enumerate(stmts):
            loc = f"{prefix}{i}"
            if match(s):
                found.append(loc)
            if s[0] == "check":
                for k, blk in s[3].items():
                    walk(blk, f"{loc}.{k}.")
            elif s[0] == "if":
                walk(s[2], f"{loc}.then.")
                walk(s[3], f"{loc}.else.")
            elif s[0] == "loop":
                walk(s[1], f"{loc}.")
    walk(prog.fns[fn].body, "")
    if len(found) != 1:
        raise SystemExit(f"marker {marker} found {len(found)} times")
    return fn, found[0]


def score(c, opts=frozenset()):
    errs = check_program(c["before"], opts)
    ffn, floc = locate(c["before"], c["faulty"])
    ufn, uloc = locate(c["before"], c["use"])
    at_faulty = [str(e) for e in errs if e.fn == ffn and e.loc == floc]
    at_use = [str(e) for e in errs if e.fn == ufn and e.loc == uloc and "not proven fresh" in e.msg]
    if at_faulty and (c["reason_matches"] or (ffn, floc) != (ufn, uloc)):
        verdict = "caught at faulty line"
    elif at_use and c["reason_matches"]:
        verdict = "caught at stale use"
    elif at_faulty or at_use:
        verdict = "caught, other reason"
    else:
        verdict = "missed"
    return verdict, errs, at_faulty, at_use


def main():
    if not frozen_ok():
        print("checker files differ from FROZEN_CHECKER.sha256; refusing to score")
        return 1
    rows = []
    for c in CASES:
        verdict, errs, at_f, at_u = score(c)
        after_errs = check_program(c["after"])
        ablation = {o: score(c, frozenset({o}))[0] for o in ("no_time", "no_pc", "min_derive")}
        vb = sum(1 for s in range(RUNS) if run(c["before"], s).violations)
        va = sum(1 for s in range(RUNS) if run(c["after"], s).violations)
        rows.append({
            "id": c["id"], "project": c["project"], "commit": c["commit"], "title": c["title"],
            "bug_class": c["bug_class"], "verdict": verdict,
            "errors_at_faulty_line": at_f, "errors_at_stale_use": at_u,
            "all_errors_before": [str(e) for e in errs],
            "after_accepted": not after_errs, "after_errors": [str(e) for e in after_errs],
            "ablation": ablation,
            "simulated_runs": RUNS, "before_runs_with_violation": vb, "after_runs_with_violation": va,
        })
        print(f"{c['id']:5} {verdict:24} after {'accepted' if not after_errs else 'REJECTED'}"
              f"  sim before {vb:3}/{RUNS} after {va:3}/{RUNS}  ablation {ablation}")
        for e in (at_f + at_u)[:2]:
            print(f"        {e}")
        for e in after_errs[:2]:
            print(f"        after: {e}")
    with open(os.path.join(HERE, "results.json"), "w") as f:
        json.dump(rows, f, indent=1)
    tally = {}
    for r in rows:
        tally[r["verdict"]] = tally.get(r["verdict"], 0) + 1
    print("\n", tally, "| after accepted:", sum(r["after_accepted"] for r in rows), "/", len(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main())
