"""Reasoned Freshness: a small model language for experiments.

Values that come from outside the program (sensors, servers, caches, replicas,
other processes) carry *observations*: when the fact was true at its source,
on which clock that time was recorded, and where it came from. A checker
(checker.py) refuses any program that could hand a value to a sink that needs
fresh data without first proving, with a `check`, that the value is young
enough -- and it keeps that proof honest while time passes.

The same model language is run by an interpreter (runtime.py) with a
simulated clock, so the checker's claims can be tested.

Declarations
------------
Source(clock, skew_ms, may_lack_ts, versioned, max_ms)
    clock      "mono"            monotonic clock of this process
               "wall"            wall clock of this host (can be stepped)
               "wall@<host>"     wall clock of another host
    skew_ms    largest possible error of the recorded timestamp (clock skew,
               clock steps). An assumption, stated by the programmer.
    may_lack_ts  the source sometimes delivers values without a timestamp
    versioned    the source announces newer versions (e.g. watch events, etags)
    max_ms     upper bound on how long one read takes (None = unbounded)

Sink(require_ms, max_ms)
    require_ms  the value (and every value the decision depended on) must be at
                most this old when the sink runs; None = sink accepts any age
                (e.g. a display that shows the age next to the value)
    max_ms      how long the sink call itself may take

Cell(reasons)
    long-lived storage (a cache entry, a field, a global). `reasons` lists
    the staleness reasons values stored there may have.

Fn(params, ret, body)
    params: list of (name, mode); mode is "timeless", "aged" or ("fresh", ms)
    ret:    the same modes, or None for no result

Statements (tuples)
-------------------
("read",   dst, source)                 dst := value observed at source
("const",  dst, value)                  dst := timeless literal
("derive", dst, [vars], op)             dst := op(vars); age = age of oldest input
("check",  var, max_ms, {"fresh": blk, reason: blk, ..., "_": blk})
                                        exhaustive freshness match
("sink",   sink, var)                   use var (must be fresh enough)
("sleep",  ms)                          time passes (bounded)
("await",  ms_or_None)                  time passes (None = unbounded)
("call",   dst_or_None, fn, [args])
("store",  cell, var)                   keep var in long-lived storage
("load",   dst, cell)                   read it back (proof of freshness is lost)
("stamp_now", dst, var)                 re-stamp var with the current time (bug pattern)
("now",    dst, clock)                  dst := current instant on "mono" or "wall"
("ts",     dst, var)                    dst := recorded observation instant of var
("sub",    dst, a, b)                   dst := a - b (instants -> duration)
("if",     var, then_blk, else_blk)     branch on var's truthiness
("repeat", n, body)                     loop exactly n times (n <= 8)
("loop",   body)                        loop an unknown number of times
("return", var)
("fail",   msg)

Staleness reasons (what a failed `check` can report)
----------------------------------------------------
Expired     older than the bound asked for
Unknown     no trustworthy timestamp (missing, or an empty cache cell)
Future      timestamp is ahead of now by more than the declared skew:
            the clock assumption is broken
Superseded  the source has announced a newer version
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional, Union
import hashlib
import json

REASONS = ("Expired", "Unknown", "Future", "Superseded")

Mode = Union[str, tuple]          # "timeless" | "aged" | ("fresh", ms)


@dataclass(frozen=True)
class Source:
    clock: str = "mono"
    skew_ms: int = 0
    may_lack_ts: bool = False
    versioned: bool = False
    max_ms: Optional[int] = 20

    def reasons(self) -> frozenset:
        r = {"Expired"}
        if self.may_lack_ts:
            r.add("Unknown")
        if self.clock.startswith("wall"):
            r.add("Future")
        if self.versioned:
            r.add("Superseded")
        return frozenset(r)


@dataclass(frozen=True)
class Sink:
    require_ms: Optional[int] = None
    max_ms: Optional[int] = 5


@dataclass(frozen=True)
class Cell:
    reasons: frozenset = frozenset({"Expired", "Unknown"})


@dataclass
class Fn:
    name: str
    params: list = field(default_factory=list)
    ret: Optional[Mode] = None
    body: list = field(default_factory=list)
    legacy: bool = False          # unchecked code: unknown duration, unknown ages


@dataclass
class Program:
    name: str
    sources: dict = field(default_factory=dict)
    sinks: dict = field(default_factory=dict)
    cells: dict = field(default_factory=dict)
    fns: dict = field(default_factory=dict)
    entry: str = "main"


def canonical(p: Program) -> str:
    data = {
        "sources": {k: vars(v) for k, v in sorted(p.sources.items())},
        "sinks": {k: vars(v) for k, v in sorted(p.sinks.items())},
        "cells": {k: sorted(v.reasons) for k, v in sorted(p.cells.items())},
        "fns": {n: {"params": f.params, "ret": f.ret, "body": f.body,
                    "legacy": f.legacy} for n, f in sorted(p.fns.items())},
        "entry": p.entry,
    }
    return json.dumps(data, sort_keys=True, default=list)


def program_hash(p: Program) -> str:
    return hashlib.sha256(canonical(p).encode()).hexdigest()
