# Study 6: screening (phase 1b), notes and counts

28 December 2026, after `SOURCES.md`, `matches.csv` and `build_matches.py` were committed (commit
`41910d5`, 19:51 IST). Every screened match is in `candidates.csv` with its decision, a provisional
Q2 label (fix class, check pattern) for qualifying cases, the reason and what was read. The rules
are METHOD section 5.1. The script that writes `candidates.csv` (and checks the caps and draws the
blind sample) was run on decisions written by hand.

## Counts

**Part A (commit histories), 400 screened (the cap):**

| Project | Screened | Qualify (used) | Qualify, over cap | Not decided (cap) | Rejected | Duplicate |
|---|---|---|---|---|---|---|
| A1 CoreDNS | 80 | 3 | 0 | 1 | 76 | 0 |
| A2 Caffeine | 76 | 3 | 2 | 1 | 70 | 0 |
| A3 CockroachDB | 70 | 2 | 0 | 0 | 68 | 0 |
| A4 Envoy | 70 | 1 | 0 | 0 | 69 | 0 |
| A5 grpc-go | 34 | 0 | 0 | 0 | 34 | 0 |
| A6 Cassandra | 70 | 2 | 0 | 0 | 67 | 1 |
| **All** | **400** | **11** | **2** | **2** | **384** | **1** |

Part A did not reach its stop at 12 qualifying cases, so all 400 were screened.

**Part B (security advisories):** 124 screened, **12 qualify**, reached at advisory **#124**, so
part B stopped there (METHOD section 4); the remaining 48 are recorded as "not screened". Of the
124: 106 rejected, 5 without a readable fix, 1 duplicate (B#38 has the same fix commits as B#15).

**Used: 23 cases** (11 + 12), within the cap of 24. Yield: 23 of 524 screened (4.4%).

**Blind sample:** 5 of the 23, drawn with `random.Random(20261228).sample` from the sorted list
before any conversion: **A#70, B#12, B#15, B#89, B#103** (column `blind_sample`).

## The 23 cases, with provisional Q2 labels

Labels are provisional: METHOD section 5.2 has them written into `cases.py`, before any checker runs,
after reading each case's code in full.

| Case | Project / package | What went wrong | Fix class | Check pattern |
|---|---|---|---|---|
| A#4 | CoreDNS | expired entry served during an in-flight refresh in verify mode | E2 | OT |
| A#10 | CoreDNS | zone past its SOA expire still transferred | E1 | NC |
| A#70 | CoreDNS | wall-clock ageing served entries past TTL after a clock step | E3 | OT |
| A#135 | Caffeine | clock sampled before a deadline load; an ended entry was revived | E1 | CW |
| A#137 | Caffeine | entry expired while its reload ran; the reload still committed | E1 | CW |
| A#245 | Caffeine | value served past the shorter vendor lifetime | E1 | OT |
| A#148 | CockroachDB | credentials valid at signing expired in flight | E1 | CW |
| A#149 | CockroachDB | requests rejected as expired were not retried | E2 | CW |
| A#370 | Envoy | response served past s-maxage when max-stale allowed | E2 | OT |
| A#179 | Cassandra | hint age measured from submission, not creation | E1 | OT |
| A#380 | Cassandra | Paxos acted on a commit already expired on other replicas | E1 | NC |
| B#2 | @opena2a/aim-sdk | delegation expiry never checked | E1 | NC |
| B#12 | fast-jwt | verification cached past the token's exp | E1 | CW |
| B#15 | zitadel | tokens without exp/iat accepted | E1 | NC |
| B#17 | sigstore-go | signature time not checked against key validity | E1 | NC |
| B#25 | camel-keycloak | IS_ACTIVE (exp, nbf) check missing | E1 | NC |
| B#89 | authentik | expired invitations accepted until clean-up | E1 | NC |
| B#95 | infrahub | expired API tokens accepted | E1 | NC |
| B#100 | coder | API key accepted past the linked OIDC expiry | E1 | OT |
| B#103 | nextjs-auth0 | session token created without expiry | E1 | NC |
| B#114 | @fastify/session | expiry recomputed on restore, expired sessions accepted | E1 | OT |
| B#117 | zcap | expiry of a depth-2 chain not checked | E1 | NC |
| B#124 | node-saml | logout request timestamps not checked | E1 | NC |

Provisional totals: **E1 19, E2 3, E3 1; NC 11, CW 5, OT 7.** So far this differs from studies 1
to 5 in one respect: most of these fixes do need elapsed time (E1), because expiry is what the value
means. Whether the **time rule** (decay of a check after a wait) is needed is a different question,
and it is answered only by scoring: the 5 CW cases are where it can matter.

## What the caps did (stated plainly)

- **A2 (Caffeine) reached its cap at #245.** The two over-cap cases include **#302**, the clearest
  check-then-wait case in part A: a clock stamp taken before waiting for a lock was used after the
  wait, so an entry that expired during the wait passed the expiry check. It is recorded as
  "qualifies, over cap" and is not converted or scored, as registered. Had the cap not applied, the
  CW count would be 6.
- **Part B stopped at #124.** The 48 older advisories (mostly session revocation, a few expiry
  checks such as Vault token leases and Keystone token expiry) were not screened.

## How the rules were applied

1. **Revocation is not expiry.** Most advisories under CWE-613 are about sessions or tokens that
   stay valid after a logout, a password change, a deletion or a permission change. Their validity
   ends by a change of state, not by elapsed time, so they fail condition 2 (reason "Staleness by
   change, revocation, identity or version"). This removed most of part B; it was expected
   (SOURCES.md, "Observations").
2. **Wrong time values (E3) were rejected unless conditions 1 to 4 also held**, as METHOD names:
   A#1, A#48, A#55, A#343, B#13, B#21, B#32. **A#70 was kept**: the wrong clock made the cache serve
   entries past their TTL, which meets conditions 1 to 4.
3. **Boundary-only fixes** (A#99: `<` versus `<=` at the expiry instant) were rejected under
   condition 4: before and after would be the same model program.
4. **Clean-up, notification or accounting of expired entries** with no expired value used was
   rejected (A#20, A#116, A#117, A#213, A#277, A#284, A#334, A#339).
5. **Derived structures not updated on expiry** (A#332 materialized views, A#383 indexes) were
   rejected under condition 4 (the maintenance spans compaction and write paths). These are
   borderline; both are in Cassandra, which has 2 cases.
6. **Fix not readable:** five advisories link no fix commit or pull request (B#46, B#50, B#51,
   B#85, B#108). They are recorded, not converted, as METHOD requires.
7. **A commit that fixes several things** counts if one of them is a qualifying case (study 4 point
   5): B#95 (expired and deleted tokens; the expiry part is the case).

## How matches were read (and one shortfall)

- **Part A:** for every one of the 400 matches, the commit message was read up to 600 characters.
  **223 messages are longer than that.** Their remainders were not all read line by line; instead
  each remainder was searched for the time words of the search expression and read around every
  hit. METHOD asks for every code-changing message to be read in full, so this is a shortfall,
  stated here; no decision changed after the remainders were checked. Diffs were read for every
  match whose message described or could describe a qualifying case (11 in part A; the others were decided from the message).
- **Part B:** each advisory's summary and the first 350 characters of its details were read; for
  every possible case, the linked fix commit (message and diff) was read from GitHub. One linked
  page of commits (Vault, B#145) was not reached because part B had already stopped.
- Bugs used in studies 1 to 5 were checked: none of the 23 is among them.

## Acknowledgements

Screening was done with the help of Claude (Anthropic), an AI assistant, under the author's
direction. The author directs the work and reviews the results.
