# Reasoned Freshness

**Website:** [Cachelore](https://keerthikumarsampathkumar.github.io/cachelore/): research and findings across Keyed Values, Reasoned Absence and Reasoned Freshness.

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25330422.svg)](https://doi.org/10.5281/zenodo.25330422)

**Values that carry how old they are and where they came from, and a checker that makes code
handle stale data.**

Programs use readings, cached responses, tokens and replica rows as if they were current.
Reasoned Freshness gives every outside value its observations (time, clock, origin, version).
A checker refuses any program that could hand a value to an action that needs fresh data
without first proving, with `check`, that it is young enough, and handling every way the check
can fail:

```
check reading <= 50 ms {
  fresh      -> steer(reading)          # proof covers 50 ms of age
  Expired    -> hold_position()
  Unknown    -> hold_position()         # source sometimes sends no timestamp
}
```

Unlike a null check, a freshness proof decays: after a slow call, an `await` or another loop
iteration it may no longer hold, and the checker knows that.

> **What 73 real bugs showed** (five studies, four of them pre-registered; Kubernetes, Kafka, Istio, Vitess and
> others): almost every stale-data bug used an outside value with no check at all, and almost every
> fix re-reads it or compares a version. The decaying-proof rule above was never needed there, and
> a simple baseline did about as well as the checkers (but see study 6 below). Summary:
> [the six patterns, with links to the fixes](https://dev.to/keerthikumarsampathkumar/i-studied-73-real-stale-data-bugs-in-kubernetes-kafka-istio-and-others-heres-what-they-have-in-kj6);
> details: [study 5 results](evaluation/study5/RESULTS.md).
>
> **Help wanted:** an independent conversion of up to 20 cases by someone who has not seen the results
> (Go, Java, TypeScript or Python; about 2 to 4 hours for 5). See [the instructions](evaluation/blind/INSTRUCTIONS.md)
> and the [help-wanted issues](https://github.com/KeerthikumarSampathkumar/reasoned-freshness/issues?q=is%3Aissue+is%3Aopen+label%3A%22help+wanted%22).

> **Study 6 (28 December 2026), a pre-registered falsification attempt** in TTL caches,
> credentials and tokens: the time rule **was** needed — by the registered rule T-M1 = 5 of 23, which
> falsifies the earlier "never needed"; read conservatively, 2 to 4 distinct bugs (credentials
> expiring in flight, a reload outliving its entry). For the first time the checker caught buggy
> versions the simple baseline missed (23 vs 14). [Results](evaluation/study6/RESULTS.md).
>
> **Study 7 (31 December 2026)**, pre-registered, in credential code (cloud SDK credential providers,
> SPIFFE, External Secrets, cert-manager): the time rule was needed again, by 2 of 8 bugs ("rare"
> by the registered rule), both a credential checked and then used after a network call; the
> baseline missed 4 of 8 buggy versions. [Results](evaluation/study7/RESULTS.md).
>
> **Study 8 (31 December 2026)**, a pre-registered feasibility *reading* study, not a checker test:
> do open-source flight and robotics programs check how old a value is before they act on it?
> 41 decision points sampled mechanically from PX4, ArduPilot, NASA cFS, F Prime, Apollo and
> Betaflight: 17 check the value's age against a stated bound (only 2 say why that bound), 18
> cannot be stale by construction, 1 is unchecked and 5 could not be decided. The unchecked one (a
> gimbal laser distance still reported valid after the laser
> stops, in ArduPilot) was reproduced in ArduPilot's simulator and reported
> ([issue #35974](https://github.com/ArduPilot/ardupilot/issues/35974)); at the pinned commit only
> a log uses the value. [Results](evaluation/study8/RESULTS.md).
>
> **Parked since 25 December 2026** (not abandoned): see [docs/PARKED.md](docs/PARKED.md).

> **Status: research prototype.** A model-language checker with a simulator, its test results,
> a real-bug study, and a small run-time library for Python. Part of a family with
> [Reasoned Absence](https://doi.org/10.5281/zenodo.25045018) and [Keyed Values](https://doi.org/10.5281/zenodo.25232783).

## Read first

- [Concept note](docs/CONCEPT_NOTE.md): prior work, design, results, limitations
- [Results](RESULTS.md): all figures
- [Real-bug study](evaluation/real-bugs/RESULTS.md): 18 fixed bugs from 10 projects
- [Kubernetes controller study](evaluation/kubernetes/RESULTS.md): 11 pre-registered bugs from
  Sieve's list; a negative result for v0.1 (new in 0.1.1)
- [Study 3](evaluation/study3/RESULTS.md): pre-registered; 194 candidates screened, 3 retry bugs
  scored; the time rule is still untested and v0.2 found no fresh bug to test on
- [Study 4](evaluation/study4/RESULTS.md): pre-registered; 600 commits from 8 projects screened,
  18 bugs scored; the time rule still changed no verdict, v0.2 had 4 real tests and accepted 1
  fix, and three precision limits of the checkers were found (new in 0.2.1)
- [Study 5](evaluation/study5/RESULTS.md): pre-registered; 600 commits from Kubernetes, Kafka and
  six new projects screened, 23 bugs scored; v0.3's new rules changed no verdict, and the time rule
  had its first fair test (8 cases) and changed none (new in 0.3.0)
- [Study 6](evaluation/study6/RESULTS.md): pre-registered falsification attempt in TTL caches,
  credentials and tokens (6 projects and GitHub advisories); 23 bugs scored; the time rule was
  needed (5 by the registered rule, 2 to 4 distinct bugs read conservatively) and the baseline
  missed 9 buggy versions the checkers caught (new in 0.4.0)
- [Study 7](evaluation/study7/RESULTS.md): pre-registered, in credential code (AWS, Azure and
  Google SDK credential code, go-spiffe, External Secrets, cert-manager); 126 commits screened, 8
  bugs scored; the time rule was needed by 2 (rare by the registered rule) and the baseline missed
  4 buggy versions (new in 0.5.0)
- [Study 8](evaluation/study8/RESULTS.md): pre-registered feasibility reading study in PX4,
  ArduPilot, NASA cFS, F Prime, Apollo and Betaflight; 41 decision points read, 1 unchecked stale
  value found, reproduced in simulation and reported to ArduPilot (new in 0.6.0)

## Results at a glance

| Test | Result |
| --- | --- |
| 24 example programs × 300 simulated runs | All verdicts as expected; 0 violations in accepted programs |
| 50,000 random programs | 0 stale uses in 351,220 runs of accepted programs |
| Four planted checker bugs | All four found by the randomised test |
| 18 real stale-data bugs (google-auth, botocore, cachecontrol, requests-cache, aiohttp, SWR, TanStack Query, PX4, ArduPilot, Home Assistant) | 16 caught, 1 for an unrelated reason, 1 missed; all 18 fixes accepted. Existing type checkers: 0 |
| 11 Kubernetes controller bugs (Sieve, OSDI 2022), pre-registered | Time rule needed: **0**. All 11 flagged by the discipline; **0 of 11 project fixes accepted** (7 rejected, 4 not expressible in v0.1) |
| Study 3, pre-registered: 194 candidates from a retry-bug list and the Acto and OAT operator-bug lists | 3 retry bugs qualify (HIVE-20349, KAFKA-8341, SPARK-27515): all caught, time rule needed **0**; 1 fix accepted, 2 not expressible. No operator bug qualifies, so v0.2 is untested on fresh bugs |
| Study 4, pre-registered: 600 commits matching symptom words in 8 projects (Kubernetes, controller-runtime, etcd, Consul, Nomad, Vault, ZooKeeper, Kafka) | 18 bugs scored (3 check-then-wait, 15 identity/version): all 18 caught by v0.1, v0.2 and the naive baseline; time rule needed **0**; fixes accepted: 9 of 18 by each checker, none of the 3 part-T fixes; v0.2's own constructs applied to 4 part-V cases and accepted 1 fix |
| Study 5, pre-registered: 205 unscreened study-4 matches plus 395 from Argo CD, Istio, Temporal, Pulsar, HBase, Vitess | 23 bugs scored (8 check-then-wait, 15 identity/version): all 23 caught by v0.1, v0.2, v0.3 and the baseline; time rule needed **0 of 8** (a negative result); fixes accepted 8 of 20 expressible by v0.1, 7 by v0.2 and v0.3; **v0.3 changed no verdict**; 3 conversion errors found after the freeze and reported |
| Study 6, pre-registered: 400 commits from CoreDNS, Caffeine, CockroachDB, Envoy, grpc-go, Cassandra and 124 expiry advisories | 23 bugs scored: time rule needed **5** by the registered rule (**falsifies** "never needed"; 2 to 4 distinct bugs read conservatively); all 23 caught by v0.1 and v0.3, **baseline 14**; fixes accepted 20 (v0.1), 21 (v0.3, first verdict changed by a v0.3 rule) |
| Study 7, pre-registered: 126 commits from the credential code of the AWS, Azure and Google SDKs, go-spiffe, External Secrets, cert-manager | 8 bugs scored: time rule needed **2** (rare by the registered rule; both credentials checked and then used after a network call); all 8 caught by v0.1 and v0.3, **baseline 4**; fixes accepted 4 of 6 expressible |
| Study 8, pre-registered reading study: 144 lines sampled from PX4, ArduPilot, NASA cFS, F Prime, Apollo, Betaflight (no checker used) | 41 decision points: **17** age checked against a stated bound (2 with a reason for the bound), **18** not stale by construction, **1** unchecked (reproduced in ArduPilot's simulator, logged value only; [issue #35974](https://github.com/ArduPilot/ardupilot/issues/35974)), **5** undecided |

What the real-bug numbers do and do not show is spelled out in the
[study](evaluation/real-bugs/RESULTS.md#headline): the catches come from the discipline
(every use of outside data needs a `check`), and none of them depended on the time rule.

The [Kubernetes study](evaluation/kubernetes/RESULTS.md), registered before its bug list was
opened, found that all 11 usable bugs were staleness by *version* (a controller acting on an
older copy of an object), not by elapsed time. The time rule again changed no verdict, and v0.1
could accept none of the projects' fixes, which bind actions to an object's identity or version
rather than its age. These findings shape version 0.2 (see the concept note).

[Study 3](evaluation/study3/RESULTS.md), also registered before its lists were opened, looked
for bugs where code checks, waits, then acts: the one shape the time rule exists for. Of 194
screened candidates, none was a staleness bug of that shape (it would have qualified). Its 3 qualifying bugs use old data with no check at all, so the
time rule again changed no verdict (32 real bugs in all), and with fewer than 5 cases the
registered reading is "still untested", not "refuted". Two of the three fixes act on the old
value, let the server reject it, then refresh and retry, a pattern neither version can express.

## Version 0.2 (experimental, released in 0.2.0)

Version 0.2 adds requirements about an object's *identity* and *version*, not only its age:
stable facts, links between objects, conditional writes as proofs, version witnesses and
quantities that only grow. Its rules were registered before any code was written
([design](docs/DESIGN-v0.2.md), [formal core](docs/FORMAL-v0.2.md)), and its first fair test,
[study 3](evaluation/study3/METHOD.md), was registered before its bug lists were opened.

The v0.2 checker (`rf/checker2.py`) and simulator (`rf/runtime2.py`) are new files; the v0.1
files are unchanged and still frozen. Current test results (figures in `results/`):

- 24 v0.2 example programs: all verdicts as expected, 0 violations in accepted programs;
  almost every rejected one shows a concrete failure in the simulator.
- Random programs with objects: 0 violations in runs of accepted programs; each of eight planted
  checker bugs (W1–W8) and each of three broken assumptions (A3, A5, A7) is found.
- Same verdicts as v0.1 for every v0.1 program tested (78 named, 20,000 random), and identical
  simulator runs. Error messages differ only where values come back from storage, which now
  name their clocks (proposal P4).

Re-scoring the 11 study-2 Kubernetes cases under v0.2 (design data, not evidence;
[results](evaluation/kubernetes-v02/RESULTS.md)): all 11 buggy versions flagged; of the project
fixes, 1 accepted, 1 accepted under the snapshot assumption, 9 rejected, and every rejected fix
also fails in the simulated model. Of the 11 registered predictions, 9 held; both misses were
stricter than predicted. The v0.2 checker is now frozen
(`evaluation/study3/FROZEN_CHECKER_V02.sha256`) for study 3.

Study 3 found no qualifying identity or version bug in either registered operator-bug list (124
distinct bugs). [Study 4](evaluation/study4/RESULTS.md) searched commit histories instead and
found 15. Only 4 of them could use v0.2's constructs (its registered rules fit Kubernetes);
v0.2 accepted 1 of those 4 fixes, on a conversion choice that favours it. Study 4 also found three
precision limits: v0.1 rejects a correctly guarded check-sleep-use loop (the very pattern the time
rule targets), and v0.2 loses track of an object that may hold one of two observations, and is
strict when a delete relies on a value that is not an object observation.

Building the checker led to four recorded amendments to the registered rules
([design, section 11](docs/DESIGN-v0.2.md#11-changes-after-registration)), all made before
study 3 opens any bug.

## Version 0.3 (experimental, 0.3.0)

Designed from study 4's findings and registered before any code
([design](docs/DESIGN-v0.3.md), [formal changes](docs/FORMAL-v0.3.md)). It removes the three
precision limits study 4 found (loops, merged observations, decisions from fresh non-object values),
adds `sink_try` / `act_try` for receivers that refuse stale requests and say so, and create-only
writes. In the model it is sound on 50,000 random programs, catches five planted checker bugs and
a broken receiver assumption, and accepts everything v0.2 accepts. On design data, 8 of 10
predictions held; one failure revealed a fourth limit (a stale decision that only filters an
attempt) ([results](evaluation/v03-design-data/RESULTS.md)). **On 23 fresh bugs (study 5) it
changed no verdict**: only 2 of them used anything its new rules apply to, and it accepted the same
fixes as v0.2, with no violating simulator run on any of them
([study 5](evaluation/study5/RESULTS.md)).

## Repository layout

| Path | Contents |
| --- | --- |
| `rf/ir.py` | Model language: sources, sinks, cells, statements, staleness reasons |
| `rf/checker.py` | The checker: forward dataflow over age bounds |
| `rf/runtime.py` | Simulator with a seeded environment and a test oracle |
| `rf/lib.py` | Run-time library for ordinary Python (written after the real-bug study) |
| `examples/corpus.py` | 24 example programs |
| `tests/` | Corpus run, randomised soundness test, library tests |
| `results/` | JSON output of the last runs |
| `evaluation/real-bugs/` | Method, cases, scoring script, results, per-case review |
| `evaluation/kubernetes/` | Pre-registered second study: method, screening of all 46 Sieve bugs, frozen cases, results |
| `rf/ir2.py`, `rf/checker2.py`, `rf/runtime2.py` | v0.2 (in progress): objects, actions, checker, simulator with ground truth |
| `examples/corpus2.py` | 24 v0.2 example programs |
| `evaluation/kubernetes-v02/` | Study-2 cases re-scored under v0.2 (design data, not evidence) |
| `evaluation/study3/` | Pre-registered third study: method, sources, screening of 194 candidates, frozen cases, results |
| `evaluation/v03-design-data/` | v0.3 predictions on design data (studies 1–4), with re-conversions marked |
| `evaluation/study4/` | Pre-registered fourth study: method, sources, screening of 600 commits, frozen cases, results, sensitivity variants |
| `CHANGELOG.md` | What changed in each version |
| `docs/CONCEPT_NOTE.md` | Concept note |
| `docs/DESIGN-v0.2.md`, `docs/FORMAL-v0.2.md` | v0.2 rules (registered) and formal core, with amendments |

## Running the tests

Python 3.10 or later, no other packages.

```
python3 tests/run_corpus.py
python3 tests/fuzz_soundness.py 50000
python3 tests/fuzz_soundness.py 50000 --weakened
python3 tests/fuzz_soundness.py 20000 --contract-breach
python3 tests/test_lib.py
python3 evaluation/real-bugs/evaluate.py
python3 evaluation/kubernetes/evaluate.py
```

`--weakened` plants four bugs in the checker or library to confirm the randomised test can
find violations. `--contract-breach` breaks the declared clock skew on purpose.

Version 0.2 (in progress):

```
python3 tests/run_corpus2.py
python3 tests/fuzz_soundness2.py 50000
python3 tests/fuzz_soundness2.py 20000 --weakened
python3 tests/fuzz_soundness2.py 20000 --contract-breach
python3 tests/test_conservative.py 5000
python3 evaluation/kubernetes-v02/evaluate.py
sha256sum -c evaluation/study3/FROZEN_CHECKER_V02.sha256
python3 evaluation/study3/evaluate.py
```

## Feedback wanted

1. Prior work that overlaps and is not cited.
2. Real stale-data bugs, especially a correct check followed by a slow step.
3. Problems with the soundness argument.

## Related projects

Three projects by the same author apply one method (a value carries the context it would
otherwise hide, and a checker makes code handle it) to three questions:

| Project | Question | Link |
| --- | --- | --- |
| Reasoned Absence | *Why* is this value missing? | https://github.com/KeerthikumarSampathkumar/reasoned-absence ([DOI](https://doi.org/10.5281/zenodo.25045018)) |
| Keyed Values | *What* does this cached value depend on? | https://github.com/KeerthikumarSampathkumar/keyed-values ([DOI](https://doi.org/10.5281/zenodo.25232783)) |
| Reasoned Freshness | *How old* is this value? | this repository |

## Citing

Sampathkumar, K. (2026). *Reasoned Freshness: values that carry their age and origin*
(Version 0.6.0). Zenodo. https://doi.org/10.5281/zenodo.25330422

That DOI covers all versions. To cite one exact version, use its own DOI:
0.1.0 https://doi.org/10.5281/zenodo.25330423, 0.1.1
https://doi.org/10.5281/zenodo.25369931, 0.2.0 https://doi.org/10.5281/zenodo.25490572,
0.2.1 https://doi.org/10.5281/zenodo.25522317, 0.3.0 https://doi.org/10.5281/zenodo.25527446,
0.4.0 https://doi.org/10.5281/zenodo.25720717,
0.5.0 https://doi.org/10.5281/zenodo.25831333,
0.6.0 https://doi.org/10.5281/zenodo.25841532.

See also [CITATION.cff](CITATION.cff), or use the "Cite this repository" button on GitHub.

## License

Code: [Apache License 2.0](LICENSE). Documentation: CC BY 4.0.

Author: Keerthikumar Sampathkumar, Independent Researcher, Chengalpattu, India
([ORCID 0009-0005-5615-015X](https://orcid.org/0009-0005-5615-015X)).
Developed with the assistance of Claude (Anthropic), directed and reviewed by the author; see
the concept note's acknowledgements.
