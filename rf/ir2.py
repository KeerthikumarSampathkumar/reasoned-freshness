"""Reasoned Freshness v0.2: additions to the model language.

Everything in ir.py stays valid and means the same. v0.2 adds *objects*:
things with an identity (an incarnation, like a Kubernetes UID) and versions,
read through views that may lag, and *actions* on them whose requirements are
about identity and version, not only age. See docs/DESIGN-v0.2.md and
docs/FORMAL-v0.2.md; rule names R1-R10 and assumptions A1-A8 refer to them.

Declarations
------------
ObjSource(fields, owner, has_ts, ordered, snapshot, max_ms, clock)
    One object (one key) seen through one view.
    fields    tuple of (name, kind):
                "plain"       may change in any new version
                "stable"      once set (truthy) for an incarnation, stays set (A3)
                "monotone"    never decreases within an incarnation (A8)
                "link_strong" names the owner incarnation; written when the
                              owner created the child, never rewritten (A5)
                "link_weak"   associates the child with its owner by name only
                "witness"     the owner version recorded by the last update
              Every object also has the field "uid" (its incarnation).
    owner     name of the ObjSource whose object owns this one, or None
    has_ts    the view records when it was observed (a direct GET); a cache
              does not (R2)
    ordered   versions can be compared for order (A6); otherwise equality only
    snapshot  name of a snapshot group: all views in a group show one
              consistent past state (A7), or None
    max_ms    longest time one read takes (None = unbounded)

Act(require, age_ms, effect, mono_field, server_mono, witness_from, max_ms)
    A sink that acts on a target object (R1).
    require       frozenset of "inc", "norollback", "mono"
    age_ms        optional Age(b) requirement, as in v0.1
    effect        "delete" or "update"
    mono_field    the monotone field an update writes (for "mono")
    server_mono   the server refuses to lower mono_field (A8, server-enforced)
    witness_from  ObjSource whose version an update records in the target's
                  "witness" field (for "norollback")

Statements (in addition to ir.py)
---------------------------------
("get", dst, objsource)                       dst := the object as the view shows it
("field", dst, objvar, fname)                 dst := one field of it ("uid" allowed)
("check_link", child, owner,
     {"Linked": b, "Unlinked": b, "Unknown": b})          R5
("check_version", objvar, witnessvar,
     {"NotOlder": b, "Older": b, "Unknown": b})            R6, ordered sources only
("check_ge", nvar, objvar, fname, {"Ok": b, "Below": b})  R6
("act", act, var, targetvar, pre)              pre is None, "uid" or "ver" (R4)

"_" may stand for any arm not listed, as in v0.1's check.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Optional

FIELD_KINDS = ("plain", "stable", "monotone", "link_strong", "link_weak", "witness")
REQUIREMENTS = ("inc", "norollback", "mono")
LINK_ARMS = ("Linked", "Unlinked", "Unknown")
VERSION_ARMS = ("NotOlder", "Older", "Unknown")
GE_ARMS = ("Ok", "Below")


@dataclass(frozen=True)
class ObjSource:
    fields: tuple = ()
    owner: Optional[str] = None
    has_ts: bool = False
    ordered: bool = False
    snapshot: Optional[str] = None
    max_ms: Optional[int] = 20
    clock: str = "mono"
    skew_ms: int = 0
    # not a dataclass field: tells the v0.1 simulator that this view does not
    # publish v0.1-style version numbers (objects carry their own versions)
    versioned = False
    may_lack_ts = False

    def kind(self, f):
        if f == "uid":
            return "uid"
        for name, k in self.fields:
            if name == f:
                return k
        return None

    def link_field(self):
        for name, k in self.fields:
            if k in ("link_strong", "link_weak"):
                return name, k
        return None, None

    def reasons(self) -> frozenset:
        r = {"Expired", "Superseded"}
        if not self.has_ts:
            r.add("Unknown")
        if self.clock.startswith("wall"):
            r.add("Future")
        return frozenset(r)


@dataclass(frozen=True)
class Act:
    require: frozenset = frozenset({"inc"})
    age_ms: Optional[int] = None
    effect: str = "delete"
    mono_field: Optional[str] = None
    server_mono: bool = False
    witness_from: Optional[str] = None
    max_ms: Optional[int] = 5
