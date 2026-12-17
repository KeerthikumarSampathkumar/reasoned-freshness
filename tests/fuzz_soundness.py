"""Randomised soundness test.

Generates random programs mixing reads from four kinds of source, checks
(sometimes with arms missing), sinks with different freshness needs, sleeps,
bounded and unbounded awaits, derived values, branches, bounded and unbounded
loops, cache stores and loads, helper functions with freshness contracts, and
the occasional re-stamp. For every program the checker accepts, it runs the
program many times in the simulator and tests the core claim:

    accepted by the checker  =>  no stale use and no unhandled reason, ever.

Usage:
    python3 tests/fuzz_soundness.py [N]              # sound checker
    python3 tests/fuzz_soundness.py [N] --weakened   # planted bugs must be found
    python3 tests/fuzz_soundness.py [N] --contract-breach
"""
import json
import os
import random
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from rf.ir import Fn, Sink, Cell  # noqa: E402
from rf.checker import check_program       # noqa: E402
from rf.runtime import run                 # noqa: E402
from examples.corpus import prog, SOURCES  # noqa: E402

SRC_NAMES = list(SOURCES)
SINK_NAMES = ["motor", "trade", "display", "alert", "fast"]
EXTRA_SINKS = {"fast": Sink(require_ms=30, max_ms=1)}
LIMITS = [10, 20, 30, 50, 80, 100, 300, 600, 1000, 4000]
REQ = {"motor": 100, "trade": 1000, "display": 10**9, "alert": 5000, "fast": 30}
RUNS_ACCEPTED = 20
RUNS_REJECTED = 3


class Gen:
    def __init__(self, rng):
        self.r, self.n = rng, 0
        self.helpers = []

    def var(self, p="v"):
        self.n += 1
        return f"{p}{self.n}"

    def arms(self, src_reasons, pool, depth):
        r = self.r
        arms = {}
        for reason in sorted(src_reasons):
            if r.random() < 0.08:
                continue                      # forget an arm now and then
            arms[reason] = r.choice([[("fail", "stale")],
                                     [("sink", "display", pool[-1][0])] if pool else [("fail", "x")],
                                     [("read", self.var("a"), r.choice(SRC_NAMES))]])
        if r.random() < 0.05:
            arms["_"] = [("fail", "stale")]
        return arms

    def block(self, pool, depth, count, checked=None):
        r, out, pool = self.r, [], list(pool)
        for _ in range(count):
            kinds = ["read", "const", "derive", "check", "sink", "sleep", "await", "if",
                     "repeat", "loop", "store", "load", "call", "stamp"]
            w = [4, 1, 2, 4 if depth < 3 else 1, 4, 3, 1, 1 if depth < 3 else 0,
                 1 if depth < 2 else 0, 1 if depth < 2 else 0, 1, 1, 1 if self.helpers else 0, 0.2]
            k = r.choices(kinds, w)[0]
            data = [v for v in pool if v[1] == "data"]
            if k == "read" or (k in ("derive", "check", "sink", "if", "store", "stamp") and not data):
                v = self.var("a")
                src = r.choice(SRC_NAMES)
                out.append(("read", v, src))
                pool.append((v, "data", src))
            elif k == "const":
                v = self.var("c")
                out.append(("const", v, r.randint(0, 2)))
                pool.append((v, "data", None))
            elif k == "derive":
                args = [x[0] for x in r.sample(data, min(len(data), r.randint(1, 3)))]
                v = self.var("d")
                out.append(("derive", v, args, r.choice(["sum", "any", "gt"])))
                pool.append((v, "data", "mixed"))
            elif k == "check":
                v, _, src = r.choice(data)
                reasons = {"Expired", "Unknown", "Future", "Superseded"} if src in (None, "mixed", "cell") \
                    else SOURCES[src].reasons()
                lim = r.choice(LIMITS)
                arms = self.arms(reasons, pool, depth)
                inner = self.use_template(v, lim, pool, depth)
                arms["fresh"] = inner
                out.append(("check", v, lim, arms))
            elif k == "sink":
                v = r.choice(data)[0]
                out.append(("sink", "display" if r.random() < 0.7 else r.choice(SINK_NAMES), v))
            elif k == "sleep":
                out.append(("sleep", r.choice([1, 5, 10, 30, 100])))
            elif k == "await":
                out.append(("await", r.choice([5, 50, None])))
            elif k == "if":
                v = r.choice(data)[0]
                out.append(("if", v, self.block(pool, depth + 1, r.randint(1, 3)),
                            self.block(pool, depth + 1, r.randint(0, 2))))
            elif k == "repeat":
                out.append(("repeat", r.randint(0, 3), self.block(pool, depth + 1, r.randint(1, 3))))
            elif k == "loop":
                out.append(("loop", self.block(pool, depth + 1, r.randint(1, 3))))
            elif k == "store":
                out.append(("store", "cache", r.choice(data)[0]))
            elif k == "load":
                v = self.var("l")
                out.append(("load", v, "cache"))
                pool.append((v, "data", "cell"))
            elif k == "call":
                name, params, ret = r.choice(self.helpers)
                args = [r.choice(data)[0] for _ in params] if data else []
                if len(args) != len(params):
                    continue
                dst = self.var("r") if ret is not None else None
                out.append(("call", dst, name, args))
                if dst:
                    pool.append((dst, "data", "mixed"))
            elif k == "stamp":
                v = self.var("s")
                out.append(("stamp_now", v, r.choice(data)[0]))
                pool.append((v, "data", "mixed"))
        return out

    def pick_sink(self, lim):
        r = self.r
        if r.random() < 0.75:          # usually a sink the check could cover
            ok = [k for k in SINK_NAMES if k == "display" or REQ[k] >= lim]
            return r.choice(ok)
        return r.choice(SINK_NAMES)

    def use_template(self, v, lim, pool, depth):
        """What to do with a value that has just passed a check."""
        r = self.r
        t = r.choice(["direct", "delay", "derive", "decide", "repeat", "call", "loop", "nested"])
        out = []
        if t == "direct":
            out.append(("sink", self.pick_sink(lim), v))
        elif t == "delay":
            out.append(r.choice([("sleep", r.choice([5, 20, 50, 60, 100])),
                                 ("await", r.choice([10, 40, None])),
                                 ("read", self.var("a"), r.choice(SRC_NAMES))]))
            out.append(("sink", self.pick_sink(lim), v))
        elif t == "derive":
            c = self.var("c")
            d = self.var("d")
            others = [x[0] for x in pool if x[1] == "data"]
            args = [v, c] + ([r.choice(others)] if others and r.random() < 0.3 else [])
            out += [("const", c, 1), ("derive", d, args, "sum"), ("sink", self.pick_sink(lim), d)]
        elif t == "decide":
            c = self.var("c")
            out += [("const", c, 1), ("if", v, [("sleep", r.choice([0, 10, 30])),
                                                ("sink", self.pick_sink(lim), c)],
                                     [("sink", "display", c)])]
        elif t == "repeat":
            out.append(("repeat", r.randint(1, 4), [("sleep", r.choice([5, 10, 20, 30])),
                                                    ("sink", self.pick_sink(lim), v)]))
        elif t == "call" and self.helpers:
            name, params, ret = r.choice(self.helpers)
            out.append(("call", None, name, [v]))
        elif t == "loop":
            out.append(("loop", [("sleep", r.choice([0, 0, 5])), ("sink", self.pick_sink(lim), v)]))
        else:
            out.append(("sink", self.pick_sink(lim), v))
            out += self.block(pool + [(v, "data", "mixed")], depth + 1, r.randint(1, 2))
        return out

    def units(self, k):
        """Programs made of read -> (delay) -> check -> use units: mostly
        well-formed, so many are accepted and exercise the time rules."""
        r, out, pool = self.r, [], []
        for _ in range(k):
            v = self.var("a")
            src = r.choice(SRC_NAMES + ["cell"])
            if src == "cell":
                out.append(("load", v, "cache"))
                reasons = {"Expired", "Unknown", "Future", "Superseded"}
            else:
                out.append(("read", v, src))
                reasons = SOURCES[src].reasons()
            pool.append((v, "data", src))
            if r.random() < 0.3:
                out.append(r.choice([("sleep", 10), ("await", None), ("const", self.var("c"), 0)]))
            lim = r.choice(LIMITS)
            arms = self.arms(reasons, pool, 1)
            arms["fresh"] = self.use_template(v, lim, pool, 1)
            out.append(("check", v, lim, arms))
            if r.random() < 0.3:
                out.append(("store", "cache", v))
        return out

    def helper(self, i):
        r = self.r
        name = f"h{i}"
        mode = r.choice(["aged", ("fresh", r.choice([30, 60, 200, 1000])), "timeless"])
        ret = r.choice([None, "aged", ("fresh", r.choice([60, 300])), "timeless"])
        body = []
        pool = [("x", "data", "mixed")]
        if r.random() < 0.7:
            body.append(r.choice([("sleep", r.choice([0, 10, 40])), ("await", 20)]))
            body.append(("sink", r.choice(SINK_NAMES), "x"))
        body += self.block(pool, 2, r.randint(0, 2))
        if ret is not None:
            if ret == "timeless" and r.random() < 0.8:
                body += [("const", "k", 0), ("return", "k")]
            else:
                body.append(("return", r.choice(["x"] + [s[1] for s in body if s[0] in ("read", "const")])))
        return Fn(name, params=[("x", mode)], ret=ret, body=body), (name, ["x"], ret)

    def program(self, idx):
        r = self.r
        fns = []
        for i in range(r.choice([0, 0, 1, 2])):
            f, sig = self.helper(i)
            fns.append(f)
            self.helpers.append(sig)
        if r.random() < 0.5:
            main = self.units(r.randint(1, 3))
        else:
            main = self.block([], 0, r.randint(2, 7))
        p = prog(f"fz{idx}", main, *fns)
        p.sinks.update(EXTRA_SINKS)
        if r.random() < 0.7:
            p.cells["cache"] = Cell(frozenset({"Expired", "Unknown", "Future", "Superseded"}))
        return p


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    n = int(args[0]) if args else 20000
    weakened = "--weakened" in sys.argv
    breach = "--contract-breach" in sys.argv
    configs = [("sound", frozenset(), frozenset())]
    if weakened:
        configs = [("no_time (proofs never expire)", frozenset({"no_time"}), frozenset()),
                   ("no_pc (decisions ignored)", frozenset({"no_pc"}), frozenset()),
                   ("min_derive (youngest input wins)", frozenset({"min_derive"}), frozenset()),
                   ("no_skew (library ignores clock skew)", frozenset(), frozenset({"no_skew"}))]
    results = {}
    for label, copts, rweak in configs:
        rng = random.Random(20261214)
        t0 = time.time()
        acc = rej = acc_runs = acc_bad_runs = acc_bad_progs = 0
        fresh_uses = runs_with_use = 0
        rej_runs = rej_bad = 0
        breach_runs = breach_bad = 0
        examples = []
        for i in range(n):
            p = Gen(rng).program(i)
            errs = check_program(p, copts)
            if not errs:
                acc += 1
                bad = 0
                for s in range(RUNS_ACCEPTED):
                    rep = run(p, i * 1000 + s, rweak)
                    acc_runs += 1
                    fresh_uses += rep.fresh_uses
                    runs_with_use += rep.fresh_uses > 0
                    if rep.violations:
                        bad += 1
                        if len(examples) < 3:
                            examples.append({"program": i, "seed": i * 1000 + s,
                                             "stale_uses": rep.stale_uses[:2],
                                             "unhandled": rep.unhandled[:2]})
                    if breach:
                        rb = run(p, i * 1000 + s + 7, rweak, contract=False)
                        breach_runs += 1
                        breach_bad += bool(rb.violations)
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
               "runs_of_accepted_reaching_a_fresh_sink": runs_with_use,
               "fresh_sink_uses_in_accepted_runs": fresh_uses,
               "runs_of_rejected": rej_runs, "violating_runs_of_rejected": rej_bad,
               "seconds": round(time.time() - t0, 1), "examples": examples}
        if breach:
            res.update({"contract_breach_runs": breach_runs, "contract_breach_violations": breach_bad})
        results[label] = res
        print(f"[{label}] {n} programs: {acc} accepted, {rej} rejected; "
              f"accepted: {acc_bad_runs} violating runs of {acc_runs} "
              f"({acc_bad_progs} programs; {fresh_uses} fresh-sink uses in {runs_with_use} runs); rejected: {rej_bad}/{rej_runs} runs violate; "
              f"{res['seconds']} s")
        if breach:
            print(f"    clock contract broken: {breach_bad}/{breach_runs} runs of accepted programs violate")
    name = "fuzz_weakened.json" if weakened else ("fuzz_breach.json" if breach else "fuzz_results.json")
    with open(os.path.join(os.path.dirname(__file__), "..", "results", name), "w") as f:
        json.dump(results, f, indent=1)
    if not weakened:
        return 1 if results["sound"]["violating_runs_of_accepted"] else 0
    return 0 if all(r["violating_runs_of_accepted"] for r in results.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
