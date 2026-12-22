"""v0.3 refines v0.2 (DESIGN-v0.3.md, Theorem 3).

On every named program of the repository (the v0.1 and v0.2 example corpora, the
cases of studies 1 to 4 in every form) and on N random programs from each of the
v0.1 and v0.2 generators (sound checker settings), checks:

1. every program the v0.2 checker accepts, the v0.3 checker accepts;
2. where v0.2 reports no "not an object" error, every place v0.3 reports an
   error is a place v0.2 reports one (v0.3's errors are a subset).

It also counts programs v0.2 rejects and v0.3 accepts (the intended effect of
R11-R13), and lists them for the named programs.

Usage: python3 tests/test_refinement3.py [N]
"""
import importlib.util
import json
import os
import random
import sys

HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
from rf.checker2 import check_program as check2   # noqa: E402
from rf.checker3 import check_program as check3   # noqa: E402
from examples.corpus import CORPUS                 # noqa: E402
from examples.corpus2 import CORPUS2               # noqa: E402
import fuzz_soundness as fz1                       # noqa: E402
import fuzz_soundness2 as fz2                      # noqa: E402


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, "..", path))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def named_programs():
    out = [(cid, p) for cid, _, _, p in CORPUS]
    out += [(cid, p) for cid, _, _, p, _ in CORPUS2]
    seen = {id(p) for _, p in out}
    for path, tag in [("evaluation/real-bugs/cases.py", "rb"),
                      ("evaluation/kubernetes/cases/cases.py", "k8s"),
                      ("evaluation/kubernetes-v02/cases.py", "k8s02"),
                      ("evaluation/study3/cases/cases.py", "s3"),
                      ("evaluation/study4/cases/cases.py", "s4")]:
        for c in _load(path, f"{tag}_cases").CASES:
            for key in ("before", "after", "before_v02", "after_v02"):
                p = c.get(key)
                if p is not None and id(p) not in seen:
                    seen.add(id(p))
                    out.append((f"{tag}:{c['id']}/{key}", p))
    return out


def compare(p):
    e2, e3 = check2(p), check3(p)
    l2, l3 = {(e.fn, e.loc) for e in e2}, {(e.fn, e.loc) for e in e3}
    exempt = any("is not an object" in e.msg for e in e2)
    if not e2 and e3:
        return "v0.3 rejects a program v0.2 accepts"
    if not exempt and not l3 <= l2:
        return "v0.3 errors outside v0.2's"
    if e2 and not e3:
        return "now accepted"
    return "same" if l2 == l3 else ("fewer errors" if l3 < l2 else "exempt (not an object)")


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 20000
    report = {"named": {}, "random": {}}
    bad = 0
    for cid, p in named_programs():
        r = compare(p)
        report["named"][cid] = r
        if r.startswith("v0.3"):
            bad += 1
            print("BROKEN:", cid, r)
    tally = {}
    for v in report["named"].values():
        tally[v] = tally.get(v, 0) + 1
    print(f"named programs: {len(report['named'])}; {tally}")
    report["named_now_accepted"] = sorted(c for c, v in report["named"].items() if v == "now accepted")
    for label, gen, seed in [("v0.1 generator", fz1.Gen, 20261214), ("v0.2 generator", fz2.Gen, 20261218)]:
        rng = random.Random(seed)
        t = {}
        for i in range(n):
            r = compare(gen(rng).program(i))
            t[r] = t.get(r, 0) + 1
            if r.startswith("v0.3"):
                bad += 1
        report["random"][label] = dict(t, programs=n)
        print(f"random programs ({label}): {n}; {t}")
    with open(os.path.join(HERE, "..", "results", "refinement3.json"), "w") as f:
        json.dump(report, f, indent=1)
    print("OK" if bad == 0 else f"FAILED ({bad})")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
