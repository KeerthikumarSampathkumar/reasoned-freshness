"""Independent conversion of the blind-sample cases (evaluation/blind/INSTRUCTIONS.md).

Converter: <your name or handle>
Date: <date>
Time taken: <hours>
Looked at anything on the "do not open" list? <no / yes: what>
"""
from rf.ir import Program, Fn, Source, Sink, Cell
from rf.ir2 import ObjSource, Act
from rf.ir3 import Sink3, Act3

FAIL = [("fail", "x")]
CASES = []


def P(name, sources, sinks, cells, main):
    p = Program(name, sources, sinks, cells)
    p.fns["main"] = Fn("main", body=main)
    return p


# ---------------------------------------------------------------------------
# 1. study5 #17  apache/kafka  d46781d4db3f9330c64a01078b96637f75a02419
#    KAFKA-15221; Fix the race between fetch requests from a rebooted follower. (#14053)
# Functions read (parent commit):
# Choices made:
# ---------------------------------------------------------------------------
src = {}       # name -> Source(...) / ObjSource(...)
snk = {}       # name -> Sink(...) / Act(...)  (Sink3 / Act3 in v0.3 forms)
cells = {}     # name -> Cell(frozenset({...}))
CASES.append(dict(
    id="B-5-17", study="study5", order=17,
    before=None,      # P("B-17", src, snk, cells, [ ...statements... ])
    after=None,       # or None, with after_status explaining why it is not expressible
    after_status="",
    before_v02=None,  # same program as `before` if no v0.2 rule applies (rule 9)
    after_v02=None,
    before_v03=None,  # same as the v0.2 form unless rule 10 applies
    after_v03=None,
    faulty=None,      # ("main", op, key)
    use=None,         # ("main", op, key)
    notes="",
))

# ---------------------------------------------------------------------------
# 2. study4 #5  kubernetes/kubernetes  1efdf39a5e33af76f8644d6b25adfe151ea17761
#    scheduler: check preemption eligibility against the in-memory nomination
# Functions read (parent commit):
# Choices made:
# ---------------------------------------------------------------------------
src = {}       # name -> Source(...) / ObjSource(...)
snk = {}       # name -> Sink(...) / Act(...)  (Sink3 / Act3 in v0.3 forms)
cells = {}     # name -> Cell(frozenset({...}))
CASES.append(dict(
    id="B-4-5", study="study4", order=5,
    before=None,      # P("B-5", src, snk, cells, [ ...statements... ])
    after=None,       # or None, with after_status explaining why it is not expressible
    after_status="",
    before_v02=None,  # same program as `before` if no v0.2 rule applies (rule 9)
    after_v02=None,
    faulty=None,      # ("main", op, key)
    use=None,         # ("main", op, key)
    notes="",
))

# ---------------------------------------------------------------------------
# 3. study5 #125  apache/kafka  5c0fd36ee53052fa8a92dac1266fee3aaf16d7a1
#    KAFKA-9823: Remember the sent generation for the coordinator request (#8445)
# Functions read (parent commit):
# Choices made:
# ---------------------------------------------------------------------------
src = {}       # name -> Source(...) / ObjSource(...)
snk = {}       # name -> Sink(...) / Act(...)  (Sink3 / Act3 in v0.3 forms)
cells = {}     # name -> Cell(frozenset({...}))
CASES.append(dict(
    id="B-5-125", study="study5", order=125,
    before=None,      # P("B-125", src, snk, cells, [ ...statements... ])
    after=None,       # or None, with after_status explaining why it is not expressible
    after_status="",
    before_v02=None,  # same program as `before` if no v0.2 rule applies (rule 9)
    after_v02=None,
    before_v03=None,  # same as the v0.2 form unless rule 10 applies
    after_v03=None,
    faulty=None,      # ("main", op, key)
    use=None,         # ("main", op, key)
    notes="",
))

# ---------------------------------------------------------------------------
# 4. study4 #511  kubernetes/kubernetes  66fdbe105831e08b588dd01039a7e3130fd2d36f
#    fix using stale pod when evict failed and retry (#133461)
# Functions read (parent commit):
# Choices made:
# ---------------------------------------------------------------------------
src = {}       # name -> Source(...) / ObjSource(...)
snk = {}       # name -> Sink(...) / Act(...)  (Sink3 / Act3 in v0.3 forms)
cells = {}     # name -> Cell(frozenset({...}))
CASES.append(dict(
    id="B-4-511", study="study4", order=511,
    before=None,      # P("B-511", src, snk, cells, [ ...statements... ])
    after=None,       # or None, with after_status explaining why it is not expressible
    after_status="",
    before_v02=None,  # same program as `before` if no v0.2 rule applies (rule 9)
    after_v02=None,
    faulty=None,      # ("main", op, key)
    use=None,         # ("main", op, key)
    notes="",
))

# ---------------------------------------------------------------------------
# 5. study5 #239  apache/pulsar  2a4d158948cb4bacb0d99be9520a83502427f962
#    [fix][broker] Refresh stale partition metadata before rejecting a partition (#27105)
# Functions read (parent commit):
# Choices made:
# ---------------------------------------------------------------------------
src = {}       # name -> Source(...) / ObjSource(...)
snk = {}       # name -> Sink(...) / Act(...)  (Sink3 / Act3 in v0.3 forms)
cells = {}     # name -> Cell(frozenset({...}))
CASES.append(dict(
    id="B-5-239", study="study5", order=239,
    before=None,      # P("B-239", src, snk, cells, [ ...statements... ])
    after=None,       # or None, with after_status explaining why it is not expressible
    after_status="",
    before_v02=None,  # same program as `before` if no v0.2 rule applies (rule 9)
    after_v02=None,
    before_v03=None,  # same as the v0.2 form unless rule 10 applies
    after_v03=None,
    faulty=None,      # ("main", op, key)
    use=None,         # ("main", op, key)
    notes="",
))

# ---------------------------------------------------------------------------
# 6. study4 #76  apache/kafka  19b61135aa626342c3402daba6c092f4e4b7fa2f
#    KAFKA-21649: Do not assign partitions that no longer exist when upgrading a classic group (#24366)
# Functions read (parent commit):
# Choices made:
# ---------------------------------------------------------------------------
src = {}       # name -> Source(...) / ObjSource(...)
snk = {}       # name -> Sink(...) / Act(...)  (Sink3 / Act3 in v0.3 forms)
cells = {}     # name -> Cell(frozenset({...}))
CASES.append(dict(
    id="B-4-76", study="study4", order=76,
    before=None,      # P("B-76", src, snk, cells, [ ...statements... ])
    after=None,       # or None, with after_status explaining why it is not expressible
    after_status="",
    before_v02=None,  # same program as `before` if no v0.2 rule applies (rule 9)
    after_v02=None,
    faulty=None,      # ("main", op, key)
    use=None,         # ("main", op, key)
    notes="",
))

# ---------------------------------------------------------------------------
# 7. study5 #356  apache/pulsar  075b625993746a6c2d72343cb969845aed2cd28a
#    [fix][proxy] Refresh auth data if ProxyLookupRequests (#20067)
# Functions read (parent commit):
# Choices made:
# ---------------------------------------------------------------------------
src = {}       # name -> Source(...) / ObjSource(...)
snk = {}       # name -> Sink(...) / Act(...)  (Sink3 / Act3 in v0.3 forms)
cells = {}     # name -> Cell(frozenset({...}))
CASES.append(dict(
    id="B-5-356", study="study5", order=356,
    before=None,      # P("B-356", src, snk, cells, [ ...statements... ])
    after=None,       # or None, with after_status explaining why it is not expressible
    after_status="",
    before_v02=None,  # same program as `before` if no v0.2 rule applies (rule 9)
    after_v02=None,
    before_v03=None,  # same as the v0.2 form unless rule 10 applies
    after_v03=None,
    faulty=None,      # ("main", op, key)
    use=None,         # ("main", op, key)
    notes="",
))

# ---------------------------------------------------------------------------
# 8. study4 #6  kubernetes/kubernetes  0323d3cac57d40d509328d692ed8d2420ce2674c
#    scheduler/noderesources: ignore stale extraNodeAllocatableResources on unbound pods
# Functions read (parent commit):
# Choices made:
# ---------------------------------------------------------------------------
src = {}       # name -> Source(...) / ObjSource(...)
snk = {}       # name -> Sink(...) / Act(...)  (Sink3 / Act3 in v0.3 forms)
cells = {}     # name -> Cell(frozenset({...}))
CASES.append(dict(
    id="B-4-6", study="study4", order=6,
    before=None,      # P("B-6", src, snk, cells, [ ...statements... ])
    after=None,       # or None, with after_status explaining why it is not expressible
    after_status="",
    before_v02=None,  # same program as `before` if no v0.2 rule applies (rule 9)
    after_v02=None,
    faulty=None,      # ("main", op, key)
    use=None,         # ("main", op, key)
    notes="",
))

# ---------------------------------------------------------------------------
# 9. study5 #238  apache/pulsar  fb8916a266f8ed64203eb2e0241efe0e37307762
#    [fix][ml] Read published positions through stale read-only caches (#27223)
# Functions read (parent commit):
# Choices made:
# ---------------------------------------------------------------------------
src = {}       # name -> Source(...) / ObjSource(...)
snk = {}       # name -> Sink(...) / Act(...)  (Sink3 / Act3 in v0.3 forms)
cells = {}     # name -> Cell(frozenset({...}))
CASES.append(dict(
    id="B-5-238", study="study5", order=238,
    before=None,      # P("B-238", src, snk, cells, [ ...statements... ])
    after=None,       # or None, with after_status explaining why it is not expressible
    after_status="",
    before_v02=None,  # same program as `before` if no v0.2 rule applies (rule 9)
    after_v02=None,
    before_v03=None,  # same as the v0.2 form unless rule 10 applies
    after_v03=None,
    faulty=None,      # ("main", op, key)
    use=None,         # ("main", op, key)
    notes="",
))

# ---------------------------------------------------------------------------
# 10. study4 #119  hashicorp/nomad  4b91c3407825c67312961dd12ab3dd5098e7d04e
#    DHV: fix unmet claims handling for terminal allocations (#27613)
# Functions read (parent commit):
# Choices made:
# ---------------------------------------------------------------------------
src = {}       # name -> Source(...) / ObjSource(...)
snk = {}       # name -> Sink(...) / Act(...)  (Sink3 / Act3 in v0.3 forms)
cells = {}     # name -> Cell(frozenset({...}))
CASES.append(dict(
    id="B-4-119", study="study4", order=119,
    before=None,      # P("B-119", src, snk, cells, [ ...statements... ])
    after=None,       # or None, with after_status explaining why it is not expressible
    after_status="",
    before_v02=None,  # same program as `before` if no v0.2 rule applies (rule 9)
    after_v02=None,
    faulty=None,      # ("main", op, key)
    use=None,         # ("main", op, key)
    notes="",
))

# ---------------------------------------------------------------------------
# 11. study6 A#137  ben-manes/caffeine  5603fd1f8a14576d3b94174c31f00deca83b4553
#    drop a reload whose entry expires during the load  (chosen by hand; see CASES.md)
# Functions read (parent commit):
# Choices made (rule 12: where each bound and each wait comes from):
# ---------------------------------------------------------------------------
src = {}       # name -> Source(...)
snk = {}       # name -> Sink(...)  (Sink3 in v0.3 forms)
cells = {}     # name -> Cell(frozenset({...}))
CASES.append(dict(
    id="B-6-A137", study="study6", order=137, part="A",
    before=None,      # P("B-6-A137", src, snk, cells, [ ...statements... ])
    after=None,       # or None, with after_status explaining why it is not expressible
    after_status="",
    before_v03=None,  # same program as `before` unless rule 10 applies
    after_v03=None,
    faulty=None,      # ("main", op, key)
    use=None,         # ("main", op, key)
    notes="",
))

# ---------------------------------------------------------------------------
# 12. study6 A#148  cockroachdb/cockroach  0e5a2c290159bf04681cf053ef6d7aae9089b74e
#    cloud/amazon: pre-refresh AWS credentials to avoid in-flight expiry  (chosen by hand)
# Functions read (parent commit):
# Choices made (rule 12: where each bound and each wait comes from):
# ---------------------------------------------------------------------------
src = {}       # name -> Source(...)
snk = {}       # name -> Sink(...)  (Sink3 in v0.3 forms)
cells = {}     # name -> Cell(frozenset({...}))
CASES.append(dict(
    id="B-6-A148", study="study6", order=148, part="A",
    before=None,      # P("B-6-A148", src, snk, cells, [ ...statements... ])
    after=None,       # or None, with after_status explaining why it is not expressible
    after_status="",
    before_v03=None,  # same program as `before` unless rule 10 applies
    after_v03=None,
    faulty=None,      # ("main", op, key)
    use=None,         # ("main", op, key)
    notes="",
))

# ---------------------------------------------------------------------------
# 13. study6 A#70  coredns/coredns  c0adbae99b704ca1d6b9e56165203299eca22e70
#    plugin/cache: preserve monotonic time for TTL expiry (#8346)
# Functions read (parent commit):
# Choices made (rule 12: where each bound and each wait comes from):
# ---------------------------------------------------------------------------
src = {}       # name -> Source(...)
snk = {}       # name -> Sink(...)  (Sink3 in v0.3 forms)
cells = {}     # name -> Cell(frozenset({...}))
CASES.append(dict(
    id="B-6-A70", study="study6", order=70, part="A",
    before=None,      # P("B-6-A70", src, snk, cells, [ ...statements... ])
    after=None,       # or None, with after_status explaining why it is not expressible
    after_status="",
    before_v03=None,  # same program as `before` unless rule 10 applies
    after_v03=None,
    faulty=None,      # ("main", op, key)
    use=None,         # ("main", op, key)
    notes="",
))

# ---------------------------------------------------------------------------
# 14. study6 B#12  nearform/fast-jwt  fc1ddbbe5ce38066ba2cea0b0ce0233932757167
#    GHSA-x937-hj6v-793p: Verifier cache accepts expired JWTs without iat
# Functions read (parent commit):
# Choices made (rule 12: where each bound and each wait comes from):
# ---------------------------------------------------------------------------
src = {}       # name -> Source(...)
snk = {}       # name -> Sink(...)  (Sink3 in v0.3 forms)
cells = {}     # name -> Cell(frozenset({...}))
CASES.append(dict(
    id="B-6-B12", study="study6", order=12, part="B",
    before=None,      # P("B-6-B12", src, snk, cells, [ ...statements... ])
    after=None,       # or None, with after_status explaining why it is not expressible
    after_status="",
    before_v03=None,  # same program as `before` unless rule 10 applies
    after_v03=None,
    faulty=None,      # ("main", op, key)
    use=None,         # ("main", op, key)
    notes="",
))

# ---------------------------------------------------------------------------
# 15. study6 B#15  zitadel/zitadel  4925fab849d39a88674485d937b79e54318b48a8
#    GHSA-v77h-2w3m-94hx: Missing token expiration validation in JWT IdP provider
# Functions read (parent commit):
# Choices made (rule 12: where each bound and each wait comes from):
# ---------------------------------------------------------------------------
src = {}       # name -> Source(...)
snk = {}       # name -> Sink(...)  (Sink3 in v0.3 forms)
cells = {}     # name -> Cell(frozenset({...}))
CASES.append(dict(
    id="B-6-B15", study="study6", order=15, part="B",
    before=None,      # P("B-6-B15", src, snk, cells, [ ...statements... ])
    after=None,       # or None, with after_status explaining why it is not expressible
    after_status="",
    before_v03=None,  # same program as `before` unless rule 10 applies
    after_v03=None,
    faulty=None,      # ("main", op, key)
    use=None,         # ("main", op, key)
    notes="",
))

# ---------------------------------------------------------------------------
# 16. study6 B#89  goauthentik/authentik  6672e6aaa41e0f2c9bfb1e4d8b51cf114969e830
#    GHSA-ch7q-53v8-73pc: invitation expiry is delayed by at least 5 minutes
# Functions read (parent commit):
# Choices made (rule 12: where each bound and each wait comes from):
# ---------------------------------------------------------------------------
src = {}       # name -> Source(...)
snk = {}       # name -> Sink(...)  (Sink3 in v0.3 forms)
cells = {}     # name -> Cell(frozenset({...}))
CASES.append(dict(
    id="B-6-B89", study="study6", order=89, part="B",
    before=None,      # P("B-6-B89", src, snk, cells, [ ...statements... ])
    after=None,       # or None, with after_status explaining why it is not expressible
    after_status="",
    before_v03=None,  # same program as `before` unless rule 10 applies
    after_v03=None,
    faulty=None,      # ("main", op, key)
    use=None,         # ("main", op, key)
    notes="",
))

# ---------------------------------------------------------------------------
# 17. study6 B#103  auth0/nextjs-auth0  a4f061aed02ffa132feca8adfbd11704df17e1c3
#    GHSA-pjr6-jx7r-j4r6: SDK v4 missing session invalidation
# Functions read (parent commit):
# Choices made (rule 12: where each bound and each wait comes from):
# ---------------------------------------------------------------------------
src = {}       # name -> Source(...)
snk = {}       # name -> Sink(...)  (Sink3 in v0.3 forms)
cells = {}     # name -> Cell(frozenset({...}))
CASES.append(dict(
    id="B-6-B103", study="study6", order=103, part="B",
    before=None,      # P("B-6-B103", src, snk, cells, [ ...statements... ])
    after=None,       # or None, with after_status explaining why it is not expressible
    after_status="",
    before_v03=None,  # same program as `before` unless rule 10 applies
    after_v03=None,
    faulty=None,      # ("main", op, key)
    use=None,         # ("main", op, key)
    notes="",
))

# ---------------------------------------------------------------------------
# 18. study7 #32  spiffe/go-spiffe  572d1631a833b798bee34ab52b284b0739aa2fc8
#    Upgrade Golang 1.26 (#447): the "Resumed sessions" part
# Functions read (parent commit):
# Choices made (rule 12: where each bound and each wait comes from):
# ---------------------------------------------------------------------------
src = {}       # name -> Source(...)
snk = {}       # name -> Sink(...)  (Sink3 in v0.3 forms)
cells = {}     # name -> Cell(frozenset({...}))
CASES.append(dict(
    id="B-7-32", study="study7", order=32,
    before=None,      # P("B-7-32", src, snk, cells, [ ...statements... ])
    after=None,       # or None, with after_status explaining why it is not expressible
    after_status="",
    before_v03=None,  # same program as `before` unless rule 10 applies
    after_v03=None,
    faulty=None,      # ("main", op, key)
    use=None,         # ("main", op, key)
    notes="",
))

# ---------------------------------------------------------------------------
# 19. study7 #83  external-secrets/external-secrets  2053df7b7c40ee40f52f31731a1370d5783acae7
#    fix(vault): Treat tokens expiring in <60s as expired (#3637)
# Functions read (parent commit):
# Choices made (rule 12: where each bound and each wait comes from):
# ---------------------------------------------------------------------------
src = {}       # name -> Source(...)
snk = {}       # name -> Sink(...)  (Sink3 in v0.3 forms)
cells = {}     # name -> Cell(frozenset({...}))
CASES.append(dict(
    id="B-7-83", study="study7", order=83,
    before=None,      # P("B-7-83", src, snk, cells, [ ...statements... ])
    after=None,       # or None, with after_status explaining why it is not expressible
    after_status="",
    before_v03=None,  # same program as `before` unless rule 10 applies
    after_v03=None,
    faulty=None,      # ("main", op, key)
    use=None,         # ("main", op, key)
    notes="",
))

# ---------------------------------------------------------------------------
# 20. study7 #86  cert-manager/cert-manager  ba4923541555b01cbe6d479a34e8b9ec7dfcbb6b
#    Fixed infinite re-issuance loop when issuer returns an already expired certificate
# Functions read (parent commit):
# Choices made (rule 12: where each bound and each wait comes from):
# ---------------------------------------------------------------------------
src = {}       # name -> Source(...)
snk = {}       # name -> Sink(...)  (Sink3 in v0.3 forms)
cells = {}     # name -> Cell(frozenset({...}))
CASES.append(dict(
    id="B-7-86", study="study7", order=86,
    before=None,      # P("B-7-86", src, snk, cells, [ ...statements... ])
    after=None,       # or None, with after_status explaining why it is not expressible
    after_status="",
    before_v03=None,  # same program as `before` unless rule 10 applies
    after_v03=None,
    faulty=None,      # ("main", op, key)
    use=None,         # ("main", op, key)
    notes="",
))
