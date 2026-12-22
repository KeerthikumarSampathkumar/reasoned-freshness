"""Reasoned Freshness v0.3: additions to the model language (DESIGN-v0.3.md).

Everything in ir.py and ir2.py stays valid and means the same.

Declarations
------------
Sink3(require_ms, max_ms, server_checks)
    A v0.1 sink whose receiver refuses the request, and says so, when the value it
    was sent is older than require_ms (A9). server_checks: frozenset, {"age"} or empty.
Act3(require, age_ms, effect, mono_field, server_mono, witness_from, max_ms, server_checks)
    A v0.2 action, plus:
      effect "create"   create the target key (R15); with pre "absent" the receiver
                        creates it only if no incarnation of the key exists
      server_checks     requirements the receiver enforces, refusing the action and
                        saying so when they fail (A9): subset of {"age", "inc"}

Statements (in addition to ir.py and ir2.py)
--------------------------------------------
("sink_try", sink, var, {"ok": b, "Rejected": b})                     R14
("act_try", act, var, targetvar, pre, {"ok": b, "Rejected": b})       R14
("act", act, var, targetvar, "absent")     pre "absent" for effect "create" (R15)
"""
from __future__ import annotations
from dataclasses import dataclass
from .ir import Sink
from .ir2 import Act

TRY_ARMS = ("ok", "Rejected")
SINK_CHECKS = ("age",)
ACT_CHECKS = ("age", "inc")
EFFECTS = ("delete", "update", "create")


@dataclass(frozen=True)
class Sink3(Sink):
    server_checks: frozenset = frozenset()


@dataclass(frozen=True)
class Act3(Act):
    server_checks: frozenset = frozenset()
