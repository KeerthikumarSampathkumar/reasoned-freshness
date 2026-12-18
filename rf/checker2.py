"""The Reasoned Freshness v0.2 checker.

Built from the v0.1 checker (checker.py, which stays frozen): every v0.1 rule
is kept exactly, so a program using only v0.1 statements gets the same verdict
(FORMAL-v0.2.md, Theorem 2). New in v0.2 (DESIGN-v0.2.md, R1-R10):

* objects with identity and versions (`get`, `field`), read through views that
  may have no timestamp (R2);
* proof facts that do not decay with time (R10): links (R5), version witnesses
  (R6), lower bounds of monotone fields (R6), and "this stable field is set";
* actions (`act`) whose requirements Inc, NoRollback and Mono are discharged by
  the rules of FORMAL-v0.2.md section 5, as amended (DESIGN section 11);
* verdicts that rely on a declared assumption (snapshot, ordered versions,
  server-enforced monotone fields) say so (`analyze` returns them).

Abstract value: as in v0.1 (age bound, reasons, origins, clock), plus
    fields  the (origin, field) pairs it was computed from; "*" = whole object
    pure    (origin, field) if the value is exactly one field of one object
    obj     the origin of the object, if the value is the object itself
A re-executed `get` renames the origin it made earlier to "<origin>~" and drops
every fact about it, so a fact always describes the latest observation.

`opts` plants known checker bugs, used only to show the randomised test finds
them: v0.1's no_time, no_pc, min_derive, and v0.2's
    W2 plain_stable   plain fields treated as stable
    W3 weak_no_snap   a weak link accepted without a shared snapshot
    W4 unordered_ok   version order used on an unordered source
    W5 ge_allows      a lower bound alone allows a monotone write
    W6 fail_open      facts also made in Unknown arms
    W7 link_no_pre    a link accepted without a precondition binding the target
    W8 witness_no_pre a version witness accepted without `pre ver` on the target
(W1, a server that ignores preconditions, is planted in the simulator.)
"""
from __future__ import annotations
from dataclasses import dataclass, replace
from typing import Optional
from .ir import Program, Fn, REASONS
from .ir2 import ObjSource, Act, LINK_ARMS, VERSION_ARMS, GE_ARMS, REQUIREMENTS

INF = float("inf")
MAX_STATEMENTS = 50_000
MAX_DEPTH = 64
MAX_REPEAT = 8
FACTS = "$facts"
STORED = "$stored"


@dataclass(frozen=True)
class V:
    kind: str                      # "timeless" | "aged" | "instant"
    age: Optional[float] = None
    reasons: frozenset = frozenset()
    origins: frozenset = frozenset()
    domain: Optional[str] = None
    fields: frozenset = frozenset()     # (origin, field)
    pure: Optional[tuple] = None        # (origin, field)
    obj: Optional[str] = None           # origin of the object itself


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
    vs = [v for v in vs if v is not None]
    age = _max_age(*(v.age for v in vs))
    if age is None:
        return V("timeless")
    return V("aged", age, frozenset().union(*(v.reasons for v in vs)),
             frozenset().union(*(v.origins for v in vs)),
             fields=frozenset().union(*(v.fields for v in vs)))


def _is_special(k):
    return k in (FACTS, STORED)


# --------------------------------------------------------------------------
class Summaries:
    def __init__(self, p: Program):
        self.p = p
        self.dur, self.rmin, self.acts = {}, {}, {}
        self._stack = set()

    def get(self, name):
        if name in self.dur:
            return self.dur[name], self.rmin[name]
        f = self.p.fns.get(name)
        if f is None or f.legacy:
            self.dur[name], self.rmin[name], self.acts[name] = INF, INF, False
            return INF, INF
        if name in self._stack:
            return INF, INF
        self._stack.add(name)
        d, r = self.block(f.body, 0)
        self._stack.discard(name)
        self.dur[name], self.rmin[name] = d, r
        self.acts[name] = self._has_act(f.body, set())
        return d, r

    def has_act(self, name):
        self.get(name)
        return self.acts.get(name, True)

    def _has_act(self, stmts, seen):
        for s in stmts if isinstance(stmts, list) else []:
            if not isinstance(s, (tuple, list)) or not s:
                continue
            op = s[0]
            if op == "act":
                k = self.p.sinks.get(s[1])
                if not isinstance(k, Act) or set(k.require) & set(REQUIREMENTS):
                    return True
            elif op == "call":
                g = self.p.fns.get(s[2])
                if g is None or g.legacy:
                    continue
                if s[2] in seen:
                    continue
                if self._has_act(g.body, seen | {s[2]}):
                    return True
            elif op in ("check", "check_link", "check_version", "check_ge"):
                arms = s[4] if op == "check_ge" else s[3]
                if isinstance(arms, dict) and any(self._has_act(b, seen) for b in arms.values()):
                    return True
            elif op == "if":
                if self._has_act(s[2], seen) or self._has_act(s[3], seen):
                    return True
            elif op == "repeat":
                if self._has_act(s[2], seen):
                    return True
            elif op == "loop":
                if self._has_act(s[1], seen):
                    return True
        return False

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
            if op in ("read", "get"):
                src = p.sources[s[2]]
                return (INF if src.max_ms is None else src.max_ms), INF
            if op == "sink":
                k = p.sinks[s[1]]
                if isinstance(k, Act):
                    return INF, INF
                req = INF if k.require_ms is None else k.require_ms
                return (INF if k.max_ms is None else k.max_ms), req
            if op == "act":
                k = p.sinks[s[1]]
                req = INF if k.age_ms is None else k.age_ms
                return (INF if k.max_ms is None else k.max_ms), req
            if op == "sleep":
                return float(s[1]), INF
            if op == "await":
                return (INF if s[1] is None else float(s[1])), INF
            if op == "call":
                return self.get(s[2])
            if op in ("check", "check_link", "check_version", "check_ge"):
                arms = s[4] if op == "check_ge" else s[3]
                ds = [self.block(b, depth + 1) for b in arms.values()]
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
class _FnChecker:
    def __init__(self, prog: Program, fn: Fn, sums: Summaries, errors: set, opts: frozenset,
                 assumptions: set, rules: set = None):
        self.p, self.fn, self.sums, self.errors, self.opts = prog, fn, sums, errors, opts
        self.assumptions = assumptions
        self.rules = rules if rules is not None else set()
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
            if _is_special(k):
                continue
            x, y = a[k], b[k]
            if x.kind == y.kind == "instant" and x.domain == y.domain:
                out[k] = x
            elif x.kind == "instant" or y.kind == "instant":
                continue
            elif x == y:
                out[k] = x
            else:
                j = _join([x, y])
                if j.kind == "aged":
                    if x.obj is not None and x.obj == y.obj:
                        j = replace(j, obj=x.obj)
                    if x.pure is not None and x.pure == y.pure:
                        j = replace(j, pure=x.pure)
                out[k] = j if j.kind == "aged" else V("timeless")
        fa, fb = a.get(FACTS, frozenset()), b.get(FACTS, frozenset())
        if fa & fb:
            out[FACTS] = fa & fb
        sa, sb = a.get(STORED, frozenset()), b.get(STORED, frozenset())
        if sa | sb:
            out[STORED] = sa | sb
        return out

    def elapse(self, st, t):
        if "no_time" in self.opts or t == 0:
            return st
        return {k: (v if _is_special(k) else
                    (replace(v, age=v.age + t) if v.age is not None else v))
                for k, v in st.items()}

    def pc(self, st):
        if "no_pc" in self.opts:
            return V("timeless")
        return _join([v for k, v in st.items() if k.startswith("$pc")])

    def facts(self, st):
        return st.get(FACTS, frozenset())

    def add_fact(self, st, f):
        st[FACTS] = self.facts(st) | {f}

    def assign(self, st, dst, v):
        if v.kind != "instant":
            pcv = self.pc(st)
            if pcv.age is not None:
                obj = v.obj
                v = _join([v, pcv]) if v.kind == "aged" else pcv
                if obj is not None:
                    v = replace(v, obj=obj)
        fs = self.facts(st)
        if fs and any(f[0] == "ge" and f[1] == dst for f in fs):
            st[FACTS] = frozenset(f for f in fs if not (f[0] == "ge" and f[1] == dst))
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

    # ---- object helpers -----------------------------------------------------
    def objsrc(self, origin):
        if origin is None or origin.endswith("~"):
            src = self.p.sources.get(origin.split("@")[0].rstrip("~")) if origin else None
        else:
            src = self.p.sources.get(origin.split("@")[0])
        return src if isinstance(src, ObjSource) else None

    def src_name(self, origin):
        return origin.split("@")[0]

    def rename(self, st, origin):
        """A `get` runs again: older values keep a renamed origin with no facts."""
        old = origin + "~"

        def rn(o):
            return old if o == origin else o
        out = {}
        for k, v in st.items():
            if k == FACTS:
                kept = frozenset(f for f in v if origin not in f[1:])
                if kept:
                    out[k] = kept
                continue
            if k == STORED:
                out[k] = v
                continue
            if v.kind == "instant" or (origin not in v.origins and v.obj != origin):
                out[k] = v
                continue
            out[k] = replace(v, origins=frozenset(rn(o) for o in v.origins),
                             fields=frozenset((rn(o), f) for o, f in v.fields),
                             pure=(rn(v.pure[0]), v.pure[1]) if v.pure else None,
                             obj=rn(v.obj) if v.obj else None)
        return out

    def kind_of(self, origin, f):
        src = self.objsrc(origin)
        if src is None:
            return None
        k = src.kind(f)
        if "plain_stable" in self.opts and k == "plain":
            return "stable"
        return k

    def permanent(self, st, origin, f):
        """Is the fact 'field f of this observation has this value' true forever
        for that incarnation (R3)?"""
        k = self.kind_of(origin, f)
        if k in ("uid", "link_strong", "link_weak"):
            return True
        if k == "stable" and ("settrue", origin, f) in self.facts(st):
            return True
        return False

    def deps(self, vs):
        """origin -> set of fields, over the given abstract values."""
        out = {}
        for v in vs:
            if v is None or v.age is None:
                continue
            for o in v.origins:
                out.setdefault(o, set())
            for o, f in v.fields:
                out.setdefault(o, set()).add(f)
        return out

    def age_of(self, origin, vs):
        """Tightest age bound known for one observation, over values containing it."""
        ages = [v.age for v in vs if v is not None and v.age is not None and origin in v.origins]
        return min(ages) if ages else INF

    def pc_vals(self, st):
        if "no_pc" in self.opts:
            return []
        return [v for k, v in st.items() if k.startswith("$pc")]

    def push_pc(self, st, v):
        depth_pc = sum(1 for k in st if k.startswith("$pc"))
        key = f"$pc{depth_pc}"
        st[key] = v
        return key

    def arm_value(self, base_vs, fields):
        j = _join(base_vs)
        if j.kind != "aged":
            return None
        return replace(j, fields=frozenset(fields))

    def run_arms(self, st, arms, expected, loc, depth, make):
        """Exhaustive arms; make(name, state) prepares each arm's state."""
        if not isinstance(arms, dict):
            self.err(loc, "malformed arms; rejected")
            return st
        unknown = set(arms) - set(expected) - {"_"}
        if unknown:
            self.err(loc, f"unknown arms {sorted(unknown)}")
        missing = set(expected) - set(arms)
        if missing and "_" not in arms:
            self.err(loc, f"does not handle {', '.join(sorted(missing))}")
        out = None
        for name in expected:
            blk = arms.get(name, arms.get("_"))
            if blk is None:
                continue
            b = make(name, dict(st))
            key = b.pop("$arm_pc", None)
            o = self.block(b, blk, f"{loc}.{name}.", depth + 1)
            if o is not None and key is not None:
                o.pop(key, None)
            out = self.merge(out, o)
        return out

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
            if isinstance(src, ObjSource):
                self.err(loc, f"{name} is an object view; use get")
                return st
            st = self.elapse(st, INF if src.max_ms is None else src.max_ms)
            return self.assign(st, dst, V("aged", INF, src.reasons(), frozenset({f"{name}@{loc}"})))

        if op == "get":
            _, dst, name = s
            src = p.sources.get(name)
            if not isinstance(src, ObjSource):
                self.err(loc, f"{name} is not an object view")
                return st
            st = self.elapse(st, INF if src.max_ms is None else src.max_ms)
            origin = f"{name}@{loc}"
            st = self.rename(st, origin)
            v = V("aged", INF, src.reasons(), frozenset({origin}),
                  fields=frozenset({(origin, "*")}), obj=origin)
            return self.assign(st, dst, v)

        if op == "field":
            _, dst, var, fname = s
            x = self.get(st, var, loc)
            if x is None:
                return st
            if x.obj is None or self.objsrc(x.obj) is None:
                self.err(loc, f"'{var}' is not an object")
                return st
            src = self.objsrc(x.obj)
            if src.kind(fname) is None:
                self.err(loc, f"{self.src_name(x.obj)} has no field {fname}")
                return st
            fields = frozenset((o, f) for o, f in x.fields if o != x.obj) | {(x.obj, fname)}
            v = V("aged", x.age, x.reasons, x.origins, fields=fields, pure=(x.obj, fname))
            return self.assign(st, dst, v)

        if op == "derive":
            _, dst, args, _op = s
            vs = [self.get(st, a, loc) for a in args]
            if any(v is not None and v.kind == "instant" for v in vs):
                self.err(loc, "instants can only be subtracted (use 'sub')")
            vs = [v for v in vs if v is not None and v.kind != "instant"]
            if "min_derive" in self.opts and vs:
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
                    continue
                b = dict(st)
                if k == "fresh":
                    b[var] = replace(v, age=min(v.age, float(limit)))
                outs.append(self.block(b, blk, f"{loc}.{k}.", depth + 1))
            out = None
            for o in outs:
                out = self.merge(out, o)
            return out

        if op == "check_link":
            _, cvar, ovar, arms = s
            c, o = self.get(st, cvar, loc), self.get(st, ovar, loc)
            if c is None or o is None:
                return st
            csrc, osrc = self.objsrc(c.obj), self.objsrc(o.obj)
            if csrc is None or osrc is None:
                self.err(loc, "check_link needs two objects")
                return st
            lf, lk = csrc.link_field()
            if lf is None or csrc.owner != self.src_name(o.obj).rstrip("~"):
                self.err(loc, f"{self.src_name(c.obj)} has no link to {self.src_name(o.obj)}")
                return st
            same_snap = csrc.snapshot is not None and csrc.snapshot == osrc.snapshot

            def make(name, b):
                if name == "Unknown":
                    flds = {(c.obj, "*"), (o.obj, "*")}
                else:
                    flds = {(c.obj, lf), (o.obj, "uid")}
                pv = self.arm_value([c, o], flds)
                if pv is not None:
                    b["$arm_pc"] = self.push_pc(b, pv)
                if name == "Linked" or (name == "Unknown" and "fail_open" in self.opts):
                    if lk == "link_strong":
                        self.add_fact(b, ("link", c.obj, o.obj, "strong"))
                    elif same_snap or "weak_no_snap" in self.opts:
                        self.add_fact(b, ("link", c.obj, o.obj, f"weak:{csrc.snapshot}"))
                return b
            return self.run_arms(st, arms, LINK_ARMS, loc, depth, make)

        if op == "check_version":
            _, xvar, wvar, arms = s
            x, w = self.get(st, xvar, loc), self.get(st, wvar, loc)
            if x is None or w is None:
                return st
            xsrc = self.objsrc(x.obj)
            if xsrc is None:
                self.err(loc, f"'{xvar}' is not an object")
                return st
            if not xsrc.ordered and "unordered_ok" not in self.opts:
                self.err(loc, f"{self.src_name(x.obj)} does not declare ordered versions; "
                              f"only equality (a precondition) is allowed (A6)")
                return st
            if w.pure is None or self.kind_of(w.pure[0], w.pure[1]) != "witness":
                self.err(loc, f"'{wvar}' is not a witness field read from the target")
                return st
            t_origin = w.pure[0]
            if xsrc.ordered:
                self.assumptions.add(f"A6 ordered versions ({self.src_name(x.obj)})")

            def make(name, b):
                pv = self.arm_value([x, w], {(x.obj, "*"), (t_origin, "witness")})
                if pv is not None:
                    b["$arm_pc"] = self.push_pc(b, pv)
                if name == "NotOlder" or (name == "Unknown" and "fail_open" in self.opts):
                    self.add_fact(b, ("notolder", x.obj, t_origin))
                return b
            return self.run_arms(st, arms, VERSION_ARMS, loc, depth, make)

        if op == "check_ge":
            _, nvar, xvar, fname, arms = s
            n, x = self.get(st, nvar, loc), self.get(st, xvar, loc)
            if n is None or x is None:
                return st
            xsrc = self.objsrc(x.obj)
            if xsrc is None or xsrc.kind(fname) != "monotone":
                self.err(loc, f"{fname} is not a monotone field of '{xvar}'")
                return st

            def make(name, b):
                pv = self.arm_value([n, x], set(n.fields) | {(x.obj, fname)})
                if pv is not None:
                    b["$arm_pc"] = self.push_pc(b, pv)
                if name == "Ok":
                    self.add_fact(b, ("ge", nvar, x.obj, fname))
                return b
            return self.run_arms(st, arms, GE_ARMS, loc, depth, make)

        if op == "sink":
            _, name, var = s
            k = p.sinks.get(name)
            if k is None:
                self.err(loc, f"unknown sink {name}")
                return st
            if isinstance(k, Act):
                self.err(loc, f"{name} acts on an object; use act")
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

        if op == "act":
            return self.act(st, s, loc)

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
                pcv = self.pc(st)
                if pcv.age is not None and rmin != INF:
                    self.need(replace(pcv, age=pcv.age + dur), rmin, loc,
                              f"call to {name} (reaches a sink, under a branch)", "branch condition")
                if pcv.age is not None and self.sums.has_act(name):
                    self.err(loc, f"call to {name} under a branch reaches an action with identity or "
                                  f"version requirements; v0.2 checks those only inside one function")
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
                if j.origins:   # R8: remember where stored values came from
                    st = dict(st)
                    st[STORED] = st.get(STORED, frozenset()) | {(cell, o.rstrip("~") + "~")
                                                                for o in j.origins}
            return st

        if op == "load":
            _, dst, cell = s
            c = p.cells.get(cell)
            if c is None:
                self.err(loc, f"unknown cell {cell}")
                return st
            stored = frozenset(o for cc, o in st.get(STORED, frozenset()) if cc == cell)
            return self.assign(st, dst, V("aged", INF, frozenset(c.reasons) | {"Expired", "Unknown"},
                                          frozenset({f"cell {cell}"}) | stored))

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
            # R8 / P4: a loaded value's clock is that of what was stored, when known
            real = {o for o in v.origins if not o.startswith("cell ")}
            clocks = {self.clock_of(o) for o in (real or v.origins)}
            if "Unknown" in v.reasons:
                self.err(loc, f"'{var}' may have no timestamp (Unknown); use check")
            dom = clocks.pop() if len(clocks) == 1 else "mixed (" + ", ".join(sorted(clocks)) + ")"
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
                    if tag == "then" and v.pure and self.kind_of(*v.pure) == "stable":
                        self.add_fact(b, ("settrue", v.pure[0], v.pure[1]))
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
                    if (not _is_special(k) and h is not None and v.age is not None
                            and h.age is not None and v.age > h.age):
                        v = replace(v, age=INF)
                    widened[k] = v
                if widened == head:
                    break
                head = widened
            else:
                # no fixpoint within the limit: v0.1 keeps `head` as it is; v0.2 also
                # forgets every proof fact, which can only make it stricter
                head = {k: v for k, v in head.items() if k != FACTS}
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

    # ---- actions (R1, R3, R4, R6) ------------------------------------------
    def act(self, st, s, loc):
        _, name, var, tvar, pre = s
        k = self.p.sinks.get(name)
        if not isinstance(k, Act):
            self.err(loc, f"{name} is not an action")
            return st
        if pre not in (None, "uid", "ver"):
            self.err(loc, f"unknown precondition {pre!r}")
            return st
        t = self.get(st, tvar, loc)
        if t is None:
            return st
        o_y = t.obj
        tsrc = self.objsrc(o_y)
        if tsrc is None:
            self.err(loc, f"target '{tvar}' is not an object")
            return st
        v = self.get(st, var, loc) if var is not None else None
        if var is not None and v is None:
            return st
        pcs = self.pc_vals(st)
        vals = ([v] if v is not None else []) + pcs
        deps = self.deps(vals)
        what = f"action {name} on '{tvar}'"
        fresh_y = t.age is not None and t.age <= 0
        bound = pre in ("uid", "ver") or ("link_no_pre" in self.opts)
        facts = self.facts(st)
        req = set(k.require)

        if k.age_ms is not None:
            if v is not None:
                self.need(v, k.age_ms, loc, what, var)
            self.need(self.pc(st), k.age_ms, loc, f"{what} (decision taken under a branch)",
                      "branch condition")

        if "inc" in req:
            for o, F in sorted(deps.items()):
                F = F or {"*"}
                if self.inc_ok(st, o, F, o_y, pre, bound, fresh_y, vals, facts):
                    continue
                shown = ", ".join(sorted(F))
                self.err(loc, f"{what} needs Inc: it relies on {shown} of {o}, but "
                              f"{self.inc_hint(o, F, o_y, pre, st)}")

        if "norollback" in req:
            if k.witness_from is None:
                self.err(loc, f"{name} requires NoRollback but declares no witness_from")
            for o in sorted(deps):
                if self.src_name(o).rstrip("~") != k.witness_from:
                    continue
                if o.endswith("~") or ("notolder", o, o_y) not in facts:
                    self.err(loc, f"{what} needs NoRollback: {o} is not proven at least as new as "
                                  f"the version recorded on the target (use check_version)")
                elif pre != "ver" and "witness_no_pre" not in self.opts and not fresh_y:
                    self.err(loc, f"{what} needs NoRollback: the witness was read from a view of the "
                                  f"target that may be old; write with pre ver so the server confirms it")
                else:
                    self.rules.add("NoRollback")

        if "mono" in req:
            q = k.mono_field
            if q is None or tsrc.kind(q) != "monotone":
                self.err(loc, f"{name} requires Mono but {q!r} is not a monotone field of the target")
            elif k.server_mono:
                self.assumptions.add(f"A8 server-enforced monotone field ({q})")
                self.rules.add("Mono-server")
            elif var is None or ("ge", var, o_y, q) not in facts:
                self.err(loc, f"{what} needs Mono: '{var}' is not proven >= the observed {q} "
                              f"(use check_ge)")
            elif pre != "ver" and not fresh_y and "ge_allows" not in self.opts:
                self.err(loc, f"{what} needs Mono: an old observation of {q} is only a lower bound; "
                              f"write with pre ver, read the target fresh, or have the server enforce it")
            else:
                self.rules.add("Mono-guard")

        return self.elapse(st, INF if k.max_ms is None else k.max_ms)

    def identity_only(self, st, o, F):
        return all(f != "*" and self.permanent(st, o, f) for f in F)

    def inc_ok(self, st, o, F, o_y, pre, bound, fresh_y, vals, facts):
        if self.objsrc(o) is not None and not o.endswith("~"):
            if o == o_y and pre == "ver":                                       # I-ver
                self.rules.add("I-ver")
                return True
            ident = self.identity_only(st, o, F)
            if o == o_y and pre == "uid" and ident:                             # I-uid
                self.rules.add("I-uid")
                return True
            if ident and bound and ("link", o_y, o, "strong") in facts:         # I-link
                self.rules.add("I-link")
                return True
            if ident and bound:                                                 # I-snap
                ys, os_ = self.objsrc(o_y), self.objsrc(o)
                snap = ys.snapshot if ys.snapshot is not None and ys.snapshot == os_.snapshot else None
                weak = any(f[0] == "link" and f[1] == o_y and f[2] == o and f[3].startswith("weak")
                           for f in facts)
                by_name = ys.owner == self.src_name(o)
                if (snap is not None and (weak or by_name)) or \
                        ("weak_no_snap" in self.opts and weak):
                    self.assumptions.add(f"A7 snapshot ({snap})")
                    self.rules.add("I-snap")
                    return True
        # I-fresh
        if self.age_of(o, vals) <= 0 and (o == o_y or fresh_y):
            self.rules.add("I-fresh")
            return True
        return False

    def inc_hint(self, o, F, o_y, pre, st):
        if o.endswith("~"):
            return "that observation was replaced by a later read of the same view"
        if self.objsrc(o) is None:
            return "it is not an object observation, so only a fresh (0 ms) value is enough"
        if o == o_y:
            if pre != "ver":
                return "the target may have changed since it was read; write with pre ver"
            return "unexpected"
        if not self.identity_only(st, o, F):
            return ("these facts can change; only stable facts (a set stable field, the uid, "
                    "a link) survive, otherwise read fresh")
        if pre not in ("uid", "ver"):
            if any(f[0] == "link" and f[1] == o_y and f[2] == o for f in self.facts(st)):
                return ("a link binds the object that was read, not the one the server acts on; "
                        "add pre uid (R3 step 2)")
            return ("the target is chosen by name, so the server may act on another incarnation: "
                    "tie it to the one observed (check_link with a strong link, or a shared "
                    "snapshot) and write with pre uid")
        return ("the target is not tied to that incarnation: check_link with a strong link, "
                "or declare a shared snapshot (A7)")

    # ---- helpers ------------------------------------------------------------
    def clock_of(self, origin: str):
        name = origin.split("@")[0].rstrip("~")
        if name.startswith("cell "):
            return "unknown"
        src = self.p.sources.get(name)
        if src is None:
            return "unknown"
        return src.clock

    def ret_reasons(self, f: Fn):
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


def analyze(p: Program, opts=frozenset(), rules=None):
    """Return (errors, assumptions). Errors empty = accepted; the assumptions are
    the declared ones the verdict relies on (A6, A7, A8). If `rules` is a set, the
    names of the discharge rules used are added to it (for test coverage)."""
    errors, assumptions = set(), set()
    sums = Summaries(p)
    for name, src in sorted(p.sources.items()):
        if not isinstance(src, ObjSource):
            continue
        if src.has_ts and src.snapshot is not None:
            errors.add(CError("-", name, "a view that records its observation time shows the current "
                                         "state, so it cannot be in a snapshot group (A7)"))
        lf, _ = src.link_field()
        if lf is not None and not isinstance(p.sources.get(src.owner), ObjSource):
            errors.add(CError("-", name, f"link field {lf} needs an owner object view"))
        bad = [k for _, k in src.fields if k not in ("plain", "stable", "monotone", "link_strong",
                                                    "link_weak", "witness")]
        if bad:
            errors.add(CError("-", name, f"unknown field kinds {bad}"))
    for name, k in sorted(p.sinks.items()):
        if isinstance(k, Act) and (set(k.require) - set(REQUIREMENTS) or k.effect not in ("delete", "update")):
            errors.add(CError("-", name, "malformed action declaration"))
    if p.entry not in p.fns:
        errors.add(CError("-", "-", f"entry function {p.entry} missing"))
    for f in p.fns.values():
        if not f.legacy:
            _FnChecker(p, f, sums, errors, frozenset(opts), assumptions, rules).run()
    return sorted(errors, key=lambda e: (e.fn, e.loc, e.msg)), sorted(assumptions)


def check_program(p: Program, opts=frozenset()) -> list:
    return analyze(p, opts)[0]
