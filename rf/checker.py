"""The Reasoned Freshness checker.

For every variable at every program point the checker keeps one number: an
upper bound on how old that value can be *right now* (its "age bound"), plus
the staleness reasons a check on it could report and where it came from.

    value read from a source ........ age bound = unknown (infinity)
    inside the "fresh" branch of
      check v <= d .................. age bound of v = d
    time passes by at most t ........ every age bound grows by t
    derived value ................... age bound = largest bound of its inputs
                                      (and of the branch conditions it was
                                      computed under)
    value loaded from storage ....... age bound = unknown again

A program is rejected unless:

1. every sink that needs data at most R ms old receives a value whose age
   bound is <= R, and every branch condition the sink runs under also has an
   age bound <= R (a decision is as stale as the data it was based on);
2. every `check` handles every staleness reason its value can have
   (exhaustiveness, as in Reasoned Absence);
3. functions keep their declared contracts: a ("fresh", ms) parameter must be
   passed a value with age bound <= ms, a ("fresh", ms) result must be
   returned with age bound <= ms, a "timeless" result may not depend on data;
4. a value is never re-stamped with the current time (`stamp_now`), which
   would erase how old it really is;
5. elapsed time is only computed from two instants on the same monotonic
   clock; wall-clock and cross-host differences must go through `check`,
   which applies the declared skew.

Rule 1 together with "time passes" is what is new compared with null
checking: a proof of freshness is not permanent, so a check made before a
slow call, an await, or a loop iteration may no longer cover the use after it.
The analysis is a forward dataflow analysis, linear in program size apart
from loop fixpoints and `repeat` unrolling (bounded by implementation limits).
"""
from __future__ import annotations
from dataclasses import dataclass, replace
from typing import Optional
from .ir import Program, Fn, REASONS

INF = float("inf")
MAX_STATEMENTS = 50_000
MAX_DEPTH = 64
MAX_REPEAT = 8


@dataclass(frozen=True)
class V:
    kind: str                      # "timeless" | "aged" | "instant"
    age: Optional[float] = None    # None = carries no observations
    reasons: frozenset = frozenset()
    origins: frozenset = frozenset()
    domain: Optional[str] = None   # clock of an instant


@dataclass(frozen=True)
class CError:
    fn: str
    loc: str
    msg: str

    def __str__(self):
        return f"[{self.fn}:{self.loc}] {self.msg}"


def _fmt(a):
    return "unknown" if a is None or a == INF else f"{a:g} ms"


def _max_age(*ages):
    xs = [a for a in ages if a is not None]
    return max(xs) if xs else None


def _join(vs):
    """Combine the observation information of several values."""
    vs = [v for v in vs if v is not None]
    age = _max_age(*(v.age for v in vs))
    if age is None:
        return V("timeless")
    return V("aged", age, frozenset().union(*(v.reasons for v in vs)),
             frozenset().union(*(v.origins for v in vs)))


# --------------------------------------------------------------------------
# function summaries: worst-case duration and strictest sink reached
# --------------------------------------------------------------------------
class Summaries:
    def __init__(self, p: Program):
        self.p = p
        self.dur, self.rmin = {}, {}
        self._stack = set()

    def get(self, name):
        if name in self.dur:
            return self.dur[name], self.rmin[name]
        f = self.p.fns.get(name)
        if f is None or f.legacy:
            self.dur[name], self.rmin[name] = INF, INF
            return INF, INF
        if name in self._stack:            # recursion: unbounded duration
            return INF, INF
        self._stack.add(name)
        d, r = self.block(f.body, 0)
        self._stack.discard(name)
        self.dur[name], self.rmin[name] = d, r
        return d, r

    def block(self, stmts, depth):
        total, rmin = 0.0, INF
        for s in stmts:
            d, r = self.stmt(s, depth)
            total += d
            rmin = min(rmin, r)
        return total, rmin

    def stmt(self, s, depth):
        if depth > MAX_DEPTH or not isinstance(s, (tuple, list)) or not s:
            return INF, INF
        op = s[0]
        p = self.p
        try:
            if op == "read":
                src = p.sources[s[2]]
                return (INF if src.max_ms is None else src.max_ms), INF
            if op == "sink":
                k = p.sinks[s[1]]
                req = INF if k.require_ms is None else k.require_ms
                return (INF if k.max_ms is None else k.max_ms), req
            if op == "sleep":
                return float(s[1]), INF
            if op == "await":
                return (INF if s[1] is None else float(s[1])), INF
            if op == "call":
                return self.get(s[2])
            if op == "check":
                ds = [self.block(b, depth + 1) for b in s[3].values()]
                return max((d for d, _ in ds), default=0.0), min((r for _, r in ds), default=INF)
            if op == "if":
                a, b = self.block(s[2], depth + 1), self.block(s[3], depth + 1)
                return max(a[0], b[0]), min(a[1], b[1])
            if op == "repeat":
                d, r = self.block(s[2], depth + 1)
                return d * int(s[1]), r
            if op == "loop":
                d, r = self.block(s[1], depth + 1)
                return (0.0 if d == 0 else INF), r
        except (KeyError, IndexError, TypeError, ValueError, AttributeError):
            return INF, INF
        return 0.0, INF


# --------------------------------------------------------------------------
# per-function checker
# --------------------------------------------------------------------------
class _FnChecker:
    def __init__(self, prog: Program, fn: Fn, sums: Summaries, errors: set, opts: frozenset):
        self.p, self.fn, self.sums, self.errors, self.opts = prog, fn, sums, errors, opts
        self.count = 0

    def err(self, loc, msg):
        self.errors.add(CError(self.fn.name, loc, msg))

    # ---- state helpers ---------------------------------------------------
    @staticmethod
    def merge(a, b):
        if a is None:
            return b
        if b is None:
            return a
        out = {}
        for k in a.keys() & b.keys():
            x, y = a[k], b[k]
            if x.kind == y.kind == "instant" and x.domain == y.domain:
                out[k] = x
            elif x.kind == "instant" or y.kind == "instant":
                continue        # not the same kind of thing on both paths
            else:
                j = _join([x, y])
                out[k] = j if j.kind == "aged" else V("timeless")
        return out

    def elapse(self, st, t):
        """Time passes by at most t ms: every age bound grows."""
        if "no_time" in self.opts or t == 0:
            return st
        return {k: (replace(v, age=v.age + t) if v.age is not None else v)
                for k, v in st.items()}

    def pc(self, st):
        """Join of every branch condition we are currently under."""
        if "no_pc" in self.opts:
            return V("timeless")
        return _join([v for k, v in st.items() if k.startswith("$pc")])

    def assign(self, st, dst, v):
        """Assignments under a branch inherit the branch condition's age."""
        if v.kind != "instant":
            pcv = self.pc(st)
            if pcv.age is not None:
                v = _join([v, pcv]) if v.kind == "aged" else pcv
        st[dst] = v
        return st

    def get(self, st, var, loc):
        if not isinstance(var, str) or var.startswith("$") or var not in st:
            self.err(loc, f"variable '{var}' is not defined on every path here")
            return None
        return st[var]

    def need(self, v: V, limit: float, loc: str, what: str, var: str):
        if v is None or v.age is None:
            return
        if v.age > limit:
            hint = ("its age is unbounded here (never checked, or an unbounded step such as an "
                    "await, a slow call or a loop has happened since the check)" if v.age == INF
                    else f"it may be {_fmt(v.age)} old here")
            orig = ", ".join(sorted(v.origins)) or "?"
            self.err(loc, f"{what} needs data at most {_fmt(limit)} old, but '{var}' "
                          f"(from {orig}) is not proven fresh: {hint}")

    # ---- statements ---------------------------------------------------------
    def block(self, st, stmts, prefix, depth=0):
        if depth > MAX_DEPTH:
            self.err(prefix, "nesting too deep; rejected")
            return None
        if not isinstance(stmts, list):
            self.err(prefix, "malformed block; rejected")
            return None
        for i, s in enumerate(stmts):
            if st is None:
                break
            self.count += 1
            if self.count > MAX_STATEMENTS:
                self.err(prefix, "program too large; rejected")
                return None
            try:
                st = self.stmt(st, s, f"{prefix}{i}", depth)
            except (TypeError, ValueError, KeyError, IndexError, AttributeError) as e:
                self.err(f"{prefix}{i}", f"malformed statement ({type(e).__name__}); rejected")
        return st

    def stmt(self, st, s, loc, depth):
        op = s[0]
        p = self.p
        if op == "const":
            return self.assign(st, s[1], V("timeless"))

        if op == "read":
            _, dst, name = s
            src = p.sources.get(name)
            if src is None:
                self.err(loc, f"unknown source {name}")
                return st
            st = self.elapse(st, INF if src.max_ms is None else src.max_ms)
            return self.assign(st, dst, V("aged", INF, src.reasons(), frozenset({f"{name}@{loc}"})))

        if op == "derive":
            _, dst, args, _op = s
            vs = [self.get(st, a, loc) for a in args]
            if any(v is not None and v.kind == "instant" for v in vs):
                self.err(loc, "instants can only be subtracted (use 'sub')")
            vs = [v for v in vs if v is not None and v.kind != "instant"]
            if "min_derive" in self.opts and vs:   # planted bug for the fuzz test
                ages = [v.age for v in vs if v.age is not None]
                j = _join(vs)
                if ages:
                    j = replace(j, age=min(ages))
                return self.assign(st, dst, j)
            return self.assign(st, dst, _join(vs))

        if op == "check":
            _, var, limit, arms = s
            v = self.get(st, var, loc)
            if v is None:
                return st
            if not isinstance(arms, dict) or "fresh" not in arms:
                self.err(loc, "check needs a 'fresh' branch")
                return st
            if v.kind != "aged":
                self.err(loc, f"'{var}' carries no observation time; nothing to check")
                return st
            unknown = set(arms) - {"fresh", "_"} - set(REASONS)
            if unknown:
                self.err(loc, f"unknown staleness reasons {sorted(unknown)}")
            missing = set(v.reasons) - set(arms)
            if missing and "_" not in arms:
                self.err(loc, f"check on '{var}' does not handle "
                              f"{', '.join(sorted(missing))} (from {', '.join(sorted(v.origins))})")
            outs = []
            for k, blk in arms.items():
                if k != "fresh" and k != "_" and k not in v.reasons:
                    continue            # impossible reason: dead arm
                b = dict(st)
                if k == "fresh":
                    b[var] = replace(v, age=min(v.age, float(limit)))
                outs.append(self.block(b, blk, f"{loc}.{k}.", depth + 1))
            out = None
            for o in outs:
                out = self.merge(out, o)
            return out

        if op == "sink":
            _, name, var = s
            k = p.sinks.get(name)
            if k is None:
                self.err(loc, f"unknown sink {name}")
                return st
            v = self.get(st, var, loc)
            if k.require_ms is not None and v is not None:
                if v.kind == "instant":
                    self.err(loc, "an instant is not data; pass the value itself")
                self.need(v, k.require_ms, loc, f"sink {name}", var)
                pcv = self.pc(st)
                self.need(pcv, k.require_ms, loc, f"sink {name} (decision taken under a branch)",
                          "branch condition")
            return self.elapse(st, INF if k.max_ms is None else k.max_ms)

        if op == "sleep":
            return self.elapse(st, float(s[1]))

        if op == "await":
            return self.elapse(st, INF if s[1] is None else float(s[1]))

        if op == "call":
            _, dst, name, args = s
            f = p.fns.get(name)
            if f is None:
                self.err(loc, f"unknown function {name}")
                return st
            dur, rmin = self.sums.get(name)
            vs = [self.get(st, a, loc) for a in args]
            if not f.legacy:
                if len(args) != len(f.params):
                    self.err(loc, f"{name} takes {len(f.params)} arguments")
                for (pname, mode), a, v in zip(f.params, args, vs):
                    if v is None:
                        continue
                    if mode == "timeless" and v.age is not None:
                        self.err(loc, f"parameter {pname} of {name} is timeless but '{a}' carries observations")
                    elif isinstance(mode, (tuple, list)) and mode[0] == "fresh":
                        self.need(v, float(mode[1]), loc, f"parameter {pname} of {name}", a)
                # the callee runs under our branch conditions
                pcv = self.pc(st)
                if pcv.age is not None and rmin != INF:
                    self.need(replace(pcv, age=pcv.age + dur), rmin, loc,
                              f"call to {name} (reaches a sink, under a branch)", "branch condition")
            st = self.elapse(st, dur)
            if dst is not None:
                ret = f.ret if not f.legacy else "aged"
                if ret is None:
                    self.err(loc, f"{name} returns no value")
                    return st
                if ret == "timeless":
                    rv = V("timeless")
                elif ret == "aged":
                    rs = frozenset(REASONS) if f.legacy else self.ret_reasons(f)
                    rv = V("aged", INF, rs, frozenset({f"{name}()"}))
                else:
                    rv = V("aged", float(ret[1]), self.ret_reasons(f), frozenset({f"{name}()"}))
                st = self.assign(st, dst, rv)
            return st

        if op == "store":
            _, cell, var = s
            c = p.cells.get(cell)
            if c is None:
                self.err(loc, f"unknown cell {cell}")
                return st
            v = self.get(st, var, loc)
            if v is not None:
                pcv = self.pc(st)
                j = _join([v, pcv])
                extra = set(j.reasons) - set(c.reasons)
                if extra:
                    self.err(loc, f"cell {cell} is declared without {', '.join(sorted(extra))}, "
                                  f"but '{var}' may be stale for that reason")
            return st

        if op == "load":
            _, dst, cell = s
            c = p.cells.get(cell)
            if c is None:
                self.err(loc, f"unknown cell {cell}")
                return st
            return self.assign(st, dst, V("aged", INF, frozenset(c.reasons) | {"Expired", "Unknown"},
                                          frozenset({f"cell {cell}"})))

        if op == "stamp_now":
            _, dst, var = s
            v = self.get(st, var, loc)
            if v is not None and v.age is not None:
                self.err(loc, f"re-stamping '{var}' with the current time hides how old it is "
                              f"(from {', '.join(sorted(v.origins))}); keep its observation time")
            return self.assign(st, dst, V("aged", 0.0, frozenset({"Expired"}), frozenset({f"stamp@{loc}"})))

        if op == "now":
            _, dst, clock = s
            if clock not in ("mono", "wall"):
                self.err(loc, f"unknown clock {clock}")
            st[dst] = V("instant", domain=clock)
            return st

        if op == "ts":
            _, dst, var = s
            v = self.get(st, var, loc)
            if v is None:
                return st
            if v.kind != "aged":
                self.err(loc, f"'{var}' has no observation time")
                return st
            clocks = {self.clock_of(o) for o in v.origins}
            if "Unknown" in v.reasons:
                self.err(loc, f"'{var}' may have no timestamp (Unknown); use check")
            dom = clocks.pop() if len(clocks) == 1 else "mixed"
            st[dst] = V("instant", domain=dom)
            return st

        if op == "sub":
            _, dst, a, b = s
            va, vb = self.get(st, a, loc), self.get(st, b, loc)
            if va is None or vb is None:
                return st
            if va.kind == "instant" and vb.kind == "instant":
                if va.domain != vb.domain:
                    self.err(loc, f"subtracting instants from different clocks "
                                  f"({va.domain} and {vb.domain}); use check, which applies the declared skew")
                elif va.domain is None or not va.domain.startswith("mono"):
                    self.err(loc, f"elapsed time measured on the {va.domain} clock, which can jump "
                                  f"or differ between hosts; use a monotonic clock or check")
                st[dst] = V("timeless")
                return st
            return self.assign(st, dst, _join([x for x in (va, vb) if x.kind != "instant"]))

        if op == "if":
            _, var, then_b, else_b = s
            v = self.get(st, var, loc)
            depth_pc = sum(1 for k in st if k.startswith("$pc"))
            key = f"$pc{depth_pc}"
            outs = []
            for tag, blk in (("then", then_b), ("else", else_b)):
                b = dict(st)
                if v is not None and v.age is not None:
                    b[key] = v
                o = self.block(b, blk, f"{loc}.{tag}.", depth + 1)
                if o is not None:
                    o.pop(key, None)
                outs.append(o)
            return self.merge(outs[0], outs[1])

        if op == "repeat":
            _, n, body = s
            n = int(n)
            if not 0 <= n <= MAX_REPEAT:
                self.err(loc, f"repeat count must be 0..{MAX_REPEAT}")
                return st
            for i in range(n):
                if st is None:
                    break
                st = self.block(st, body, f"{loc}.{i}.", depth + 1)
            return st

        if op == "loop":
            _, body = s
            entry, head = st, st
            for _ in range(12):
                out = self.block(dict(head), body, f"{loc}.", depth + 1)
                nxt = self.merge(entry, out)
                if nxt is None:
                    return None
                widened = {}
                for k, v in nxt.items():
                    h = head.get(k)
                    if h is not None and v.age is not None and h.age is not None and v.age > h.age:
                        v = replace(v, age=INF)
                    widened[k] = v
                if widened == head:
                    break
                head = widened
            return head

        if op == "return":
            _, var = s
            v = self.get(st, var, loc)
            ret = self.fn.ret
            if ret is None:
                self.err(loc, f"{self.fn.name} declares no result")
            elif v is not None:
                j = _join([v, self.pc(st)]) if v.kind != "instant" else v
                if ret == "timeless" and j.age is not None:
                    self.err(loc, f"{self.fn.name} returns a timeless result, but '{var}' "
                                  f"depends on observed data")
                elif isinstance(ret, (tuple, list)) and ret[0] == "fresh":
                    self.need(j, float(ret[1]), loc, f"result of {self.fn.name}", var)
            return None

        if op == "fail":
            return None

        self.err(loc, f"unknown statement {op!r}")
        return st

    # ---- helpers ------------------------------------------------------------
    def clock_of(self, origin: str):
        name = origin.split("@")[0]
        src = self.p.sources.get(name)
        if src is None:
            return "unknown"
        return src.clock

    def ret_reasons(self, f: Fn):
        """Reasons a result can carry: union over every source and cell the
        program has (sound, simple; a real implementation would infer them)."""
        rs = {"Expired"}
        for s in self.p.sources.values():
            rs |= s.reasons()
        for c in self.p.cells.values():
            rs |= set(c.reasons) | {"Unknown"}
        return frozenset(rs)

    def run(self):
        st = {}
        for pname, mode in self.fn.params:
            if mode == "timeless":
                st[pname] = V("timeless")
            elif mode == "aged":
                st[pname] = V("aged", INF, self.ret_reasons(self.fn), frozenset({f"param {pname}"}))
            elif isinstance(mode, (tuple, list)) and mode[0] == "fresh":
                st[pname] = V("aged", float(mode[1]), self.ret_reasons(self.fn),
                              frozenset({f"param {pname}"}))
            else:
                self.err("params", f"unknown parameter mode {mode!r}")
        end = self.block(st, self.fn.body, "")
        if end is not None and self.fn.ret is not None:
            self.err("end", f"{self.fn.name} can finish without returning a value")


def check_program(p: Program, opts=frozenset()) -> list:
    """Return the list of errors (empty = accepted). `opts` plants known bugs
    in the checker, used only to show the randomised test can find them:
    no_time (proofs never expire), no_pc (ignore decisions), min_derive."""
    errors = set()
    sums = Summaries(p)
    if p.entry not in p.fns:
        errors.add(CError("-", "-", f"entry function {p.entry} missing"))
    for f in p.fns.values():
        if not f.legacy:
            _FnChecker(p, f, sums, errors, frozenset(opts)).run()
    return sorted(errors, key=lambda e: (e.fn, e.loc, e.msg))
