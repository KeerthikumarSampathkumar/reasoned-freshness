# Cases for independent conversion

Drawn at random, before any conversion, with recorded seeds (study 4: `random.Random(20261221)`;
study 5: `random.Random(20261222)`; see each study's `candidates.csv`, column `blind_sample`).
Please do them in this order. Study-4 cases need v0.1 and v0.2 forms; study-5 cases also need a
v0.3 form.

| # | Study | Case | Project | Fix commit | Commit subject | Part |
|---|---|---|---|---|---|---|
| 1 | 5 | #17 | apache/kafka | [d46781d4db](https://github.com/apache/kafka/commit/d46781d4db3f9330c64a01078b96637f75a02419) | KAFKA-15221; Fix the race between fetch requests from a rebooted follower. (#14053) | V (version or cached state) |
| 2 | 4 | #5 | kubernetes/kubernetes | [1efdf39a5e](https://github.com/kubernetes/kubernetes/commit/1efdf39a5e33af76f8644d6b25adfe151ea17761) | scheduler: check preemption eligibility against the in-memory nomination | V (version or cached state) |
| 3 | 5 | #125 | apache/kafka | [5c0fd36ee5](https://github.com/apache/kafka/commit/5c0fd36ee53052fa8a92dac1266fee3aaf16d7a1) | KAFKA-9823: Remember the sent generation for the coordinator request (#8445) | T (check, wait, act) |
| 4 | 4 | #511 | kubernetes/kubernetes | [66fdbe1058](https://github.com/kubernetes/kubernetes/commit/66fdbe105831e08b588dd01039a7e3130fd2d36f) | fix using stale pod when evict failed and retry (#133461) | T (check, wait, act) |
| 5 | 5 | #239 | apache/pulsar | [2a4d158948](https://github.com/apache/pulsar/commit/2a4d158948cb4bacb0d99be9520a83502427f962) | [fix][broker] Refresh stale partition metadata before rejecting a partition (#27105) | V (version or cached state) |
| 6 | 4 | #76 | apache/kafka | [19b61135aa](https://github.com/apache/kafka/commit/19b61135aa626342c3402daba6c092f4e4b7fa2f) | KAFKA-21649: Do not assign partitions that no longer exist when upgrading a classic group (#24366) | V (version or cached state) |
| 7 | 5 | #356 | apache/pulsar | [075b625993](https://github.com/apache/pulsar/commit/075b625993746a6c2d72343cb969845aed2cd28a) | [fix][proxy] Refresh auth data if ProxyLookupRequests (#20067) | T (check, wait, act) |
| 8 | 4 | #6 | kubernetes/kubernetes | [0323d3cac5](https://github.com/kubernetes/kubernetes/commit/0323d3cac57d40d509328d692ed8d2420ce2674c) | scheduler/noderesources: ignore stale extraNodeAllocatableResources on unbound pods | V (version or cached state) |
| 9 | 5 | #238 | apache/pulsar | [fb8916a266](https://github.com/apache/pulsar/commit/fb8916a266f8ed64203eb2e0241efe0e37307762) | [fix][ml] Read published positions through stale read-only caches (#27223) | V (version or cached state) |
| 10 | 4 | #119 | hashicorp/nomad | [4b91c34078](https://github.com/hashicorp/nomad/commit/4b91c3407825c67312961dd12ab3dd5098e7d04e) | DHV: fix unmet claims handling for terminal allocations (#27613) | V (version or cached state) |

The order alternates between the two studies and between projects, so that the first five already
cover both studies, both parts and three projects.
**Note on case 10 (#119):** that commit fixes two problems; the case is the second one, as
described in the `reason` column of row 119 of `evaluation/study4/candidates.csv`.

**Note on case 4 (#511):** the bug is in `kubectl drain`'s eviction retry; read the retry loop in
the parent commit as well as the lines the fix changes.
