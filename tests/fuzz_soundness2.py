"""Randomised soundness test for v0.2.

Generates random programs over an owner object and one or two child objects,
with randomly chosen declarations (cache or direct view, ordered or not, shared
snapshot or not, strong or weak link) and random actions (delete, apply a
spec, resize) reached through random mixtures of: decisions on stable or plain
fields, then- or else-branches, link checks, version checks, monotone guards,
preconditions (none, uid, ver), re-reads, waits, loops and v0.1 statements.
Many programs are near-misses of correct patterns, so both verdicts occur.

For every program the v0.2 checker accepts, the simulator runs it many times
and the core claim is tested against the ground truth:

    accepted  =>  no violation of Age, Inc, NoRollback or Mono, and no
                  unhandled arm, in any run (given assumptions A1-A8).

Usage:
    python3 tests/fuzz_soundness2.py [N]                # sound checker
    python3 tests/fuzz_soundness2.py [N] --weakened     # planted bugs W1-W8 must be found
    python3 tests/fuzz_soundness2.py [N] --contract-breach   # A3, A5, A7 broken
"""
import json
import os
import random
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from rf.ir import Program, Fn, Source, Cell  # noqa: E402
from rf.ir2 import ObjSource, Act               # noqa: E402
from rf.checker2 import analyze                 # noqa: E402
from rf.runtime2 import run                     # noqa: E402

RUNS_ACCEPTED = 20
RUNS_REJECTED = 3
FAIL = [("fail", "x")]


def declarations(r):
    snap_o = r.random() < 0.35
    own = ObjSource(fields=(("deleting", "stable"), ("spec", "plain"), ("gen", "monotone")),
                    ordered=r.random() < 0.7, snapshot="S" if snap_o else None,
                    has_ts=r.random() < 0.2, max_ms=r.choice([5, 20, None]))
    kids = {}
    for name in ("kid", "kid2"):
        link = "link_strong" if r.random() < 0.65 else "link_weak"
        kids[name] = ObjSource(fields=(("owner_ref", link), ("data", "plain"), ("size", "monotone"),
                                       ("witness", "witness")), owner="own",
                               snapshot="S" if (snap_o and r.random() < 0.7) else
                               ("T" if r.random() < 0.1 else None),
                               has_ts=r.random() < 0.25, ordered=r.random() < 0.5,
                               max_ms=r.choice([5, 20]))
    srcs = {"own": own, **kids, "sensor": Source(clock="mono", max_ms=2),
            "feed": Source(clock="mono", may_lack_ts=True, max_ms=20)}
    acts = {
        "delete": Act(require=frozenset({"inc"}), effect="delete"),
        "apply_spec": Act(require=frozenset(r.choice([{"norollback"}, {"norollback"}, {"norollback", "inc"}])),
                          effect="update", witness_from="own"),
        "resize": Act(require=frozenset({"mono"}), effect="update", mono_field="size",
                      server_mono=r.random() < 0.2),
        "touch": Act(require=frozenset({"inc"}), age_ms=r.choice([None, 0, 100]), effect="update"),
    }
    return srcs, acts


class Gen:
    def __init__(self, r):
        self.r, self.n = r, 0

    def v(self, p):
        self.n += 1
        return f"{p}{self.n}"

    def noise(self):
        r = self.r
        return r.choice([[], [], [("sleep", r.choice([1, 10, 50]))], [("await", r.choice([5, None]))],
                         [("read", self.v("a"), "sensor")]])

    def pre(self):
        return self.r.choice([None, "uid", "ver", "uid", "ver"])

    def arms(self, names, good, bad_pool):
        r, out = self.r, {}
        for n in names:
            if r.random() < 0.05:
                continue                                  # forget an arm
            out[n] = good if n == names[0] else (FAIL if r.random() < 0.8 else bad_pool)
        if r.random() < 0.05:
            out["_"] = FAIL
        return out

    def delete_child(self):
        r = self.r
        o, c, d = self.v("o"), self.v("c"), self.v("d")
        kid = r.choice(["kid", "kid2"])
        fld = "deleting" if r.random() < 0.8 else "spec"
        body = [("get", o, "own")] + self.noise() + [("field", d, o, fld)]
        if r.random() < 0.1:
            d2 = self.v("dd")
            body.append(("derive", d2, [d], "any"))
            d = d2
        target = c if r.random() < 0.9 else o
        act = [("act", r.choice(["delete", "delete", "touch"]), None, target, self.pre())]
        if r.random() < 0.15:
            act = [("get", c, kid)] + act                     # re-read before acting
        inner = [("get", c, kid)] + self.noise()
        if r.random() < 0.7:
            inner.append(("check_link", c, o, self.arms(["Linked", "Unlinked", "Unknown"],
                                                        self.noise() + act, act)))
        else:
            inner += act
        then_b, else_b = (inner, []) if r.random() < 0.85 else ([], inner)
        body.append(("if", d, then_b, else_b))
        return body

    def apply_spec(self):
        r = self.r
        o, t, w, s = self.v("o"), self.v("t"), self.v("w"), self.v("s")
        kid = r.choice(["kid", "kid2"])
        act = [("field", s, o, "spec"), ("act", "apply_spec", s, t, self.pre())]
        body = [("get", o, "own"), ("get", t, kid)] + self.noise() + [("field", w, t, "witness")]
        if r.random() < 0.85:
            body.append(("check_version", o, w, self.arms(["NotOlder", "Older", "Unknown"],
                                                         self.noise() + act, act)))
        else:
            body += act
        return body

    def resize(self):
        r = self.r
        n, t = self.v("n"), self.v("t")
        kid = r.choice(["kid", "kid2"])
        src = r.choice([("read", n, "sensor"), ("const", n, r.randint(0, 6))])
        act = [("act", "resize", n, t, self.pre())]
        body = [src, ("get", t, kid)] + self.noise()
        if r.random() < 0.8:
            body.append(("check_ge", n, t, "size", self.arms(["Ok", "Below"], self.noise() + act, act)))
        else:
            body += act
        return body

    def fresh_target(self):
        r = self.r
        y, d = self.v("y"), self.v("d")
        kid = r.choice(["kid", "kid2"])
        act = ("act", r.choice(["delete", "touch"]), None, y, self.pre())
        return [("get", y, kid), ("check", y, r.choice([0, 0, 10]), {
            "fresh": [("field", d, y, r.choice(["data", "uid"]))] + self.noise() + [("if", d, [act], [])],
            "_": FAIL})]

    def unit(self, depth=0):
        r = self.r
        k = r.choice(["delete_child", "delete_child", "apply_spec", "resize", "fresh_target"])
        body = getattr(self, k)()
        if depth < 1 and r.random() < 0.12:
            body = [("loop", body)]
        elif depth < 1 and r.random() < 0.08:
            body = [("repeat", r.randint(1, 3), body)]
        return body

    def program(self, idx):
        r = self.r
        srcs, acts = declarations(r)
        main = []
        for _ in range(r.randint(1, 3)):
            main += self.unit()
        p = Program(f"fz2_{idx}", srcs, acts, {"cache": Cell(frozenset({"Expired", "Unknown"}))})
        p.fns["main"] = Fn("main", body=main)
        return p


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    n = int(args[0]) if args else 20000
    weakened = "--weakened" in sys.argv
    breach = "--contract-breach" in sys.argv
    configs = [("sound", frozenset(), frozenset(), True)]
    if weakened:
        configs = [
            ("W1 server ignores preconditions", frozenset(), frozenset({"server_ignores_pre"}), True),
            ("W2 plain fields treated as stable", frozenset({"plain_stable"}), frozenset(), True),
            ("W3 weak link without snapshot", frozenset({"weak_no_snap"}), frozenset(), True),
            ("W4 version order on unordered source", frozenset({"unordered_ok"}), frozenset(), True),
            ("W5 lower bound allows a write", frozenset({"ge_allows"}), frozenset(), True),
            ("W6 fail open", frozenset({"fail_open"}), frozenset(), True),
            ("W7 link without precondition", frozenset({"link_no_pre"}), frozenset(), True),
            ("W8 witness without pre ver", frozenset({"witness_no_pre"}), frozenset(), True),
        ]
    if breach:
        configs = [
            ("A3 broken (stable fields cleared)", frozenset(), frozenset({"breach_A3"}), True),
            ("A5 broken (links rewritten)", frozenset(), frozenset({"breach_A5"}), True),
            ("A7 broken (snapshot views lag separately)", frozenset(), frozenset(), False),
        ]
    results = {}
    for label, copts, rweak, contract in configs:
        rng = random.Random(20261218)
        t0 = time.time()
        acc = rej = acc_runs = acc_bad_runs = acc_bad_progs = 0
        acts_applied = runs_with_act = 0
        rej_runs = rej_bad = 0
        assumption_counts = {}
        rule_counts = {}
        examples = []
        for i in range(n):
            p = Gen(rng).program(i)
            used = set()
            errs, assumptions = analyze(p, copts, used)
            if not errs:
                acc += 1
                for u in used:
                    rule_counts[u] = rule_counts.get(u, 0) + 1
                for a in assumptions:
                    assumption_counts[a.split(" (")[0]] = assumption_counts.get(a.split(" (")[0], 0) + 1
                bad = 0
                for s in range(RUNS_ACCEPTED):
                    rep = run(p, i * 1000 + s, rweak, contract)
                    acc_runs += 1
                    acts_applied += rep.acts_applied
                    runs_with_act += rep.acts_applied > 0
                    if rep.violations:
                        bad += 1
                        if len(examples) < 3:
                            examples.append({"program": i, "seed": i * 1000 + s,
                                             "inc": [list(map(str, x)) for x in rep.inc_violations[:2]],
                                             "rollback": [list(map(str, x)) for x in rep.rollback_violations[:2]],
                                             "mono": [list(map(str, x)) for x in rep.mono_violations[:2]],
                                             "stale": [list(map(str, x)) for x in rep.stale_uses[:2]],
                                             "unhandled": [list(map(str, x)) for x in rep.unhandled[:2]]})
                acc_bad_runs += bad
                acc_bad_progs += bool(bad)
            else:
                rej += 1
                for s in range(RUNS_REJECTED):
                    rej_runs += 1
                    rej_bad += bool(run(p, i * 1000 + s).violations)
        res = {"programs": n, "accepted": acc, "rejected": rej,
               "runs_of_accepted": acc_runs, "violating_runs_of_accepted": acc_bad_runs,
               "accepted_programs_with_violation": acc_bad_progs,
               "actions_applied_in_accepted_runs": acts_applied,
               "runs_of_accepted_applying_an_action": runs_with_act,
               "accepted_relying_on": assumption_counts,
               "accepted_programs_using_rule": rule_counts,
               "runs_of_rejected": rej_runs, "violating_runs_of_rejected": rej_bad,
               "seconds": round(time.time() - t0, 1), "examples": examples}
        results[label] = res
        print(f"[{label}] {n} programs: {acc} accepted, {rej} rejected; accepted: "
              f"{acc_bad_runs} violating runs of {acc_runs} ({acc_bad_progs} programs; "
              f"{acts_applied} actions applied in {runs_with_act} runs); "
              f"rejected: {rej_bad}/{rej_runs} runs violate; {res['seconds']} s")
        if label == "sound":
            print("    accepted programs using each rule:", dict(sorted(rule_counts.items())),
                  "| relying on:", dict(sorted(assumption_counts.items())))
    name = ("fuzz2_weakened.json" if weakened else "fuzz2_breach.json" if breach else "fuzz2_results.json")
    with open(os.path.join(os.path.dirname(__file__), "..", "results", name), "w") as f:
        json.dump(results, f, indent=1)
    if weakened or breach:
        return 0 if all(r["violating_runs_of_accepted"] for r in results.values()) else 1
    return 1 if results["sound"]["violating_runs_of_accepted"] else 0


if __name__ == "__main__":
    sys.exit(main())
