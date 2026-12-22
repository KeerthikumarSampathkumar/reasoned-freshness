"""Simulator for the v0.3 model language (DESIGN-v0.3.md).

Extends runtime2.py (frozen) without changing it: v0.1 and v0.2 statements run
exactly as there, and v0.3 adds:

* sink_try / act_try: the receiver checks the requirements declared in
  `server_checks` and refuses the action (arm "Rejected", no effect) when they
  fail (A9); otherwise the action is applied (arm "ok") and the oracle checks
  every requirement as for a plain sink or act;
* effect "create": with pre "absent" the receiver creates the key only if no
  incarnation exists; without it, an existing object is overwritten;
* the oracle's Inc (b') (DESIGN-v0.3 R13): whenever an action relies on any
  input, the incarnation acted on must be the one the target was observed as
  (for a create: the key must still be as observed, absent or not).

Planted bug / breach: weaken={"breach_A9"}: receivers accept stale requests.
"""
from __future__ import annotations
from .ir import Program
from .ir2 import ObjSource, Act
from . import runtime as r1
from . import runtime2 as r2
from .runtime2 import OObs


class Runner(r2.Runner):
    # ---- statements ---------------------------------------------------------------
    def stmt(self, env, s, pc):
        op = s[0]
        if op == "sink_try":
            _, name, var, arms = s
            k = self.p.sinks[name]
            v = env[var]
            checks = set(getattr(k, "server_checks", ()))
            ok = True
            if "age" in checks and k.require_ms is not None and "breach_A9" not in self.weaken:
                ok = self.age_ok(v.obs, k.require_ms)
            if ok:
                super().stmt(env, ("sink", name, var), pc)
                outcome = "ok"
            else:
                self.elapse(self.pick(k.max_ms))
                outcome = "Rejected"
            self.try_arm(arms, outcome, env, pc)
        elif op == "act_try":
            _, name, var, tv, pre, arms = s
            applied = self.act(env, ("act", name, var, tv, pre), pc, server=True)
            self.try_arm(arms, "ok" if applied else "Rejected", env, pc)
        elif op == "act":
            self.act(env, s, pc)
        else:
            super().stmt(env, s, pc)

    def try_arm(self, arms, outcome, env, pc):
        arm = arms.get(outcome, arms.get("_"))
        if arm is None:
            self.rep.unhandled.append(("arm", outcome))
            raise r1.Stop()
        self.block(env, arm, pc)

    # ---- actions ----------------------------------------------------------------------
    def inc_problems(self, name, obs, fobs, y, cur, create):
        """The oracle's Inc, as a list of problems (empty = holds)."""
        saved = self.rep.inc_violations
        self.rep.inc_violations = []
        if obs:
            self.check_inc(name, obs, fobs, y, cur)               # (a) and v0.2's (b)
            # (b') the incarnation acted on is the observed target's
            if create:
                if cur["uid"] != y.uid:
                    self.rep.inc_violations.append((name, "key not as observed when created", y.src))
            elif cur["uid"] != y.uid:
                self.rep.inc_violations.append((name, "acted on another incarnation than the "
                                                      "observed target", y.src))
        out = self.rep.inc_violations
        self.rep.inc_violations = saved
        return out

    def act(self, env, s, pc, server=False):
        _, name, var, tv, pre = s
        k: Act = self.p.sinks[name]
        y = env[tv].objobs
        v = env[var] if var is not None else None
        cur = self.cur(y.src)
        create = k.effect == "create"
        ignore = "server_ignores_pre" in self.weaken
        if pre == "absent":
            ok = cur["uid"] is None or ignore
        elif pre and not ignore:
            ok = cur["uid"] == y.uid if pre == "uid" else (cur["uid"] == y.uid and cur["rev"] == y.rev)
        else:
            ok = True
        if cur["uid"] is None and not create:
            ok = False                     # nothing to act on
        obs = (v.obs if v is not None else frozenset()) | self.pc_obs(pc)
        fobs = (self.fobs_of(v) if v is not None else frozenset()) | self.pc_fobs(pc)
        checks = set(getattr(k, "server_checks", ())) if server else set()
        if ok and checks and "breach_A9" not in self.weaken:
            if "age" in checks and k.age_ms is not None and not self.age_ok(obs, k.age_ms):
                ok = False
            if "inc" in checks and "inc" in k.require and \
                    self.inc_problems(name, obs, fobs, y, cur, create):
                ok = False
        if not ok:
            self.rep.acts_refused += 1
            self.elapse(self.pick(k.max_ms))
            return False
        self.rep.acts_applied += 1
        if obs:
            self.rep.fresh_uses += 1
        req = set(k.require)
        if k.age_ms is not None and not self.age_ok(obs, k.age_ms):
            worst = max(self.now - o.true_t for o in obs)
            self.rep.stale_uses.append((name, var, round(worst, 1), k.age_ms))
        if "inc" in req:
            self.rep.inc_violations += self.inc_problems(name, obs, fobs, y, cur, create)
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
                    self.rep.acts_applied -= 1
                    self.rep.acts_refused += 1
                    self.elapse(self.pick(k.max_ms))
                    return False
        # apply the effect
        if k.effect == "delete":
            self._remove(y.src)
        elif create and cur["uid"] is None:
            self._create(y.src)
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
        return True


def run(prog: Program, seed: int, weaken=frozenset(), contract=True) -> r2.Report:
    return Runner(prog, seed, weaken, contract).run()
