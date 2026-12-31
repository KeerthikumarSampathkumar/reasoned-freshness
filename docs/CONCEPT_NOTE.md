# Reasoned Freshness: Concept Note

Keerthikumar Sampathkumar, Independent Researcher, Chengalpattu, India
(ORCID 0009-0005-5615-015X). Version 0.3.0, 22 December 2026 (first version 0.1, 14 December
2026). Companion to
[Reasoned Absence](https://doi.org/10.5281/zenodo.25045018).

## Abstract

Programs routinely use values that were true at some earlier moment somewhere else: a sensor
reading, a cached HTTP response, a token, a replica's row, a cookie. Nothing in mainstream type
systems records how old such a value is, on which clock that age was measured, or where it came
from, so stale data is used as if it were current. Reasoned Freshness gives every outside value
its observations (time, clock, origin, version) and a checker that refuses any program that
could pass a value to an action needing fresh data without first proving, with `check`, that it
is young enough, and handling every way the check can fail. Unlike absence, freshness decays:
a proof made before a slow call, an await or a loop iteration may not cover the use after it, so
the checker treats elapsed time as an effect that ages every proof. A model-language prototype
was tested on 24 example programs and 50,000 random programs (0 stale uses in 351,220 runs of
accepted programs; four planted checker bugs all detected), and on 18 real, already-fixed
stale-data bugs from 10 projects, where code written in the discipline could not contain 16 of
them. The study also shows the limits: the catches come from the discipline (every use needs a
check), not from finding the specific mistake in existing code, and no real bug in the sample
exercised the new time rule. A second, pre-registered study on 11 Kubernetes controller bugs
(version 0.1.1) confirmed both limits and added a third: every bug was staleness by version,
not by elapsed time, the time rule again changed no verdict, and v0.1 could accept none of the
projects' fixes, which tie an action to an object's identity or version rather than its age.
Version 0.2.0 adds an experimental checker for identity and version requirements and a third,
pre-registered study: of 194 screened candidates, 3 retry bugs qualified, all caught without the
time rule, and no operator bug qualified, so the new checker is not yet tested on fresh bugs.
Version 0.2.1 adds a fourth pre-registered study: 600 commits matching symptom words in eight
projects were screened and 18 bugs scored. All were caught, again without the time rule; v0.2's
own constructs applied to only 4 of them and accepted 1 fix; and three precision limits of the
checkers were found, one of which rejects the correct form of the check-then-wait pattern.
Version 0.3.0 adds an experimental third checker, designed to remove those limits and to accept
fixes that let a receiver refuse a stale request, and a fifth pre-registered study on 23 fresh
bugs from eight projects (six of them new). Every buggy version was caught again, the time rule
had its first fair test (8 check-then-wait cases) and changed no verdict, and v0.3's new rules
changed no verdict either: real fixes are almost all re-reads or added version tests, which the
earlier checkers already handle. Version 0.4.0 adds a sixth pre-registered study, an attempt to
falsify that negative result in the setting most favourable to the time rule (TTL caches,
credentials, tokens). It succeeded: the rule was needed in 5 of 23 cases by the registered rule
(2 to 4 distinct bugs read conservatively), and for the first time a simple baseline missed buggy
versions the checkers caught (14 of 23 flagged, against 23). Version 0.5.0 adds a seventh
pre-registered study, in code that obtains, caches and renews credentials (the credential code of
the AWS, Azure and Google Go SDKs, go-spiffe, External Secrets, cert-manager): the rule was needed
by 2 of 8 bugs, "rare" by the registered rule, both a credential checked as valid and then used
after a network call; the baseline flagged 4 of 8 buggy versions. Version 0.6.0 adds an eighth
pre-registered study of a different kind, a feasibility reading study without the checker: in a
mechanical sample from PX4, ArduPilot, NASA cFS, F Prime, Apollo and Betaflight, 17 of 41 decision
points check the value's age against a stated bound (2 say why that bound), 18 cannot be stale by
construction, 1 is unchecked and 5 could not be decided. The unchecked one, a gimbal laser distance
still reported valid after the laser stops, was reproduced in ArduPilot's simulator and reported to
ArduPilot; at the pinned commit only a log uses it.

## The problem

Staleness bugs have a small number of shapes. In the 18 real bugs studied here:

- **Never checked or checked in the wrong place** (CC1, AP2, PX1): the value is used without
  any test of its age, or the test sits on a path that stops running when data stops arriving.
- **The proof was stored** (BC1, HA1, PX1): a value judged fresh once is kept in a field or
  cache and used later as if the judgment still held.
- **Wrong clock** (GA1, GA2, RC1, AIO1): an age computed from two times on different clocks
  (local time and UTC, epoch seconds and a monotonic loop clock).
- **Unknown age treated as fresh** (GA3, RC2): a missing or unparseable timestamp becomes
  "never expires" or a crash.
- **Superseded** (TQ1, TQ2, AP1, HA2): a newer version exists, or a derived value outlived the
  input it came from.

In every case the fix added or moved a test that a type checker could have demanded.

## Prior work: is this already solved?

Short answer: **the pieces exist in separate communities; I did not find a general,
language-level discipline that combines them.** The closest work:

| Work | What it does | What it does not do |
| --- | --- | --- |
| Ocelot (Surbatovich, Jia, Lucia, PLDI 2021) | Freshness and temporal-consistency annotations for intermittent Rust programs; a compiler analysis inserts atomic regions so inputs are used before a power failure can intervene | Freshness is relative to a continuous execution, not a time bound; no clocks, origins or reasons; specific to energy-harvesting devices; enforced by transformation rather than by requiring handlers |
| TICS (Kortbeek et al., ASPLOS 2020), Mayfly (Hester et al., SenSys 2017) | Data bound to the time it was gathered; expiration annotations; the runtime discards expired data across power failures | Run-time mechanisms for intermittent devices; no static checking of general programs |
| IPA consistency types (Holt et al., SoCC 2016); MixT (Milano, Myers, PLDI 2018) | Types separate weakly from strongly consistent values; MixT uses information-flow checking so weak observations cannot influence strong actions | Consistency levels, not ages; no decay with time |
| Currency constraints in SQL (Guo et al., SIGMOD 2004); data currency (Fan, Geerts, Wijsen, PODS 2011) | Per-query freshness bounds over replicas; reasoning about which value is current | Query level, not program-level checking |
| Maximum data age analysis of cause-effect chains (e.g. Feiertag et al. 2009; Dürr et al. 2019; Günzel et al. 2021) | Worst-case data age through chains of periodic tasks in automotive and embedded systems | Architecture-level timing analysis, not per-value checking inside code |
| Lingua Franca deadlines | A reaction may declare a deadline with a handler that runs when it starts too late | Bounds lateness of a reaction, not the age and origin of each value |
| Grove (Sharma et al., SOSP 2023) | Time-bounded invariants for leases in a separation logic: facts that expire | Full verification framework; not a lightweight checker |
| Uncertain\<T\> (Bornholt et al., ASPLOS 2014); RemoteData (Elm) | First-class types that force code to face uncertainty or loading states | No notion of age |
| Age of Information (Yates et al., survey 2021) | Theory of freshness as a metric of status-update systems | Not a programming-language mechanism |
| Libraries (TTL caches, TanStack Query `staleTime`, SWR) | Run-time staleness flags and refresh policies | Nothing forces code to consult them |
| Time-graded modal types (Ahman, Žajdela, FoSSaCS 2023) | Passage of time modelled in a type system; a temporal resource can be used only once enough time has passed since its creation | The mirror image of a freshness bound (a lower bound on age, not an upper one); no origins, clocks or staleness reasons. The closest formal relative; added in 0.1.1 |
| Session guarantees (Terry et al., PDIS 1994); bounded staleness (e.g. Azure Cosmos DB) | Guarantees from the storage system on how far reads may lag writes, in versions or time | Promises made by the database, not checks on how a program uses what it read |

What appears to be new is the combination, for ordinary programs: (1) freshness proofs that
**expire with elapsed time inside the checker**, with time treated as an effect of slow steps;
(2) **exhaustive handling** of staleness reasons with origins, as in Reasoned Absence;
(3) **clock-domain typing** of timestamps with declared skew; (4) staleness flowing into
**decisions** taken under a branch. Each element has a precedent (Ocelot's intervening power
failures and use tracking, Grove's expiring invariants, MixT's information flow, Lingua
Franca's deadline handlers). The search was done with web search on 14 December 2026; full
texts behind paywalls and industrial tools (for example timing tools for AUTOSAR or Simulink)
were not examined, so overlap there is possible. A short follow-up search on 17 December 2026
added the two rows marked above and found nothing that removes the gap.

## The design

**Values.** A value from outside carries observations: the time it was true at its source,
the clock that time is on, the source's name, and a version when the source has versions.
A value computed from others carries all of their observations, so it is as old as its oldest
input. Constants carry none.

**Sources** declare their clock (`mono`, `wall`, `wall@host`), the largest clock error
(`skew_ms`), whether timestamps can be missing, whether newer versions are announced, and how
long one read can take. **Sinks** (actions) declare how old their data may be, or that they
accept any age (for example a display that shows the age). **Cells** (caches, fields) declare
which staleness reasons their contents can have.

**Check.** `check v <= d` compares every observation's recorded time with now, adding the
declared skew, and reports `fresh` or one reason: `Expired`, `Unknown` (no trustworthy
timestamp), `Future` (timestamp ahead of now by more than the skew: the clock assumption is
broken) or `Superseded`. Every reason the value can have must be handled.

**The checker** keeps, for each variable, an upper bound on its current age:

| Step | Effect on age bounds |
| --- | --- |
| read from a source | unknown (infinity) |
| fresh branch of `check v <= d` | v's bound becomes d |
| time passes (read, sink, call, sleep, await: at most t ms) | every bound grows by t; unbounded steps make it infinity |
| derived value | largest bound of its inputs and of the branch conditions it is computed under |
| load from a cell | unknown again: proofs are never stored |
| loop of unknown count | bounds that grow around the loop become infinity |

A sink that needs data at most R ms old is accepted only if its argument's bound, and the bound
of every branch condition it runs under, is at most R. Function parameters and results can
carry contracts (`("fresh", ms)`), checked on both sides. Re-stamping a value with the current
time is refused, and elapsed time may only be computed by subtracting two instants of the same
monotonic clock; everything else goes through `check`, which knows each source's clock and skew.

**Soundness claim.** If the checker accepts a program, then in every run in which reads, sinks
and calls take no longer than declared and every clock is within its declared skew, no sink
receives a value, or runs under a decision, whose true age exceeds its requirement, and every
check outcome has a handler. Computation between time-consuming steps is assumed to take
negligible time; a real implementation would add a per-statement allowance.

## Results: model-language prototype

| Test | Result |
| --- | --- |
| 24 example programs × 300 simulated runs | 24/24 verdicts as expected; 0 violations in accepted programs |
| 50,000 random programs | 17,561 accepted; **0 violating runs in 351,220 runs** of accepted programs (98,499 uses of fresh-requiring sinks) |
| Planted checker bugs (same 50,000 programs) | all four found: proofs never expire 2,942 violating runs; decisions ignored 675; youngest input wins 187; library ignores skew 103 |
| Clock contract broken on purpose (20,000 programs) | 23 violations in 141,480 runs: the skew declaration is a real assumption |
| Run-time Python library | 15/15 unit tests |

## Results: real bugs

Full method and per-case reasoning are in [evaluation/real-bugs](../evaluation/real-bugs/RESULTS.md).
Of 18 fixed bugs from google-auth, botocore, cachecontrol, requests-cache, aiohttp, SWR,
TanStack Query, PX4, ArduPilot and Home Assistant: 16 caught (10 at the line the fix changed,
6 at the stale use), 1 rejected for an unrelated reason, 1 missed; 18/18 fixes, written with
`check`, accepted. The baseline (existing type checkers) is no warning in any case.

## Results: Kubernetes controller study (pre-registered, added in 0.1.1)

Method, screening, frozen cases and full results are in
[evaluation/kubernetes](../evaluation/kubernetes/RESULTS.md). The method was committed before
Sieve's bug list (Sun et al., OSDI 2022) was opened; the 11 converted cases were committed
before the checker ran on any of them. Of 46 bugs, 11 qualified. All 11 are staleness by
version: after a restart, a controller reads from an API server whose cache is behind and acts
at once on an older version of an object. The only check-then-wait bug in the list had no fix
that could be found.

- **Time rule needed: 0 of 11**, as the method predicted.
- **All 11 buggy versions flagged, from the discipline:** any unchecked use of cache data is
  flagged, stale or not.
- **Project fixes: 0 of 11 accepted.** Four use UID preconditions on delete, which v0.1 cannot
  express; six compare identities or versions, which v0.1 can only approximate with a time
  bound, and these approximations were rejected; one relies on a monotone quantity (volumes
  only grow), which v0.1 cannot express either.
- Informer caches carry no observation time, so a v0.1 `check` on cached data can only report
  `Unknown`. The only code v0.1 accepts never acts on cached data.

## Limitations

- **The catches come from the discipline.** The checker refuses any use of outside data
  without `check` and any manual timestamp arithmetic. It would also refuse the projects' fixed
  code in its original manual form. The study shows that code written this way cannot contain
  these bugs, not that the checker finds them in existing code.
- **The time rule is needed by few real bugs.** Study 6 (pre-registered, in TTL caches,
  credentials and tokens) found it needed in 5 of 23 cases by the registered rule; read
  conservatively (one catch on an unchanged path, one relying on a wait added by conversion, two
  fixes to the same code) that is 2 to 4 distinct bugs, in a sample chosen to find them. Study 7
  (pre-registered, in credential code) found it needed by 2 of 8 more, one of them resting on
  Vault's default bounds. Before
  that, removing it changed no verdict in any of the
  first five studies (73 real bugs in all). Study 5 was its first fair test (8 check-then-wait cases,
  at least the 5 the method requires): a negative result. In every one of the 73 bugs the code
  never checked the stale value at all, so a rule about how a proof decays had nothing to act on. The rule is needed for
  soundness (the randomised test shows this), and check-then-await bugs are known in principle
  (for example the AWS outage of October 2025), but the samples contain few with a public fix.
- **The checkers are imprecise on loops and merged observations** (study 4). v0.1 widens the age of
  a value carried round a loop to unbounded, so it rejects a correctly guarded check-sleep-renew
  loop, the very pattern the time rule targets. v0.2 loses track of an object when a variable may
  hold one of two observations of it, and requires a fresh target whenever a delete relies on a
  value that is not an object observation.
- **Staleness by version and identity is not expressible.** Real fixes for stale views bind an
  action to an object's identity (UID) or version, often with a conditional write that the
  server rejects if the object changed. v0.1 has only time bounds and a `Superseded` reason, so
  it accepted none of the 11 Kubernetes fixes. Version 0.2 (experimental, 0.2.0) expresses these.
  On fresh bugs (study 4) its registered rules fit only 4 of 15 identity and version cases, all
  but one from Kubernetes, and it accepted 1 of those 4 fixes.
- **Version 0.3's extensions found almost nothing to do on real fixes** (study 5): only 2 of 23
  cases used anything its new rules apply to, and it changed no verdict. Its known limit L4 (a
  stale value that only decides whether to try) rejected two correct fixes.
- **Refresh on rejection is not expressible in v0.1 or v0.2**; v0.3 can write it when the
  receiver's refusal is documented, but the one study-5 fix of that shape refuses on a field value,
  which v0.3's receiver checks (age, identity) do not cover. Two of the three study-3 fixes and one of the
  study-4 fixes act on the old value, let the server reject it, then look the value up again and
  retry; neither version can write that. Nor can either express a lock or a check the operating
  system makes at the time of use (study 4).
- **Declarations are assumptions.** Skews, read durations and sink requirements are stated by
  the programmer; if they are wrong, the guarantee is void. Several requirements in the study
  are scenario values, marked as such.
- **Out of scope:** refresh obligations (SWR1), data that is wrong at its source (HA3),
  version requirements without a time stand-in, per-value lifetimes such as HTTP max-age,
  clock wrap-around, and computation time between declared steps.
- **The simulator** reproduced the misbehaviour in only 4 of the 18 real-bug models.
- **One author built the checker and converted the bugs.** Independent conversions would
  strengthen the result.

## Relation to Reasoned Absence

An absent value is a value whose observation failed; a value of unknown age is the
`Unknown` staleness reason. The two can share one vocabulary: Reasoned Absence's `Unavailable`
and `Unknown` reasons are natural outcomes of a failed refresh. The main new element is that
freshness, unlike presence, is not stable once checked.

## Next steps

1. Done in 0.2.0 to 0.6.0: versions 0.2 and 0.3 and studies 3 to 8.
2. A write-up of all eight studies. Their main finding is about real stale-state fixes (almost
   all re-reads or added version tests) and about what a checker must do to accept them, more than
   about the checkers themselves; whether the time rule is worth its cost: it was never needed in
   the general samples (studies 1 to 5), and needed by a few bugs where values have a lifetime
   (studies 6 and 7), most of them a credential checked and then used after a network call.
3. A static checker for TypeScript or Python on top of the run-time library, as was done for
   Reasoned Absence.
4. An independent conversion of a sample of cases, by someone who has not seen the verdicts
   (studies 4 and 5 set aside 5 cases each for this).

## Acknowledgements and use of AI tools

The literature search, design, prototype, tests, bug study and this note were produced with
the assistance of Claude (Anthropic), directed and reviewed by the author.

## References

- M. Surbatovich, L. Jia, B. Lucia. Automatically Enforcing Fresh and Consistent Inputs in
  Intermittent Systems. PLDI 2021. https://doi.org/10.1145/3453483.3454081
- V. Kortbeek et al. Time-sensitive Intermittent Computing Meets Legacy Software. ASPLOS 2020.
  https://doi.org/10.1145/3373376.3378476
- J. Hester, K. Storer, J. Sorber. Timely Execution on Intermittently Powered Batteryless
  Sensors. SenSys 2017.
- B. Holt et al. Disciplined Inconsistency with Consistency Types. SoCC 2016.
  https://doi.org/10.1145/2987550.2987559
- M. Milano, A. C. Myers. MixT: A Language for Mixing Consistency in Geodistributed
  Transactions. PLDI 2018.
- H. Guo, P.-Å. Larson, R. Ramakrishnan, J. Goldstein. Relaxed Currency and Consistency: How to
  Say "Good Enough" in SQL. SIGMOD 2004. https://doi.org/10.1145/1007568.1007661
- W. Fan, F. Geerts, J. Wijsen. Determining the Currency of Data. PODS 2011; TODS 37(4), 2012.
  https://doi.org/10.1145/2389241.2389244
- N. Feiertag, K. Richter, J. Nordlander, J. Jonsson. A Compositional Framework for End-to-End
  Path Delay Calculation of Automotive Systems under Different Path Semantics. 2009.
- M. Dürr, G. von der Brüggen, K.-H. Chen, J.-J. Chen. End-to-End Timing Analysis of Sporadic
  Cause-Effect Chains in Distributed Systems. ACM TECS, 2019. https://doi.org/10.1145/3358181
- M. Günzel et al. Timing Analysis of Asynchronized Distributed Cause-Effect Chains. RTAS 2021.
- M. Lohstroh, E. A. Lee et al. Lingua Franca (reactors, deadlines). https://www.lf-lang.org
- U. Sharma, R. Jung, J. Tassarotti, M. F. Kaashoek, N. Zeldovich. Grove: a Separation-Logic
  Library for Verifying Distributed Systems. SOSP 2023. https://arxiv.org/abs/2309.03046
- J. Bornholt, T. Mytkowicz, K. S. McKinley. Uncertain\<T\>: A First-Order Type for Uncertain
  Data. ASPLOS 2014. https://doi.org/10.1145/2541940.2541958
- R. D. Yates et al. Age of Information: An Introduction and Survey. IEEE JSAC, 2021.
- X. Sun et al. Automatic Reliability Testing For Cluster Management Controllers (Sieve).
  OSDI 2022. https://www.usenix.org/conference/osdi22/presentation/sun (source of the second
  study's bugs).
- D. Ahman, M. Žajdela. When Programs Have to Watch Paint Dry. FoSSaCS 2023.
  https://doi.org/10.1007/978-3-031-30829-1_1
- D. B. Terry et al. Session Guarantees for Weakly Consistent Replicated Data. PDIS 1994.
