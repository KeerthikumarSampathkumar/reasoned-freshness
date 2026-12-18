"""v0.2 example programs: one or more per new rule, with the verdict each
should get and the assumptions an accepted verdict may rely on.

The K-programs follow the patterns found in the 11 Kubernetes fixes
(DESIGN-v0.2.md section 2). They are small models written for the rules, not
conversions of those cases; the cases themselves are re-scored separately.
"""
from rf.ir import Program, Fn, Source, Cell
from rf.ir2 import ObjSource, Act

FAIL = [("fail", "x")]


def owner_src(**kw):
    d = dict(fields=(("deleting", "stable"), ("spec", "plain")), ordered=True)
    d.update(kw)
    return ObjSource(**d)


def child_src(link="link_strong", **kw):
    d = dict(fields=(("owner_ref", link), ("data", "plain"), ("size", "monotone"),
                     ("witness", "witness")), owner="own")
    d.update(kw)
    return ObjSource(**d)


ACTS = {
    "delete": Act(require=frozenset({"inc"}), effect="delete"),
    "apply_spec": Act(require=frozenset({"norollback"}), effect="update", witness_from="own"),
    "resize": Act(require=frozenset({"mono"}), effect="update", mono_field="size"),
    "resize_srv": Act(require=frozenset({"mono"}), effect="update", mono_field="size",
                      server_mono=True),
    "delete_fast": Act(require=frozenset({"inc"}), age_ms=100, effect="delete"),
}


def prog(name, main, own=None, kid=None, *fns, extra_sources=None):
    srcs = {"own": own or owner_src(), "kid": kid or child_src(),
            "sensor": Source(clock="mono", max_ms=2)}
    if extra_sources:
        srcs.update(extra_sources)
    p = Program(name, srcs, dict(ACTS), {"cache": Cell(frozenset({"Expired", "Unknown"}))})
    p.fns["main"] = Fn("main", body=main)
    for f in fns:
        p.fns[f.name] = f
    return p


CORPUS2 = []


def case(cid, desc, expect, p, assumptions=()):
    CORPUS2.append((cid, desc, expect, p, tuple(sorted(assumptions))))


def link_arms(linked):
    return {"Linked": linked, "Unlinked": FAIL, "Unknown": FAIL}


DECIDE = [("get", "o", "own"), ("field", "d", "o", "deleting")]

case("K01", "owner is deleting, delete the child it names, no checks", "reject",
     prog("K01", DECIDE + [("if", "d", [("get", "c", "kid"), ("act", "delete", None, "c", None)], [])]))

case("K02", "link check, then delete with a UID precondition (RMQ-648, PXC-716 pattern)", "accept",
     prog("K02", DECIDE + [("if", "d", [("get", "c", "kid"), ("check_link", "c", "o",
          link_arms([("act", "delete", None, "c", "uid")]))], [])]))

case("K03", "link check, then delete by name (CO-402 pattern): R3 step 2 fails", "reject",
     prog("K03", DECIDE + [("if", "d", [("get", "c", "kid"), ("check_link", "c", "o",
          link_arms([("act", "delete", None, "c", None)]))], [])]))

case("K04", "UID precondition on the child only, no snapshot (ECK-5249 pattern)", "reject",
     prog("K04", DECIDE + [("if", "d", [("get", "c", "kid"),
                                         ("act", "delete", None, "c", "uid")], [])]))

case("K05", "the same with owner and child in one snapshot", "accept",
     prog("K05", DECIDE + [("if", "d", [("get", "c", "kid"), ("act", "delete", None, "c", "uid")], [])],
          own=owner_src(snapshot="S"), kid=child_src(snapshot="S")),
     assumptions=["A7 snapshot (S)"])

case("K06", "decision on a plain spec field, link and precondition (PXC-725-like decision)", "reject",
     prog("K06", [("get", "o", "own"), ("field", "d", "o", "spec"),
                  ("if", "d", [("get", "c", "kid"), ("check_link", "c", "o",
                   link_arms([("act", "delete", None, "c", "uid")]))], [])]))

case("K07", "acting in the else branch: 'not deleting' is not a stable fact", "reject",
     prog("K07", DECIDE + [("if", "d", [], [("get", "c", "kid"), ("check_link", "c", "o",
          link_arms([("act", "delete", None, "c", "uid")]))])]))

WIT = [("get", "o", "own"), ("get", "t", "kid"), ("field", "w", "t", "witness")]

case("K08", "version witness, then apply the owner's spec with pre ver", "accept",
     prog("K08", WIT + [("check_version", "o", "w", {
         "NotOlder": [("field", "s", "o", "spec"), ("act", "apply_spec", "s", "t", "ver")],
         "Older": FAIL, "Unknown": FAIL})]),
     assumptions=["A6 ordered versions (own)"])

case("K09", "version witness without pre ver (ZK-314 pattern; amendment 1)", "reject",
     prog("K09", WIT + [("check_version", "o", "w", {
         "NotOlder": [("field", "s", "o", "spec"), ("act", "apply_spec", "s", "t", None)],
         "Older": FAIL, "Unknown": FAIL})]))

case("K10", "version order on a source that does not declare it", "reject",
     prog("K10", WIT + [("check_version", "o", "w", {
         "NotOlder": [("field", "s", "o", "spec"), ("act", "apply_spec", "s", "t", "ver")],
         "Older": FAIL, "Unknown": FAIL})], own=owner_src(ordered=False)))

case("K11", "fail open: apply when the witness is missing (ZK-314 pattern)", "reject",
     prog("K11", WIT + [("check_version", "o", "w", {
         "NotOlder": [("field", "s", "o", "spec"), ("act", "apply_spec", "s", "t", "ver")],
         "Older": FAIL,
         "Unknown": [("field", "s", "o", "spec"), ("act", "apply_spec", "s", "t", "ver")]})]))

GROW = [("read", "n", "sensor"), ("get", "t", "kid")]

case("K12", "monotone guard, then resize with pre ver", "accept",
     prog("K12", GROW + [("check_ge", "n", "t", "size", {
         "Ok": [("act", "resize", "n", "t", "ver")], "Below": FAIL})]))

case("K13", "monotone guard on a cached size, resize without pre (RMQ-653 pattern)", "reject",
     prog("K13", GROW + [("check_ge", "n", "t", "size", {
         "Ok": [("act", "resize", "n", "t", None)], "Below": FAIL})]))

case("K14", "server-enforced monotone field: no guard needed", "accept",
     prog("K14", GROW + [("act", "resize_srv", "n", "t", None)]),
     assumptions=["A8 server-enforced monotone field (size)"])

case("K15", "a direct read checked at 0 ms, decision on a plain field (I-fresh)", "accept",
     prog("K15", [("get", "y", "kid"), ("check", "y", 0, {
         "fresh": [("field", "d", "y", "data"), ("if", "d", [("act", "delete", None, "y", None)], [])],
         "Expired": FAIL, "Superseded": FAIL})], kid=child_src(has_ts=True)))

case("K16", "an action inside a function called under a branch (model limitation)", "reject",
     prog("K16", DECIDE + [("if", "d", [("call", None, "cleanup", [])], [])], None, None,
          Fn("cleanup", body=[("get", "c", "kid"), ("act", "delete", None, "c", "uid")])))

case("K17", "a second read of the child replaces the one the link was checked on", "reject",
     prog("K17", DECIDE + [("if", "d", [("get", "c", "kid"), ("check_link", "c", "o",
          link_arms([("get", "c", "kid"), ("act", "delete", None, "c", "uid")]))], [])]))

case("K18", "decision through a derived value of a stable field (conservative)", "reject",
     prog("K18", DECIDE + [("derive", "dd", ["d"], "any"), ("if", "dd", [("get", "c", "kid"),
          ("check_link", "c", "o", link_arms([("act", "delete", None, "c", "uid")]))], [])]))

case("K19", "Age requirement on an action, data never checked", "reject",
     prog("K19", [("read", "a", "sensor"), ("get", "c", "kid"),
                  ("if", "a", [("act", "delete_fast", None, "c", "ver")], [])]))

case("K20", "weak (name) link without a shared snapshot", "reject",
     prog("K20", DECIDE + [("if", "d", [("get", "c", "kid"), ("check_link", "c", "o",
          link_arms([("act", "delete", None, "c", "uid")]))], [])],
          kid=child_src(link="link_weak")))

case("K21", "weak (name) link with a shared snapshot", "accept",
     prog("K21", DECIDE + [("if", "d", [("get", "c", "kid"), ("check_link", "c", "o",
          link_arms([("act", "delete", None, "c", "uid")]))], [])],
          own=owner_src(snapshot="S"), kid=child_src(link="link_weak", snapshot="S")),
     assumptions=["A7 snapshot (S)"])

case("K22", "check_link that does not handle Unknown", "reject",
     prog("K22", DECIDE + [("if", "d", [("get", "c", "kid"), ("check_link", "c", "o",
          {"Linked": [("act", "delete", None, "c", "uid")], "Unlinked": FAIL})], [])]))

case("K23", "pre ver on the target covers facts about the target itself", "accept",
     prog("K23", [("get", "t", "kid"), ("field", "x", "t", "data"),
                  ("if", "x", [("act", "delete", None, "t", "ver")], [])]))

case("K24", "pre uid covers only identity facts about the target, not a plain field", "reject",
     prog("K24", [("get", "t", "kid"), ("field", "x", "t", "data"),
                  ("if", "x", [("act", "delete", None, "t", "uid")], [])]))
