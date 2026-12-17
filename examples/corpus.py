"""Example programs, one or two per rule, with the verdict each should get."""
from rf.ir import Program, Fn, Source, Sink, Cell

SOURCES = {
    "imu":        Source(clock="mono", max_ms=2),                      # local sensor
    "price_api":  Source(clock="wall@exchange", skew_ms=50, max_ms=300),
    "replica":    Source(clock="wall@db", skew_ms=20, versioned=True, max_ms=40),
    "legacy_feed": Source(clock="mono", may_lack_ts=True, max_ms=50),
}
SINKS = {
    "motor":   Sink(require_ms=100, max_ms=2),
    "trade":   Sink(require_ms=1000, max_ms=100),
    "display": Sink(require_ms=None, max_ms=5),     # shows the age, accepts any
    "alert":   Sink(require_ms=5000, max_ms=50),
}
CELLS = {"cache": Cell(frozenset({"Expired", "Unknown", "Future"}))}


def prog(name, main, *fns):
    p = Program(name, dict(SOURCES), dict(SINKS), dict(CELLS))
    p.fns["main"] = Fn("main", body=main)
    for f in fns:
        p.fns[f.name] = f
    return p


FAIL = [("fail", "stale")]
ALL_STALE = {"Expired": FAIL, "Future": FAIL}       # arms for price_api

CORPUS = []


def case(cid, desc, expect, p):
    CORPUS.append((cid, desc, expect, p))


case("F01", "sensor value used without a check", "reject",
     prog("F01", [("read", "a", "imu"), ("sink", "motor", "a")]))

case("F02", "check, then use at once", "accept",
     prog("F02", [("read", "a", "imu"),
                  ("check", "a", 50, {"fresh": [("sink", "motor", "a")], "Expired": FAIL})]))

case("F03", "check, then an unbounded await, then use (time-of-check/time-of-use)", "reject",
     prog("F03", [("read", "a", "imu"),
                  ("check", "a", 50, {"fresh": [("await", None), ("sink", "motor", "a")],
                                      "Expired": FAIL})]))

case("F04", "check <= 50 ms, sleep 30 ms, sink needs <= 100 ms: still covered", "accept",
     prog("F04", [("read", "a", "imu"),
                  ("check", "a", 50, {"fresh": [("sleep", 30), ("sink", "motor", "a")],
                                      "Expired": FAIL})]))

case("F05", "check <= 50 ms, sleep 60 ms: proof no longer covers the 100 ms sink", "reject",
     prog("F05", [("read", "a", "imu"),
                  ("check", "a", 50, {"fresh": [("sleep", 60), ("sink", "motor", "a")],
                                      "Expired": FAIL})]))

case("F06", "source can lack timestamps but Unknown is not handled", "reject",
     prog("F06", [("read", "a", "legacy_feed"),
                  ("check", "a", 50, {"fresh": [("sink", "motor", "a")], "Expired": FAIL})]))

case("F07", "Unknown and Expired degrade to a display that shows the age", "accept",
     prog("F07", [("read", "a", "legacy_feed"),
                  ("check", "a", 50, {"fresh": [("sink", "motor", "a")],
                                      "Unknown": [("sink", "display", "a")],
                                      "Expired": [("sink", "display", "a")]})]))

case("F08", "a derived value is as old as its oldest input", "reject",
     prog("F08", [("read", "a", "imu"), ("read", "p", "price_api"),
                  ("check", "a", 20, {"fresh": [("derive", "x", ["a", "p"], "sum"),
                                                ("sink", "trade", "x")],
                                      "Expired": FAIL})]))

case("F09", "a constant sent under a branch on unchecked data (stale decision)", "reject",
     prog("F09", [("read", "p", "price_api"), ("const", "on", 1),
                  ("if", "p", [("sink", "motor", "on")], [])]))

case("F10", "checked, cached, later loaded and used: the proof does not survive storage", "reject",
     prog("F10", [("read", "a", "imu"),
                  ("check", "a", 50, {"fresh": [("store", "cache", "a")], "Expired": FAIL}),
                  ("await", None), ("load", "b", "cache"), ("sink", "motor", "b")]))

case("F11", "loaded from cache, then checked, then used", "accept",
     prog("F11", [("load", "b", "cache"),
                  ("check", "b", 50, {"fresh": [("sink", "motor", "b")],
                                      "Expired": FAIL, "Unknown": FAIL, "Future": FAIL})]))

case("F12", "re-stamping a value with the current time", "reject",
     prog("F12", [("read", "p", "price_api"), ("stamp_now", "q", "p"),
                  ("check", "q", 500, {"fresh": [("sink", "trade", "q")], "Expired": FAIL})]))

case("F13", "manual wall-clock age test instead of check", "reject",
     prog("F13", [("read", "p", "price_api"), ("now", "n", "wall"), ("ts", "t", "p"),
                  ("sub", "age", "n", "t"), ("const", "lim", 500),
                  ("derive", "ok", ["age", "lim"], "lt"),
                  ("if", "ok", [("sink", "trade", "p")], [])]))

case("F14", "checked once before a loop, used on every iteration", "reject",
     prog("F14", [("read", "a", "imu"),
                  ("check", "a", 50, {"fresh": [("loop", [("sleep", 10), ("sink", "motor", "a")])],
                                      "Expired": FAIL})]))

case("F15", "read and checked inside the loop", "accept",
     prog("F15", [("loop", [("read", "a", "imu"), ("sleep", 10),
                            ("check", "a", 50, {"fresh": [("sink", "motor", "a")],
                                                "Expired": [("sink", "display", "a")]})])]))

case("F16", "freshness contract on a parameter, kept by caller and callee", "accept",
     prog("F16", [("read", "a", "imu"),
                  ("check", "a", 40, {"fresh": [("call", None, "steer", ["a"])], "Expired": FAIL})],
          Fn("steer", params=[("x", ("fresh", 60))],
             body=[("sleep", 20), ("sink", "motor", "x")])))

case("F17", "callee spends longer than the parameter contract allows", "reject",
     prog("F17", [("read", "a", "imu"),
                  ("check", "a", 40, {"fresh": [("call", None, "steer", ["a"])], "Expired": FAIL})],
          Fn("steer", params=[("x", ("fresh", 60))],
             body=[("sleep", 50), ("sink", "motor", "x")])))

case("F18", "unchecked legacy call between check and use", "reject",
     prog("F18", [("read", "a", "imu"),
                  ("check", "a", 20, {"fresh": [("call", "z", "legacy_log", []),
                                                ("sink", "motor", "a")], "Expired": FAIL})],
          Fn("legacy_log", legacy=True)))

case("F19", "versioned replica: Superseded not handled", "reject",
     prog("F19", [("read", "r", "replica"),
                  ("check", "r", 500, {"fresh": [("sink", "trade", "r")], "Expired": FAIL,
                                       "Future": FAIL})]))

case("F20", "versioned replica: all reasons handled", "accept",
     prog("F20", [("read", "r", "replica"),
                  ("check", "r", 500, {"fresh": [("sink", "trade", "r")], "Expired": FAIL,
                                       "Future": FAIL, "Superseded": [("sink", "display", "r")]})]))

case("F21", "repeat 3 x 20 ms after a 30 ms check: 30+60+sink time <= 100", "accept",
     prog("F21", [("read", "a", "imu"),
                  ("check", "a", 30, {"fresh": [("repeat", 3, [("sleep", 20), ("sink", "motor", "a")])],
                                      "Expired": FAIL})]))

case("F22", "repeat 4 x 20 ms after a 30 ms check exceeds 100 ms", "reject",
     prog("F22", [("read", "a", "imu"),
                  ("check", "a", 30, {"fresh": [("repeat", 4, [("sleep", 20), ("sink", "motor", "a")])],
                                      "Expired": FAIL})]))

case("F23", "decision under a checked branch condition", "accept",
     prog("F23", [("read", "p", "price_api"), ("const", "buy", 1),
                  ("check", "p", 600, {"fresh": [("if", "p", [("sink", "trade", "buy")], [])],
                                       **ALL_STALE})]))

case("F24", "monotonic elapsed time is allowed (and needs no check)", "accept",
     prog("F24", [("now", "t0", "mono"), ("sleep", 5), ("now", "t1", "mono"),
                  ("sub", "d", "t1", "t0"), ("sink", "display", "d")]))
