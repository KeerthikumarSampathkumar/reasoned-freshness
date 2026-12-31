# Cases for independent conversion

Drawn at random, before any conversion, with recorded seeds (study 4: `random.Random(20261221)`;
study 5: `random.Random(20261222)`; see each study's `candidates.csv`, column `blind_sample`).
Please do them in this order. Study-4 cases need v0.1 and v0.2 forms; study-5 cases also need a
v0.3 form. Cases 11 to 17 (study 6) were added on 29 December 2026; see the section at the end.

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

## Study 6 cases (added 29 December 2026)

Study 6 looked at time-limited values (TTL caches, credentials, tokens). Its cases need a v0.1 form
and a v0.3 form (the v0.2 form is the v0.1 program); follow rule 12 in INSTRUCTIONS.md.

**Cases 11 and 12 were chosen by hand after study 6 was scored, not drawn at random.** Why is
written in `evaluation/study6/BLIND_ADDENDUM.md`; please read it only after sending your file.
Cases 13 to 17 are study 6's registered random sample (`random.Random(20261228)`, drawn before any
conversion; `evaluation/study6/candidates.csv`, column `blind_sample`).

If you do study 6 cases, please start with 11 and 12.

| # | Study | Case | Project | Fix commit | Commit subject or advisory |
|---|---|---|---|---|---|
| 11 | 6 | A#137 | ben-manes/caffeine | [5603fd1f8a](https://github.com/ben-manes/caffeine/commit/5603fd1f8a14576d3b94174c31f00deca83b4553) | drop a reload whose entry expires during the load |
| 12 | 6 | A#148 | cockroachdb/cockroach | [0e5a2c2901](https://github.com/cockroachdb/cockroach/commit/0e5a2c290159bf04681cf053ef6d7aae9089b74e) | cloud/amazon: pre-refresh AWS credentials to avoid in-flight expiry |
| 13 | 6 | A#70 | coredns/coredns | [c0adbae99b](https://github.com/coredns/coredns/commit/c0adbae99b704ca1d6b9e56165203299eca22e70) | plugin/cache: preserve monotonic time for TTL expiry (#8346) |
| 14 | 6 | B#12 | nearform/fast-jwt | [fc1ddbbe5c](https://github.com/nearform/fast-jwt/commit/fc1ddbbe5ce38066ba2cea0b0ce0233932757167) | GHSA-x937-hj6v-793p: Verifier cache accepts expired JWTs without iat |
| 15 | 6 | B#15 | zitadel/zitadel | [4925fab849](https://github.com/zitadel/zitadel/commit/4925fab849d39a88674485d937b79e54318b48a8) | GHSA-v77h-2w3m-94hx: Missing token expiration (`exp`) validation in JWT IdP provider |
| 16 | 6 | B#89 | goauthentik/authentik | [6672e6aaa4](https://github.com/goauthentik/authentik/commit/6672e6aaa41e0f2c9bfb1e4d8b51cf114969e830) | GHSA-ch7q-53v8-73pc: invitation expiry is delayed by at least 5 minutes |
| 17 | 6 | B#103 | auth0/nextjs-auth0 | [a4f061aed0](https://github.com/auth0/nextjs-auth0/commit/a4f061aed02ffa132feca8adfbd11704df17e1c3) | GHSA-pjr6-jx7r-j4r6: SDK v4 missing session invalidation |

For the advisory cases (14 to 17), read the advisory on github.com/advisories as well as the fix
commit.

## Study 7 cases (added 31 December 2026)

Study 7 looked at code that obtains, caches and renews credentials. These three are its registered
random sample (`random.Random(20261231)`, drawn before any conversion;
`evaluation/study7/candidates.csv`, column `blind_sample`). Each needs a v0.1 form and a v0.3 form
(the v0.2 form is the v0.1 program); rule 12 in INSTRUCTIONS.md applies.

| # | Study | Case | Project | Fix commit | Commit subject |
|---|---|---|---|---|---|
| 18 | 7 | #32 | spiffe/go-spiffe | [572d1631a8](https://github.com/spiffe/go-spiffe/commit/572d1631a833) | Upgrade Golang 1.26 (#447); the case is the "Resumed sessions" part (peer verification on TLS session resumption) |
| 19 | 7 | #83 | external-secrets/external-secrets | [2053df7b7c](https://github.com/external-secrets/external-secrets/commit/2053df7b7c40) | fix(vault): Treat tokens expiring in <60s as expired (#3637) |
| 20 | 7 | #86 | cert-manager/cert-manager | [ba49235415](https://github.com/cert-manager/cert-manager/commit/ba4923541555) | Fixed infinite re-issuance loop when issuer returns an already expired certificate |
