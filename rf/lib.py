"""Reasoned Freshness for ordinary Python code (run-time enforcement).

The model-language checker proves the rules statically. This module enforces
the same rules while a real program runs, so the idea can be tried today:

    imu = Source("imu", clock=MONO)
    v = imu.observe(reading)                    # Aged value
    on(check(v, 0.050),
       fresh=lambda f: motor(f),               # Fresh proof, valid for <= 50 ms of age
       Expired=lambda s: hold_position(s))

* `check` returns `Fresh` or `Stale(reason)`.
* `on` refuses to run unless every reason the value can have is handled.
* A `Fresh` proof expires: reading `.value` after the value has grown older
  than the checked bound raises `ProofExpired` (the time rule, at run time).
* `derive` keeps every input's observation, so a result is as old as its
  oldest input.
* Sinks declared with `@needs_fresh(seconds)` accept only an unexpired `Fresh`
  whose bound is within theirs.
"""
from __future__ import annotations
from dataclasses import dataclass, field
import functools
import time
from typing import Any, Callable, Optional

REASONS = ("Expired", "Unknown", "Future", "Superseded")


@dataclass(frozen=True)
class Clock:
    name: str
    read: Callable[[], float]
    skew: float = 0.0          # seconds the recorded time may be off by


MONO = Clock("mono", time.monotonic)


def wall(host: str = "local", skew: float = 0.0) -> Clock:
    return Clock(f"wall@{host}", time.time, skew)


@dataclass(frozen=True)
class Obs:
    source: str
    at: Optional[float]        # recorded time on `clock`, None = unknown
    clock: Clock
    version: Optional[int] = None


@dataclass(frozen=True)
class Aged:
    value: Any
    obs: tuple
    reasons: frozenset = frozenset({"Expired"})

    @property
    def origin(self) -> str:
        return ", ".join(sorted({o.source for o in self.obs})) or "timeless"


@dataclass
class Source:
    name: str
    clock: Clock = MONO
    may_lack_ts: bool = False
    versioned: bool = False
    latest: int = 0

    def reasons(self) -> frozenset:
        r = {"Expired"}
        if self.may_lack_ts:
            r.add("Unknown")
        if self.clock.name.startswith("wall"):
            r.add("Future")
        if self.versioned:
            r.add("Superseded")
        return frozenset(r)

    def observe(self, value, at: Optional[float] = None, version: Optional[int] = None) -> Aged:
        """Wrap a value read from this source. `at` is the time the source says
        the value was true; by default the time of reading."""
        if at is None and not self.may_lack_ts:
            at = self.clock.read()
        if self.versioned and version is not None:
            self.latest = max(self.latest, version)
        return Aged(value, (Obs(self.name, at, self.clock, version),), self.reasons())

    def announce(self, version: int):
        """The source has a newer version (e.g. a watch event, a new etag)."""
        self.latest = max(self.latest, version)


_SOURCES: dict = {}


def source(name, **kw) -> Source:
    s = _SOURCES.get(name) or Source(name, **kw)
    _SOURCES[name] = s
    return s


class ProofExpired(RuntimeError):
    pass


class Unhandled(RuntimeError):
    pass


@dataclass
class Fresh:
    aged: Aged
    bound: float               # the checked age bound, seconds
    _deadline: float = field(default=0.0)   # monotonic time when the proof runs out

    @property
    def value(self):
        if time.monotonic() > self._deadline:
            raise ProofExpired(f"value from {self.aged.origin} was checked as <= {self.bound}s old, "
                               f"but too much time has passed since; check again")
        return self.aged.value

    def remaining(self) -> float:
        return self._deadline - time.monotonic()


@dataclass(frozen=True)
class Stale:
    reason: str
    age: Optional[float]
    aged: Aged


def check(v: Aged, max_age: float):
    """Fresh if every observation is provably at most max_age old (skew included)."""
    worst = 0.0
    for o in v.obs:
        if o.at is None:
            return Stale("Unknown", None, v)
        measured = o.clock.read() - o.at
        if measured < -o.clock.skew:
            return Stale("Future", measured, v)
        src = _SOURCES.get(o.source)
        if src and src.versioned and o.version is not None and o.version < src.latest:
            return Stale("Superseded", measured, v)
        worst = max(worst, measured + o.clock.skew)
    if worst > max_age:
        return Stale("Expired", worst, v)
    return Fresh(v, max_age, time.monotonic() + (max_age - worst))


def on(result, fresh: Callable, **arms: Callable):
    """Exhaustive handling: every reason the value can have needs an arm
    (or a `_` arm)."""
    aged = result.aged
    missing = set(aged.reasons) - set(arms)
    if missing and "_" not in arms:
        raise Unhandled(f"no handler for {', '.join(sorted(missing))} (value from {aged.origin})")
    if isinstance(result, Fresh):
        return fresh(result)
    return arms.get(result.reason, arms.get("_"))(result)


def derive(fn: Callable, *inputs) -> Aged:
    """Compute from Aged inputs; the result carries every input's observations."""
    obs, reasons = (), frozenset()
    vals = []
    for x in inputs:
        if isinstance(x, Aged):
            obs += x.obs
            reasons |= x.reasons
            vals.append(x.value)
        else:
            vals.append(x)
    return Aged(fn(*vals), obs, reasons or frozenset({"Expired"}))


def needs_fresh(seconds: float):
    """Decorator for sinks: the first argument must be a Fresh proof whose
    bound fits and which has not expired."""
    def deco(f):
        @functools.wraps(f)
        def wrapper(proof, *a, **kw):
            if not isinstance(proof, Fresh):
                raise TypeError(f"{f.__name__} needs a Fresh proof (use check), got {type(proof).__name__}")
            if proof.bound > seconds:
                raise TypeError(f"{f.__name__} needs data <= {seconds}s old; proof only covers {proof.bound}s")
            proof.value     # raises ProofExpired if time has run out
            return f(proof, *a, **kw)
        return wrapper
    return deco
