"""Interpreter for the model language, with a simulated clock.

Every value carries the observations it was computed from. Each observation
knows its *true* time (when the fact held at the source) and its *recorded*
timestamp (what the program can see; it may be missing, or off by up to the
source's declared skew). The program can only see recorded timestamps; the
test oracle sees true times.

Oracle (what counts as a violation):
  * stale-use:  a sink with require_ms = R runs while the value passed to it,
                or any branch condition it runs under, includes an
                observation whose true age is more than R;
  * unhandled:  a check reports a reason that has no arm.

The environment (a seeded random generator) decides how long every
time-consuming step takes (within its declared bound, often exactly the
bound), how old each read is, whether timestamps are missing, the clock skew
of each source (within the declared bound), and when versioned sources
publish newer versions.
"""
from __future__ import annotations
from dataclasses import dataclass, field
import random
from .ir import Program

UNBOUNDED_MAX = 20_000      # longest duration the environment picks for "unbounded"


@dataclass(frozen=True)
class Obs:
    src: str
    true_t: float
    rec_t: object          # float or None (no timestamp)
    skew: float
    clock: str
    version: int
    versioned: bool


@dataclass
class Val:
    payload: object
    obs: frozenset = frozenset()
    instant: object = None        # (clock, t) for instants


class Stop(Exception):
    pass


@dataclass
class Report:
    stale_uses: list = field(default_factory=list)
    unhandled: list = field(default_factory=list)
    failed: bool = False
    steps: int = 0
    fresh_uses: int = 0

    @property
    def violations(self):
        return len(self.stale_uses) + len(self.unhandled)


class Runner:
    def __init__(self, prog: Program, seed: int, weaken=frozenset(), contract=True):
        self.p = prog
        self.rng = random.Random(seed)
        self.now = 0.0
        self.wall_offset = self.rng.uniform(-1e5, 1e5)
        self.versions = {k: 0 for k in prog.sources}
        self.cells = {}
        self.rep = Report()
        self.weaken = weaken
        self.contract = contract
        # one hidden clock error per source, within its declared skew
        self.src_skew = {k: self.rng.uniform(-s.skew_ms, s.skew_ms) for k, s in prog.sources.items()}

    # ---- environment --------------------------------------------------------
    def pick(self, bound):
        r = self.rng.random()
        if bound is None:
            return self.rng.choice([0, 1, 50, 500, 5000, UNBOUNDED_MAX]) if r < 0.5 \
                else self.rng.uniform(0, UNBOUNDED_MAX)
        if r < 0.45:
            return float(bound)
        if r < 0.6:
            return 0.0
        return self.rng.uniform(0, bound)

    def elapse(self, t):
        if t <= 0:
            return
        self.now += t
        for k, s in self.p.sources.items():          # sources move on
            if s.versioned and self.rng.random() < min(0.5, t / 400):
                self.versions[k] += 1
        if self.rng.random() < 0.05:                 # NTP steps the wall clock
            self.wall_offset += self.rng.uniform(-2000, 2000)

    # ---- helpers ------------------------------------------------------------
    def pc_obs(self, pc):
        out = frozenset()
        for o in pc:
            out |= o
        return out

    def age_ok(self, obs, limit):
        return all(self.now - o.true_t <= limit for o in obs)

    def do_check(self, v: Val, limit):
        """The library's freshness test: uses recorded timestamps only."""
        if not v.obs:
            return "fresh"
        reasons = []
        for o in v.obs:
            if o.rec_t is None:
                reasons.append("Unknown")
                continue
            measured = self.now - o.rec_t
            margin = 0.0 if "no_skew" in self.weaken else o.skew
            if measured < -o.skew:
                reasons.append("Future")
            elif o.versioned and o.version < self.versions.get(o.src, o.version):
                reasons.append("Superseded")
            elif measured + margin > limit:
                reasons.append("Expired")
        for r in ("Unknown", "Future", "Superseded", "Expired"):
            if r in reasons:
                return r
        return "fresh"

    # ---- execution ------------------------------------------------------------
    def run(self):
        try:
            self.call(self.p.entry, [], [])
        except Stop:
            self.rep.failed = True
        except RecursionError:
            self.rep.failed = True
        return self.rep

    def call(self, name, args, pc):
        f = self.p.fns[name]
        if f.legacy:
            self.elapse(self.pick(None))
            o = Obs(f"{name}()", self.now - self.rng.uniform(0, 10_000), None, 0, "mono", 0, False)
            return Val(self.rng.randint(0, 3), frozenset({o}))
        env = {pn: a for (pn, _m), a in zip(f.params, args)}
        try:
            self.block(env, f.body, pc)
        except _Return as r:
            return r.val
        return None

    def block(self, env, stmts, pc):
        for s in stmts:
            self.rep.steps += 1
            if self.rep.steps > 20_000:
                raise Stop()
            self.stmt(env, s, pc)

    def assign(self, env, dst, v: Val, pc):
        if v.instant is None:
            v = Val(v.payload, v.obs | self.pc_obs(pc))
        env[dst] = v

    def stmt(self, env, s, pc):
        op = s[0]
        p = self.p
        if op == "const":
            self.assign(env, s[1], Val(s[2]), pc)
        elif op == "read":
            _, dst, name = s
            src = p.sources[name]
            self.elapse(self.pick(src.max_ms))
            lag = self.rng.choice([0.0, 2.0, 10.0, 30.0, 80.0, 300.0, 1000.0, 6000.0])
            true_t = self.now - lag * self.rng.random()
            rec = true_t + self.src_skew[name]
            if not self.contract and src.skew_ms and self.rng.random() < 0.3:
                rec = true_t + self.rng.choice([-1, 1]) * src.skew_ms * self.rng.uniform(1, 20)
            if src.may_lack_ts and self.rng.random() < 0.25:
                rec = None
            o = Obs(name, true_t, rec, float(src.skew_ms), src.clock,
                    self.versions[name], src.versioned)
            self.assign(env, dst, Val(self.rng.randint(0, 3), frozenset({o})), pc)
        elif op == "derive":
            _, dst, args, fop = s
            vs = [env[a] for a in args]
            pay = [v.payload for v in vs]
            if fop == "lt" and len(pay) == 2:
                r = pay[0] < pay[1]
            elif fop == "gt" and len(pay) == 2:
                r = pay[0] > pay[1]
            elif fop in ("sum", "add"):
                r = sum(x for x in pay if isinstance(x, (int, float)))
            elif fop == "any":
                r = any(pay)
            else:
                r = pay[0] if pay else None
            obs = frozenset()
            for v in vs:
                obs |= v.obs
            self.assign(env, dst, Val(r, obs), pc)
        elif op == "check":
            _, var, limit, arms = s
            v = env[var]
            outcome = self.do_check(v, float(limit))
            arm = arms.get(outcome, arms.get("_"))
            if arm is None:
                self.rep.unhandled.append((var, outcome))
                raise Stop()
            self.block(env, arm, pc)
        elif op == "sink":
            _, name, var = s
            k = p.sinks[name]
            v = env[var]
            if k.require_ms is not None:
                obs = v.obs | self.pc_obs(pc)
                if obs:
                    self.rep.fresh_uses += 1
                if not self.age_ok(obs, k.require_ms):
                    worst = max(self.now - o.true_t for o in obs)
                    self.rep.stale_uses.append((name, var, round(worst, 1), k.require_ms))
            self.elapse(self.pick(k.max_ms))
        elif op == "sleep":
            self.elapse(float(s[1]))
        elif op == "await":
            self.elapse(self.pick(s[1]))
        elif op == "call":
            _, dst, name, args = s
            r = self.call(name, [env[a] for a in args], pc)
            if dst is not None:
                self.assign(env, dst, r if r is not None else Val(None), pc)
        elif op == "store":
            _, cell, var = s
            v = env[var]
            self.cells[cell] = Val(v.payload, v.obs | self.pc_obs(pc))
        elif op == "load":
            _, dst, cell = s
            v = self.cells.get(cell)
            if v is None:          # empty cell: nothing trustworthy
                v = Val(0, frozenset({Obs(f"cell {cell}", -1e9, None, 0, "mono", 0, False)}))
            self.assign(env, dst, v, pc)
        elif op == "stamp_now":
            _, dst, var = s
            v = env[var]
            true_t = min((o.true_t for o in v.obs), default=self.now)
            o = Obs("stamp", true_t, self.now, 0.0, "mono", 0, False)
            self.assign(env, dst, Val(v.payload, frozenset({o})), pc)
        elif op == "now":
            _, dst, clock = s
            t = self.now if clock == "mono" else self.now + self.wall_offset
            env[dst] = Val(t, frozenset(), (clock, t))
        elif op == "ts":
            _, dst, var = s
            v = env[var]
            recs = [o.rec_t for o in v.obs]
            if not recs or any(r is None for r in recs):
                raise Stop()           # would crash: no timestamp
            o = min(v.obs, key=lambda o: o.rec_t)
            t = o.rec_t + (self.wall_offset if o.clock == "wall" else 0)
            env[dst] = Val(t, frozenset(), (o.clock, t))
        elif op == "sub":
            _, dst, a, b = s
            va, vb = env[a], env[b]
            if va.instant is not None and vb.instant is not None:
                env[dst] = Val(va.payload - vb.payload)
            else:
                self.assign(env, dst, Val((va.payload or 0) - (vb.payload or 0), va.obs | vb.obs), pc)
        elif op == "if":
            _, var, tb, eb = s
            v = env[var]
            new_pc = pc + [v.obs] if v.obs else pc
            self.block(env, tb if v.payload else eb, new_pc)
        elif op == "repeat":
            for _ in range(int(s[1])):
                self.block(env, s[2], pc)
        elif op == "loop":
            for _ in range(self.rng.choice([0, 1, 2, 3, 5])):
                self.block(env, s[1], pc)
        elif op == "return":
            v = env[s[1]]
            if v.instant is None:
                v = Val(v.payload, v.obs | self.pc_obs(pc))
            raise _Return(v)
        elif op == "fail":
            raise Stop()
        else:
            raise ValueError(op)


class _Return(Exception):
    def __init__(self, val):
        self.val = val


def run(prog: Program, seed: int, weaken=frozenset(), contract=True) -> Report:
    return Runner(prog, seed, weaken, contract).run()
