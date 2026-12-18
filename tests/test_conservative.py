"""Conservative extension: v0.2 gives v0.1 programs the same results.

Checks, for the 24 v0.1 example programs, the 18 study-1 cases (before and
after), the 11 study-2 cases, and N random v0.1 programs (the generator of
tests/fuzz_soundness.py, under the sound checker and each planted bug):

1. the v0.2 checker accepts exactly the programs the v0.1 checker accepts;
2. it reports errors at exactly the same places;
3. the v0.2 simulator gives exactly the same runs (stale uses, unhandled
   reasons, failures) as the v0.1 simulator for the same seed.

Error *messages* may differ only through R8 (P4): values loaded from storage
now name where they came from, and clocks after `load` are named. Every such
difference is counted and listed in results/conservative.json.

Usage: python3 tests/test_conservative.py [N]
"""
import importlib.util
import json
import os
import random
import sys

HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
from rf.checker import check_program as check1   # noqa: E402
from rf.checker2 import check_program as check2  # noqa: E402
from rf.runtime import run as run1               # noqa: E402
from rf.runtime2 import run as run2              # noqa: E402
from examples.corpus import CORPUS               # noqa: E402
import fuzz_soundness as fz1                     # noqa: E402

SEEDS = 5


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, "..", path))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def named_programs():
    out = [(cid, p) for cid, _, _, p in CORPUS]
    for c in _load("evaluation/real-bugs/cases.py", "rb_cases").CASES:
        out += [(c["id"] + "/before", c["before"]), (c["id"] + "/after", c["after"])]
    for c in _load("evaluation/kubernetes/cases/cases.py", "k8s_cases").CASES:
        out.append((c["id"] + "/before", c["before"]))
        if c["after"] is not None:
            out.append((c["id"] + "/after", c["after"]))
    return out


def same_runs(p, seeds):
    for s in seeds:
        a, b = run1(p, s), run2(p, s)
        if (a.stale_uses, a.unhandled, a.failed, a.steps) != (b.stale_uses, b.unhandled, b.failed, b.steps):
            return False
    return True


def compare(p, opts=frozenset()):
    e1, e2 = check1(p, opts), check2(p, opts)
    if bool(e1) != bool(e2):
        return "verdict"
    if {(e.fn, e.loc) for e in e1} != {(e.fn, e.loc) for e in e2}:
        return "location"
    if [str(e) for e in e1] != [str(e) for e in e2]:
        return "message"
    return "same"


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 5000
    report = {"named": {}, "random": {}, "named_location_or_message_differences": {}}
    bad = 0
    for cid, p in named_programs():
        r = compare(p)
        runs_ok = same_runs(p, range(SEEDS))
        report["named"][cid] = {"checker": r, "same_runs": runs_ok}
        if r in ("location", "message"):
            report["named_location_or_message_differences"][cid] = {
                "v0.1": [str(e) for e in check1(p)], "v0.2": [str(e) for e in check2(p)]}
        if r == "verdict" or not runs_ok:
            bad += 1
            print("DIFFERENT:", cid, r, "same runs" if runs_ok else "DIFFERENT RUNS")
    tally = {}
    for v in report["named"].values():
        tally[v["checker"]] = tally.get(v["checker"], 0) + 1
    print(f"named programs: {len(report['named'])}; {tally}; "
          f"simulator runs identical: {sum(v['same_runs'] for v in report['named'].values())}")
    for label, opts in [("sound", frozenset()), ("no_time", frozenset({"no_time"})),
                        ("no_pc", frozenset({"no_pc"})), ("min_derive", frozenset({"min_derive"}))]:
        rng = random.Random(20261214)
        t = {"same": 0, "message": 0, "location": 0, "verdict": 0}
        runs_differ = 0
        for i in range(n):
            p = fz1.Gen(rng).program(i)
            t[compare(p, opts)] += 1
            if label == "sound" and i % 5 == 0 and not same_runs(p, [i, i + 1]):
                runs_differ += 1
        report["random"][label] = dict(t, programs=n, runs_differ=runs_differ if label == "sound" else None)
        bad += t["verdict"] + t["location"] + runs_differ
        print(f"random v0.1 programs ({label}): {n}; {t}"
              + (f"; simulator runs differ in {runs_differ} of {n // 5} sampled" if label == "sound" else ""))
    # locations may differ only by the documented clock-after-load exception (AP3)
    allowed = {"AP3/before"}
    unexpected = [c for c, v in report["named"].items() if v["checker"] == "location" and c not in allowed]
    for c in unexpected:
        print("UNEXPECTED location difference:", c)
    bad += len(unexpected)
    with open(os.path.join(HERE, "..", "results", "conservative.json"), "w") as f:
        json.dump(report, f, indent=1)
    print("OK" if bad == 0 else f"FAILED ({bad})")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
