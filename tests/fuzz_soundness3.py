"""Randomised soundness test for v0.3 (DESIGN-v0.3.md section 8).

Extends the v0.2 generator (tests/fuzz_soundness2.py) with programs that exercise
R11-R15, many of them near-misses of correct patterns:

  loop_guard     check, sleep, use at the top of the next round (R11), with bounds
                 that fit or just fail to fit the sink's requirement
  reread         an object re-read on one branch or in a loop, then acted on (R12)
  cross_fresh    a decision from a fresh non-object value, acting on another object
                 with or without a precondition (R13)
  try_sink       a server-checked sink through sink_try, with or without retry (R14)
  try_act        an action whose receiver checks Inc, through act_try (R14)
  create         a create with or without pre absent, decided from the target's
                 existence or from other fields (R15)

For every program the v0.3 checker accepts, the v0.3 simulator runs it and the
core claim is tested against the ground truth (oracle with Inc (b')):

    accepted  =>  no violation of Age, Inc, NoRollback or Mono, and no unhandled arm

Usage:
    python3 tests/fuzz_soundness3.py [N]               # sound checker
    python3 tests/fuzz_soundness3.py [N] --weakened    # planted bugs W9-W13 must be found
    python3 tests/fuzz_soundness3.py [N] --breach      # A9 broken must be visible
"""
import json
import os
import random
import sys
import time

HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
from rf.ir import Program, Fn, Sink, Cell         # noqa: E402
from rf.ir3 import Sink3, Act3                    # noqa: E402
from rf.checker3 import analyze                   # noqa: E402
from rf.runtime3 import run                       # noqa: E402
import fuzz_soundness2 as fz2                     # noqa: E402

RUNS_ACCEPTED = 20
RUNS_REJECTED = 3
FAIL = [("fail", "x")]


def declarations(r):
    srcs, acts = fz2.declarations(r)
    acts = dict(acts)
    acts["renew"] = Sink(require_ms=600, max_ms=r.choice([1, 5, 50]))
    acts["srv"] = Sink3(require_ms=r.choice([0, 50, 300]), max_ms=r.choice([5, 20]),
                        server_checks=frozenset({"age"}) if r.random() < 0.8 else frozenset())
    acts["mk"] = Act3(require=frozenset({"inc"}), effect="create")
    acts["act_srv"] = Act3(require=frozenset({"inc"}), age_ms=r.choice([None, None, 0, 100]),
                           effect=r.choice(["update", "delete"]),
                           server_checks=frozenset(r.choice([{"inc"}, {"inc", "age"}, set()])))
    return srcs, acts


class Gen(fz2.Gen):
    def loop_guard(self):
        r = self.r
        x = self.v("x")
        b, s = r.choice([100, 200, 300, 450]), r.choice([100, 300, 400, 600])
        guard = ("check", x, b, {"fresh": [("sleep", s)] + (self.noise() if r.random() < 0.2 else []),
                                 "_": FAIL})
        first = [("check", x, b, {"fresh": [], "_": FAIL})] if r.random() < 0.8 else []
        body = [("sink", "renew", x), ("read", x, "sensor"), guard]
        if r.random() < 0.15:
            body = [("sink", "renew", x), ("sleep", r.choice([10, 300])), ("read", x, "sensor"), guard]
        return [("read", x, "sensor")] + first + [("loop", body)]

    def reread(self):
        r = self.r
        y, d, ok = self.v("y"), self.v("d"), self.v("ok")
        kid = r.choice(["kid", "kid2"])
        fresh = r.random() < 0.6
        rd = [("get", y, kid)]
        if fresh:
            rd.append(("check", y, 0, {"fresh": [], "_": FAIL}))
        then_b = rd if r.random() < 0.7 else []
        use = [("field", d, y, r.choice(["data", "uid", "data"])),
               ("if", d, [("act", r.choice(["delete", "touch"]), None, y, self.pre())], [])]
        body = [("get", y, kid)] + self.noise() + [("derive", ok, [], "re-read succeeded"),
                                                   ("if", ok, then_b, [])] + use
        if r.random() < 0.4:
            body = [("get", y, kid), ("loop", self.noise() + [("derive", ok, [], "again"),
                                                            ("if", ok, then_b, [])] + use)]
        return body

    def cross_fresh(self):
        r = self.r
        a, v = self.v("a"), self.v("v")
        kid = r.choice(["kid", "kid2"])
        act = (self.noise() if r.random() < 0.15 else []) + \
              [("act", r.choice(["delete", "touch"]), None, v, self.pre())]
        chk = r.choice([0, 0, 10])
        first = [("get", v, kid)] if r.random() < 0.8 else []
        if not first:
            act = [("get", v, kid)] + act
        return first + [("read", a, "sensor")] + (self.noise() if r.random() < 0.2 else []) + \
            [("check", a, chk, {"fresh": [("if", a, act, [])], "_": FAIL})]

    def try_sink(self):
        r = self.r
        x = self.v("x")
        rejected = r.choice([[], FAIL, [("sink", "srv", x)], [("sink", "renew", x)]])
        arms = {"ok": [], "Rejected": rejected}
        if r.random() < 0.05:
            arms = {"ok": []}                                  # forget an arm
        step = [("read", x, r.choice(["sensor", "feed"]))] + self.noise() + [("sink_try", "srv", x, arms)]
        if r.random() < 0.15:
            step = [("read", x, "sensor")] + self.noise() + [("sink", "srv", x)]
        return [("loop", step)] if r.random() < 0.4 else step

    def try_act(self):
        r = self.r
        o, c, d = self.v("o"), self.v("c"), self.v("d")
        kid = r.choice(["kid", "kid2"])
        arms = {"ok": [], "Rejected": r.choice([[], FAIL, [("act", "delete", None, c, None)]])}
        return [("get", o, "own"), ("field", d, o, r.choice(["spec", "deleting"])), ("get", c, kid)] + \
            self.noise() + [("if", d, [("act_try", "act_srv", None, c, self.pre(), arms)], [])]

    def create(self):
        r = self.r
        y, u = self.v("y"), self.v("u")
        kid = r.choice(["kid", "kid2"])
        f = r.choice(["uid", "uid", "data"])
        pre = r.choice(["absent", "absent", None])
        return [("get", y, kid)] + self.noise() + [("field", u, y, f),
                                                   ("if", u, [], [("act", "mk", None, y, pre)])]

    def merge_fact(self):
        """A fact made on one path only, used after the paths meet."""
        r = self.r
        o, c, d, ok = self.v("o"), self.v("c"), self.v("d"), self.v("ok")
        kid = r.choice(["kid", "kid2"])
        act = [("act", r.choice(["delete", "touch"]), None, c, self.pre())]
        body = [("get", o, "own"), ("field", d, o, "deleting"), ("get", c, kid)]
        if r.random() < 0.5:
            body.append(("check_link", c, o, {"Linked": [], "Unlinked": [], "Unknown": []}))
            body += [("if", d, act, [])]
        else:
            body += [("derive", ok, [], "any"), ("if", ok, [("if", d, [], [])], [])]
            body.append(("check_link", c, o, {"Linked": [("if", d, act, [])],
                                               "Unlinked": FAIL, "Unknown": FAIL}))
        return body

    def unit(self, depth=0):
        r = self.r
        k = r.choice(["delete_child", "apply_spec", "resize", "fresh_target", "merge_fact",
                      "merge_fact",
                      "loop_guard", "loop_guard", "reread", "reread", "cross_fresh", "cross_fresh",
                      "try_sink", "try_sink", "try_act", "create", "create"])
        body = getattr(self, k)()
        if depth < 1 and k not in ("loop_guard",) and r.random() < 0.1:
            body = [("loop", body)]
        return body

    def program(self, idx):
        r = self.r
        srcs, acts = declarations(r)
        main = []
        for _ in range(r.randint(1, 3)):
            main += self.unit()
        p = Program(f"fz3_{idx}", srcs, acts, {"cache": Cell(frozenset({"Expired", "Unknown"}))})
        p.fns["main"] = Fn("main", body=main)
        return p


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    n = int(args[0]) if args else 50000
    weakened = "--weakened" in sys.argv
    breach = "--breach" in sys.argv
    configs = [("sound", frozenset(), frozenset())]
    if weakened:
        configs = [
            ("W9 widened head not re-analysed", frozenset({"thr_no_reverify"}), frozenset()),
            ("W10 fact kept from one path", frozenset({"merge_one_path"}), frozenset()),
            ("W11 I-fresh-pre without precondition", frozenset({"fresh_pre_no_pre"}), frozenset()),
            ("W12 Rejected arm learns", frozenset({"rejected_learns"}), frozenset()),
            ("W13 pre absent for any fields", frozenset({"absent_any"}), frozenset()),
        ]
    if breach:
        configs = [("A9 broken (receivers accept stale requests)", frozenset(), frozenset({"breach_A9"}))]
    results = {}
    for label, copts, rweak in configs:
        rng = random.Random(20261222)
        t0 = time.time()
        acc = rej = acc_runs = acc_bad_runs = acc_bad_progs = rej_runs = rej_bad = 0
        rule_counts, assumption_counts, examples = {}, {}, []
        for i in range(n):
            p = Gen(rng).program(i)
            used = set()
            errs, assumptions = analyze(p, copts, used)
            if not errs:
                acc += 1
                for u in used:
                    rule_counts[u] = rule_counts.get(u, 0) + 1
                for a in assumptions:
                    k = a.split(" (")[0]
                    assumption_counts[k] = assumption_counts.get(k, 0) + 1
                bad = 0
                for s in range(RUNS_ACCEPTED):
                    rep = run(p, i * 1000 + s, rweak)
                    acc_runs += 1
                    if rep.violations:
                        bad += 1
                        if len(examples) < 3:
                            examples.append({"program": i, "seed": i * 1000 + s,
                                             "inc": [list(map(str, x)) for x in rep.inc_violations[:2]],
                                             "stale": [list(map(str, x)) for x in rep.stale_uses[:2]],
                                             "unhandled": [list(map(str, x)) for x in rep.unhandled[:2]],
                                             "rollback": [list(map(str, x)) for x in rep.rollback_violations[:2]],
                                             "mono": [list(map(str, x)) for x in rep.mono_violations[:2]]})
                acc_bad_runs += bad
                acc_bad_progs += bool(bad)
            else:
                rej += 1
                for s in range(RUNS_REJECTED):
                    rej_runs += 1
                    rej_bad += bool(run(p, i * 1000 + s).violations)
        res = {"programs": n, "accepted": acc, "rejected": rej, "runs_of_accepted": acc_runs,
               "violating_runs_of_accepted": acc_bad_runs,
               "accepted_programs_with_violation": acc_bad_progs,
               "accepted_programs_using_rule": rule_counts, "accepted_relying_on": assumption_counts,
               "runs_of_rejected": rej_runs, "violating_runs_of_rejected": rej_bad,
               "seconds": round(time.time() - t0, 1), "examples": examples}
        results[label] = res
        print(f"[{label}] {n} programs: {acc} accepted, {rej} rejected; accepted: {acc_bad_runs} "
              f"violating runs of {acc_runs} ({acc_bad_progs} programs); rejected: "
              f"{rej_bad}/{rej_runs} runs violate; {res['seconds']} s")
        if label == "sound":
            print("    accepted programs using each rule:", dict(sorted(rule_counts.items())),
                  "| relying on:", dict(sorted(assumption_counts.items())))
    name = "fuzz3_weakened.json" if weakened else "fuzz3_breach.json" if breach else "fuzz3_results.json"
    with open(os.path.join(HERE, "..", "results", name), "w") as f:
        json.dump(results, f, indent=1)
    if weakened or breach:
        return 0 if all(r["violating_runs_of_accepted"] for r in results.values()) else 1
    return 1 if results["sound"]["violating_runs_of_accepted"] else 0


if __name__ == "__main__":
    sys.exit(main())
