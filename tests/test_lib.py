"""Unit tests for the run-time library (python3 tests/test_lib.py)."""
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from rf.lib import (Clock, Fresh, ProofExpired, Stale, Unhandled, check, derive,  # noqa: E402
                    needs_fresh, on, source, wall)


class FakeClock:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


def run():
    results = []

    def t(name, cond):
        results.append((name, bool(cond)))

    fc = FakeClock()
    clk = Clock("mono", fc)
    imu = source("imu", clock=clk)
    v = imu.observe(3.0)
    fc.t += 0.02
    r = check(v, 0.05)
    t("fresh within bound", isinstance(r, Fresh))
    fc.t += 0.1
    t("stale after bound", isinstance(check(v, 0.05), Stale) and check(v, 0.05).reason == "Expired")

    legacy = source("legacy", clock=clk, may_lack_ts=True)
    lv = legacy.observe(1)
    t("unknown timestamp", check(lv, 10).reason == "Unknown")
    try:
        on(check(lv, 10), fresh=lambda f: None, Expired=lambda s: None)
        t("missing Unknown arm refused", False)
    except Unhandled:
        t("missing Unknown arm refused", True)
    t("all arms run", on(check(lv, 10), fresh=lambda f: "f", Expired=lambda s: "e",
                         Unknown=lambda s: "u") == "u")

    remote = source("exchange", clock=Clock("wall@x", fc, skew=0.5))
    fut = remote.observe(1, at=fc.t + 5)
    t("future timestamp beyond skew", check(fut, 10).reason == "Future")
    near = remote.observe(1, at=fc.t - 0.2)
    t("skew counted against the bound", check(near, 0.6).reason == "Expired")

    rep = source("replica", clock=clk, versioned=True)
    old = rep.observe("a", version=1)
    rep.announce(2)
    t("superseded", check(old, 100).reason == "Superseded")

    a = imu.observe(1.0)
    fc.t += 1.0
    b = imu.observe(2.0)
    d = derive(lambda x, y: x + y, a, b)
    t("derived value is as old as oldest input", check(d, 0.5).reason == "Expired")

    # real-time proof expiry (uses the real monotonic clock)
    rt = source("rt")
    x = rt.observe(7)
    p = check(x, 0.05)
    t("proof valid now", p.value == 7)
    time.sleep(0.08)
    try:
        p.value
        t("proof expires as time passes", False)
    except ProofExpired:
        t("proof expires as time passes", True)

    @needs_fresh(0.1)
    def actuate(proof):
        return proof.value

    t("sink accepts fresh proof", actuate(check(rt.observe(1), 0.05)) == 1)
    try:
        actuate(check(rt.observe(1), 1.0))
        t("sink refuses a looser bound", False)
    except TypeError:
        t("sink refuses a looser bound", True)
    try:
        actuate(rt.observe(1))
        t("sink refuses unchecked value", False)
    except TypeError:
        t("sink refuses unchecked value", True)
    w = wall("local")
    t("wall clock helper", w.name == "wall@local")

    for name, ok in results:
        print(("PASS " if ok else "FAIL ") + name)
    print(f"{sum(ok for _, ok in results)}/{len(results)} passed")
    return all(ok for _, ok in results)


if __name__ == "__main__":
    sys.exit(0 if run() else 1)
