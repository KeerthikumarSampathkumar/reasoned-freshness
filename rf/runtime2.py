"""Simulator for the v0.2 model language, with ground truth for objects.

Extends runtime.py (frozen) without changing it: v0.1 statements run exactly as
there (same environment choices, so v0.1 programs give the same results for
the same seed), and v0.2 statements add a world of objects.

World. Each ObjSource is one object (one key). The true state of a key is a
history of states over time; a state has an incarnation id (uid, never reused,
A4), a revision (the true order of versions), the version token the program
can see (the revision if the view is ordered, otherwise an unrelated number,
so comparing tokens means nothing, A6), and field values. The environment:
  * updates objects (plain fields change; stable fields can only become set,
    A3; monotone fields only grow, A8);
  * marks owners as deleting (stable), then removes them together with their
    children, then creates a new owner incarnation with new children, whose
    strong and weak link fields name the new owner (A5);
  * removes and re-creates children of a living owner.
Program actions (`act`) also change the world.

Views. A view with a timestamp (a direct read) shows the current state and
records the time. A cache shows the state at some past time (lag up to
UNBOUNDED_MAX) and records no time. All views in one snapshot group show the
same past state, fixed when the group is first read in a run (A7); with
contract=False each view lags independently.

Oracle, at each action that the server applies (FORMAL-v0.2.md section 6):
  Age(b)      every observation the action depends on is at most b ms old;
  Inc         (a) every (observation, field) it depends on still holds of that
              incarnation: uid, link fields and set stable fields always do;
              otherwise the incarnation must be the current one and the field
              unchanged ("*" = the same revision); observations that are not
              of objects must be 0 ms old; (b) the incarnation acted on is the
              observed one (same key) or a child linked to it (owner key);
  NoRollback  every observation of the witness source is at least as new
              (by true revision) as the one behind the target's last update;
  Mono(q)     the value written is >= the current value of q.
A rejected precondition means no effect and nothing to check.

Planted bug: weaken={"server_ignores_pre"} (W1).
Assumption breaches: weaken={"breach_A3"} (stable fields can be cleared),
{"breach_A5"} (link fields can be rewritten); contract=False also lets every
view in a snapshot group lag on its own (breach of A7).

Note on links: the oracle's (b) compares with the true owner recorded when the
child was created ("owner_uid"), not with the link field, so a rewritten link
(breach_A5) is visible to the oracle.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from .ir import Program
from .ir2 import ObjSource, Act
from . import runtime as r1

UNBOUNDED_MAX = r1.UNBOUNDED_MAX
LAGS = [0.0, 0.0, 5.0, 40.0, 300.0, 2000.0, 8000.0]
WARMUP_STEPS = 100          # 10 s of world history before the program starts


@dataclass(frozen=True)
class OObs:
    """An observation of one object through one view."""
    src: str
    true_t: float
    rec_t: object
    skew: float
    clock: str
    version: int          # token the program sees (unused for objects; see token)
    versioned: bool
    uid: object = None
    rev: int = 0
    token: int = 0
    vals: tuple = ()      # sorted (field, value) pairs
    oid: int = 0          # unique per observation

    def get(self, f):
        if f == "uid":
            return self.uid
        return dict(self.vals).get(f)


@dataclass
class Report(r1.Report):
    inc_violations: list = field(default_factory=list)
    rollback_violations: list = field(default_factory=list)
    mono_violations: list = field(default_factory=list)
    acts_applied: int = 0
    acts_refused: int = 0

    @property
    def violations(self):
        return (len(self.stale_uses) + len(self.unhandled) + len(self.inc_violations)
                + len(self.rollback_violations) + len(self.mono_violations))


class Runner(r1.Runner):
    def __init__(self, prog: Program, seed: int, weaken=frozenset(), contract=True):
        super().__init__(prog, seed, weaken, contract)
        self.rep = Report()
        self.objs = {k: s for k, s in prog.sources.items() if isinstance(s, ObjSource)}
        # versions of v0.1 sources only (ObjSources are not "versioned" in the v0.1 sense)
        self.versions = {k: 0 for k in prog.sources if k not in self.objs}
        self.rev = 0
        self.uid_next = 1
        self.oid_next = 1
        self.hist = {k: [] for k in self.objs}           # key -> [(t, state)]
        self.snap_t = {}
        state = {}
        for k in self._order():
            state[k] = self._new_state(k, state)
        for k in self.objs:
            self.hist[k].append((0.0, state[k]))
        if self.objs:
            # warm-up: a history before the program starts, so that caches can
            # show older versions and older incarnations
            for _ in range(WARMUP_STEPS):
                self.now += 100.0
                self.world_step(100.0)

    # ---- world ----------------------------------------------------------------
    def _order(self):
        """Owners before children."""
        out, seen = [], set()

        def visit(k):
            if k in seen or k not in self.objs:
                return
            seen.add(k)
            o = self.objs[k].owner
            if o:
                visit(o)
            out.append(k)
        for k in self.objs:
            visit(k)
        return out

    def cur(self, k):
        return self.hist[k][-1][1]

    def _bump(self):
        self.rev += 1
        return self.rev

    def _token(self, k, rev):
        return rev if self.objs[k].ordered else self.rng.randint(0, 10**6)

    def _new_state(self, k, state=None):
        src = self.objs[k]
        owner_uid = None
        if src.owner:
            ow = (state or {}).get(src.owner) if state is not None else None
            ow = ow if ow is not None else (self.cur(src.owner) if self.hist.get(src.owner) else None)
            if ow is None or ow["uid"] is None:
                return {"uid": None, "rev": self._bump(), "token": 0, "vals": {}, "owner_uid": None,
                        "witness_rev": None}
            owner_uid = ow["uid"]
        uid = self.uid_next
        self.uid_next += 1
        rev = self._bump()
        vals = {}
        for name, kind in src.fields:
            if kind == "plain":
                vals[name] = self.rng.randint(0, 3)
            elif kind == "stable":
                vals[name] = 0
            elif kind == "monotone":
                vals[name] = self.rng.randint(0, 3)
            elif kind in ("link_strong", "link_weak"):
                vals[name] = owner_uid
            elif kind == "witness":
                vals[name] = None
        wrev = None
        if src.owner and any(kd == "witness" for _, kd in src.fields) and self.rng.random() < 0.8:
            # created by the owner's controller, which recorded the owner's version
            ow = (state or {}).get(src.owner) or (self.cur(src.owner) if self.hist.get(src.owner) else None)
            if ow is not None and ow["uid"] is not None:
                for name, kind in src.fields:
                    if kind == "witness":
                        vals[name] = ow["token"]
                wrev = ow["rev"]
        return {"uid": uid, "rev": rev, "token": self._token(k, rev), "vals": vals,
                "owner_uid": owner_uid, "witness_rev": wrev}

    def _set(self, k, st):
        self.hist[k].append((self.now, st))

    def _children(self, k):
        return [c for c, s in self.objs.items() if s.owner == k]

    def _remove(self, k):
        for c in self._children(k):
            self._remove(c)
        if self.cur(k)["uid"] is not None:
            self._set(k, {"uid": None, "rev": self._bump(), "token": 0, "vals": {},
                          "owner_uid": None, "witness_rev": None})

    def _create(self, k):
        self._set(k, self._new_state(k))
        for c in self._children(k):
            self._create(c)

    def _update(self, k, changes=None):
        s = self.cur(k)
        if s["uid"] is None:
            return
        src = self.objs[k]
        vals = dict(s["vals"])
        if changes is None:
            changes = {}
            for name, kind in src.fields:
                if kind == "plain" and self.rng.random() < 0.6:
                    changes[name] = self.rng.randint(0, 3)
                elif kind == "stable" and self.rng.random() < 0.15:
                    changes[name] = 1
                elif kind == "stable" and "breach_A3" in self.weaken and self.rng.random() < 0.3:
                    changes[name] = 0                      # a "stable" field is cleared
                elif kind in ("link_strong", "link_weak") and "breach_A5" in self.weaken \
                        and self.rng.random() < 0.3:
                    changes[name] = self.rng.randint(1, self.uid_next)   # link rewritten
                elif kind == "monotone" and self.rng.random() < 0.5:
                    changes[name] = vals[name] + self.rng.randint(1, 3)
        vals.update(changes)
        rev = self._bump()
        self._set(k, dict(s, rev=rev, token=self._token(k, rev), vals=vals))

    def world_step(self, t):
        if not self.objs or t <= 0:
            return
        n = 1 + int(min(t, 4000) // 700)
        for _ in range(n):
            if self.rng.random() >= min(0.7, t / 150):
                continue
            k = self.rng.choice(list(self.objs))
            src, s = self.objs[k], self.cur(k)
            r = self.rng.random()
            if src.owner is None:
                stable = [f for f, kd in src.fields if kd == "stable"]
                deleting = any(s["vals"].get(f) for f in stable)
                if s["uid"] is None:
                    self._create(k)
                elif deleting and r < 0.5:
                    self._remove(k)
                elif r < 0.25 and stable:
                    self._update(k, {stable[0]: 1})
                else:
                    self._update(k)
            else:
                owner = self.cur(src.owner)
                if owner["uid"] is None:
                    continue
                wf = [f for f, kd in src.fields if kd == "witness"]
                if s["uid"] is None:
                    self._create(k)
                elif r < 0.15:
                    self._remove(k)
                elif r < 0.45 and wf:
                    # another reconcile applied the owner's current spec
                    self._update(k, {f: owner["token"] for f in wf})
                    s2 = dict(self.cur(k))
                    s2["witness_rev"] = max(owner["rev"], s.get("witness_rev") or 0)
                    self.hist[k][-1] = (self.hist[k][-1][0], s2)
                else:
                    self._update(k)

    def elapse(self, t):
        if t <= 0:
            return
        super().elapse(t)
        self.world_step(t)

    # ---- views ------------------------------------------------------------------
    def state_at(self, k, t):
        h = self.hist[k]
        best = h[0]
        for item in h:
            if item[0] <= t:
                best = item
            else:
                break
        return best[1]

    def observe(self, name):
        src = self.objs[name]
        if src.has_ts:
            tau = self.now
        elif src.snapshot is not None and self.contract:
            if src.snapshot not in self.snap_t:
                self.snap_t[src.snapshot] = max(0.0, self.now - self.rng.choice(LAGS) * self.rng.random())
            tau = self.snap_t[src.snapshot]
        else:
            tau = max(0.0, self.now - self.rng.choice(LAGS) * self.rng.random())
        s = self.state_at(name, tau)
        rec = tau if src.has_ts else None
        self.oid_next += 1
        return OObs(name, tau, rec, float(src.skew_ms), src.clock, 0, False,
                    uid=s["uid"], rev=s["rev"], token=s["token"],
                    vals=tuple(sorted(s["vals"].items())), oid=self.oid_next)

    def do_check(self, v, limit):
        """v0.1's check, extended: an object observation is Superseded when the
        object has moved on (another incarnation or revision)."""
        plain = r1.Val(v.payload, frozenset(o for o in v.obs if not isinstance(o, OObs)), v.instant)
        reasons = []
        res = super().do_check(plain, limit) if plain.obs else "fresh"
        if res != "fresh":
            reasons.append(res)
        for o in v.obs:
            if not isinstance(o, OObs):
                continue
            if o.rec_t is None:
                reasons.append("Unknown")
                continue
            c = self.cur(o.src)
            measured = self.now - o.rec_t
            if c["uid"] != o.uid or c["rev"] != o.rev:
                reasons.append("Superseded")
            elif measured + o.skew > limit:
                reasons.append("Expired")
        for r in ("Unknown", "Future", "Superseded", "Expired"):
            if r in reasons:
                return r
        return "fresh"

    # ---- values carry (observation, field) pairs as well ---------------------------
    @staticmethod
    def fobs_of(v):
        return getattr(v, "fobs", frozenset())

    def mk(self, payload, obs=frozenset(), fobs=frozenset(), instant=None):
        v = r1.Val(payload, obs, instant)
        v.fobs = frozenset(fobs)
        return v

    def pc_obs(self, pc):
        out = frozenset()
        for o in pc:
            out |= (o[0] if isinstance(o, tuple) else o)
        return out

    def pc_fobs(self, pc):
        out = frozenset()
        for o in pc:
            if isinstance(o, tuple):
                out |= o[1]
        return out

    def assign(self, env, dst, v, pc):
        if v.instant is None:
            fo = self.fobs_of(v) | self.pc_fobs(pc)
            v2 = r1.Val(v.payload, v.obs | self.pc_obs(pc))
            v2.fobs = fo
            if hasattr(v, "objobs"):
                v2.objobs = v.objobs
            v = v2
        env[dst] = v

    # ---- statements -------------------------------------------------------------
    def block(self, env, stmts, pc):
        for s in stmts:
            self.rep.steps += 1
            if self.rep.steps > 20_000:
                raise r1.Stop()
            self.stmt(env, s, pc)

    def stmt(self, env, s, pc):
        op = s[0]
        if op == "get":
            _, dst, name = s
            src = self.objs[name]
            self.elapse(self.pick(src.max_ms))
            o = self.observe(name)
            v = self.mk(dict(o.vals) if o.uid is not None else None, frozenset({o}), {(o, "*")})
            v.objobs = o
            self.assign(env, dst, v, pc)
        elif op == "field":
            _, dst, var, f = s
            x = env[var]
            o = x.objobs
            fo = frozenset(p for p in self.fobs_of(x) if p[0] is not o) | {(o, f)}
            self.assign(env, dst, self.mk(o.get(f), x.obs, fo), pc)
        elif op == "derive":
            _, dst, args, fop = s
            vs = [env[a] for a in args]
            super().stmt(env, s, pc)
            fo = frozenset()
            for v in vs:
                fo |= self.fobs_of(v)
            env[dst].fobs = self.fobs_of(env[dst]) | fo
        elif op == "if":
            _, var, tb, eb = s
            v = env[var]
            new_pc = pc + [(v.obs, self.fobs_of(v))] if v.obs else pc
            self.block(env, tb if v.payload else eb, new_pc)
        elif op == "check":
            _, var, limit, arms = s
            v = env[var]
            outcome = self.do_check(v, float(limit))
            arm = arms.get(outcome, arms.get("_"))
            if arm is None:
                self.rep.unhandled.append((var, outcome))
                raise r1.Stop()
            self.block(env, arm, pc)
        elif op == "check_link":
            _, cv, ov, arms = s
            c, o = env[cv].objobs, env[ov].objobs
            lf, lk = self.objs[c.src].link_field()
            if c.uid is None or o.uid is None or c.get(lf) is None:
                outcome = "Unknown"
            elif lk == "link_weak":
                outcome = "Linked"           # a name match cannot tell incarnations apart
            else:
                outcome = "Linked" if c.get(lf) == o.uid else "Unlinked"
            if outcome == "Unknown":
                fo = {(c, "*"), (o, "*")}
            else:
                fo = {(c, lf), (o, "uid")}
            self.arm(arms, outcome, env, pc, frozenset({c, o}) | env[cv].obs | env[ov].obs, fo)
        elif op == "check_version":
            _, xv, wv, arms = s
            x, w = env[xv].objobs, env[wv]
            if x.uid is None or w.payload is None:
                outcome = "Unknown"
            else:
                outcome = "NotOlder" if x.token >= w.payload else "Older"
            wfo = {p for p in self.fobs_of(w) if p[1] == "witness"}
            self.arm(arms, outcome, env, pc, env[xv].obs | w.obs, {(x, "*")} | wfo)
        elif op == "check_ge":
            _, nv, xv, f, arms = s
            n, x = env[nv], env[xv].objobs
            q = x.get(f)
            ok = q is not None and isinstance(n.payload, (int, float)) and n.payload >= q
            outcome = "Ok" if ok else "Below"
            self.arm(arms, outcome, env, pc, n.obs | env[xv].obs, set(self.fobs_of(n)) | {(x, f)})
        elif op == "act":
            self.act(env, s, pc)
        elif op == "load":
            super().stmt(env, s, pc)
            env[s[1]].fobs = frozenset()
        elif op in ("read", "const", "store", "stamp_now", "now", "ts", "sub", "sink", "sleep",
                    "await", "call", "repeat", "loop", "return", "fail"):
            super().stmt(env, s, pc)
            v = env.get(s[1]) if op in ("read", "const", "stamp_now", "sub") else None
            if v is not None and not hasattr(v, "fobs"):
                v.fobs = self.pc_fobs(pc)
        else:
            raise ValueError(op)

    def arm(self, arms, outcome, env, pc, obs, fobs):
        arm = arms.get(outcome, arms.get("_"))
        if arm is None:
            self.rep.unhandled.append(("arm", outcome))
            raise r1.Stop()
        self.block(env, arm, pc + [(frozenset(obs), frozenset(fobs))])

    # ---- actions and the oracle ------------------------------------------------------
    def permanent(self, o, f):
        src = self.objs.get(o.src)
        if src is None or f == "*":
            return False
        k = src.kind(f)
        if k in ("uid", "link_strong", "link_weak"):
            return True
        if k == "stable" and o.get(f):
            return True
        return False

    def act(self, env, s, pc):
        _, name, var, tv, pre = s
        k: Act = self.p.sinks[name]
        y = env[tv].objobs
        v = env[var] if var is not None else None
        cur = self.cur(y.src)
        if pre and "server_ignores_pre" not in self.weaken:
            ok = cur["uid"] == y.uid if pre == "uid" else (cur["uid"] == y.uid and cur["rev"] == y.rev)
        else:
            ok = True
        if cur["uid"] is None:
            ok = False                     # nothing to act on
        if not ok:
            self.rep.acts_refused += 1
            self.elapse(self.pick(k.max_ms))
            return
        self.rep.acts_applied += 1
        obs = (v.obs if v is not None else frozenset()) | self.pc_obs(pc)
        fobs = (self.fobs_of(v) if v is not None else frozenset()) | self.pc_fobs(pc)
        if obs:
            self.rep.fresh_uses += 1
        req = set(k.require)
        if k.age_ms is not None and not self.age_ok(obs, k.age_ms):
            worst = max(self.now - o.true_t for o in obs)
            self.rep.stale_uses.append((name, var, round(worst, 1), k.age_ms))
        if "inc" in req:
            self.check_inc(name, obs, fobs, y, cur)
        if "norollback" in req and k.witness_from:
            last = cur.get("witness_rev")
            for o in obs:
                if isinstance(o, OObs) and o.src == k.witness_from and last is not None and o.rev < last:
                    self.rep.rollback_violations.append((name, o.src, o.rev, last))
        if "mono" in req and k.mono_field:
            n = v.payload if v is not None else None
            q = cur["vals"].get(k.mono_field)
            if q is not None and (not isinstance(n, (int, float)) or n < q):
                if not k.server_mono:
                    self.rep.mono_violations.append((name, n, q))
                else:
                    self.rep.acts_applied -= 1      # the server refuses the write
                    self.rep.acts_refused += 1
                    self.elapse(self.pick(k.max_ms))
                    return
        # apply the effect
        if k.effect == "delete":
            self._remove(y.src)
        else:
            changes = {}
            if k.mono_field and v is not None and isinstance(v.payload, (int, float)):
                changes[k.mono_field] = v.payload
            wsrc = self.objs[y.src]
            wf = [f for f, kd in wsrc.fields if kd == "witness"]
            wit_rev = None
            if k.witness_from:
                ws = [o for o in obs if isinstance(o, OObs) and o.src == k.witness_from and o.uid is not None]
                if ws:
                    best = max(ws, key=lambda o: o.rev)
                    wit_rev = best.rev
                    for f in wf:
                        changes[f] = best.token
            self._update(y.src, changes)
            if wit_rev is not None:
                s2 = dict(self.cur(y.src))
                s2["witness_rev"] = max(wit_rev, cur.get("witness_rev") or 0)
                self.hist[y.src][-1] = (self.hist[y.src][-1][0], s2)
        self.elapse(self.pick(k.max_ms))

    def last_state(self, k, uid):
        for _, s in reversed(self.hist[k]):
            if s["uid"] == uid:
                return s
        return None

    def check_inc(self, name, obs, fobs, y, cur):
        fields = {}
        for o, f in fobs:
            fields.setdefault(o, set()).add(f)
        for o in obs:
            if not isinstance(o, OObs):
                if self.now - o.true_t > 0:
                    self.rep.inc_violations.append((name, "not current", o.src))
                continue
            F = fields.get(o) or {"*"}
            c = self.cur(o.src)
            # (a) the facts still hold. Checked against the true history, not
            # against the assumptions: a field of the current incarnation must
            # still have the observed value; a permanent fact about an incarnation
            # that is gone must have held until its last state.
            for f in F:
                if f != "*" and self.permanent(o, f):
                    last = c if c["uid"] == o.uid else self.last_state(o.src, o.uid)
                    val = (last or {}).get("uid") if f == "uid" else (last or {}).get("vals", {}).get(f)
                    if last is not None and val != o.get(f):
                        self.rep.inc_violations.append((name, "a stable fact did not last", o.src, f))
                        break
                    continue
                if c["uid"] != o.uid:
                    self.rep.inc_violations.append((name, "incarnation changed", o.src, f))
                    break
                if f == "*":
                    if c["rev"] != o.rev:
                        self.rep.inc_violations.append((name, "object changed", o.src))
                        break
                elif c["vals"].get(f) != o.get(f):
                    self.rep.inc_violations.append((name, "field changed", o.src, f))
                    break
            # (b) the action hits that incarnation or a child linked to it
            if o.uid is None:
                # the decision saw the owner absent: the child acted on must belong to an
                # owner incarnation that is gone, not to one that is alive now
                if self.objs[y.src].owner == o.src and cur["owner_uid"] is not None \
                        and cur["owner_uid"] == self.cur(o.src)["uid"]:
                    self.rep.inc_violations.append((name, "acted on a child of a living owner seen absent",
                                                    o.src))
                continue
            if o.src == y.src and cur["uid"] != o.uid:
                self.rep.inc_violations.append((name, "acted on another incarnation", o.src))
            elif self.objs[y.src].owner == o.src and cur["owner_uid"] != o.uid:
                self.rep.inc_violations.append((name, "acted on a child of another incarnation", o.src))


def run(prog: Program, seed: int, weaken=frozenset(), contract=True) -> Report:
    return Runner(prog, seed, weaken, contract).run()
