# Real-bug study: results

Date: 14 December 2026. Checker: **Reasoned Freshness 0.1.0**, frozen before the study (hashes
in [FROZEN_CHECKER.sha256](FROZEN_CHECKER.sha256); `evaluate.py` refuses to run if they differ).
Method fixed in advance: [METHOD.md](METHOD.md), with one amendment made before any case was
scored. Per-case reasoning: [review.json](review.json). Raw output: [results.json](results.json).
Re-run with `python3 evaluation/real-bugs/evaluate.py`.

## Headline

On 18 real, already-fixed stale-data bugs from 10 projects (Python, TypeScript, C++), the
checker rejects the buggy logic at the faulty line or at the stale use in **16**, rejects one
for an unrelated reason, and misses one. All **18 fixes, written with `check`, are accepted**.
No existing type checker for these languages has a notion of data age, so the baseline is no
warning in every case.

Three findings matter more than the count:

1. **Most catches come from the discipline, not from detecting the specific mistake.** The
   checker refuses any use of outside data that has not passed `check`, and refuses manual
   arithmetic on timestamps. It would refuse the projects' fixed code too, if left in its
   manual form. What the study shows is that code written in the discipline cannot contain
   16 of these 18 bugs, not that the checker can find them in existing code unaided.
2. **No catch depends on the new time rule.** The rule that a freshness proof expires as time
   passes (and the rule for decisions under a branch) is needed for soundness, and the
   randomised test shows it catches planted bugs, but in this sample every bug was a missing,
   misplaced or mis-clocked check, never a correct check followed by a slow step. Removing the
   time rule (`no_time` ablation) changes no verdict.
3. **The simulator reproduced the misbehaviour in only 4 of 18 cases** (RC2, PX1, AP2, HA1).
   The others involve hour-to-decade time scales, version changes or clock-zone errors that
   the simulator's environment does not generate. The checker verdicts do not depend on the
   simulator, but the simulator does not independently confirm those 14 models.

## The bugs

| Id | Project | What went wrong | Class |
| --- | --- | --- | --- |
| [GA1](https://github.com/googleapis/google-auth-library-python/commit/d1b887c) | google-auth | ID token `exp` read as local time, compared with UTC | wrong clock |
| [GA2](https://github.com/googleapis/google-auth-library-python/commit/56a6159) | google-auth | same, second credentials class | wrong clock |
| [GA3](https://github.com/googleapis/google-auth-library-python/commit/dfad661) | google-auth | token response without `expires_in` crashed | unknown age |
| [BC1](https://github.com/boto/botocore/commit/49aa86af) | botocore | signing timestamp taken once, reused after 5 minutes | stored proof |
| [CC1](https://github.com/psf/cachecontrol/commit/6b223e4) | cachecontrol | response stale on arrival stored with TTL <= 0 | unchecked use |
| [RC1](https://github.com/requests-cache/requests-cache/commit/b1d1740) | requests-cache | expiry rebuilt from `time()` and `utcnow()` | wrong clock |
| [RC2](https://github.com/requests-cache/requests-cache/commit/7ed709a) | requests-cache | `Expires: 0` treated as never expiring | unknown age |
| [AIO1](https://github.com/aio-libs/aiohttp/commit/d65f5cb) | aiohttp | cookie expiry (epoch) compared with `loop.time()` | wrong clock |
| [SWR1](https://github.com/vercel/swr/commit/a33fba7) | SWR | cached data never revalidated on remount | missing refresh |
| [TQ1](https://github.com/TanStack/query/commit/8a28904) | TanStack Query | removal of a query already replaced under its hash | superseded |
| [TQ2](https://github.com/TanStack/query/commit/34f7cee) | TanStack Query | select error from old data leaked to new query | derived outlives input |
| [PX1](https://github.com/PX4/PX4-Autopilot/commit/4f69ba40) | PX4 | airspeed timeout only tested when new data arrived | stored proof |
| [AP1](https://github.com/ArduPilot/ardupilot/commit/b534a42ed) | ArduPilot | terrain files from before a data fix used unchecked | superseded |
| [AP2](https://github.com/ArduPilot/ardupilot/commit/3b2820e9b) | ArduPilot | RC input used until a failsafe flag rose | unchecked use |
| [AP3](https://github.com/ArduPilot/ardupilot/commit/935fad54a) | ArduPilot | time wrap let a silent ESC's old RPM through | manual age test |
| [HA1](https://github.com/home-assistant/core/commit/872d804eb) | Home Assistant | restored readings published as current | stored proof |
| [HA2](https://github.com/home-assistant/core/commit/d11c5f7d2) | Home Assistant | previous run's progress survived a merge | superseded |
| [HA3](https://github.com/home-assistant/core/commit/3cb08289a) | Home Assistant | server left past errors flagged active | stale at source |

## Results

| Id | Verdict | Rule responsible | Fix accepted | Simulator reproduced |
| --- | --- | --- | --- | --- |
| GA1 | caught at faulty line | clock rule | yes | no |
| GA2 | caught at faulty line | clock rule | yes | no |
| GA3 | caught at faulty line | Unknown timestamp | yes | no |
| BC1 | caught at stale use | storage drops proofs | yes | no |
| CC1 | caught at faulty line | every use needs a check | yes | no |
| RC1 | caught at faulty line | clock rule | yes | no |
| RC2 | caught at faulty line | every use needs a check | yes | yes |
| AIO1 | caught at faulty line | clock rule | yes | no |
| SWR1 | **missed** | none (liveness) | yes | no |
| TQ1 | caught at faulty line | check with Superseded | yes | no |
| TQ2 | caught at faulty line | storage drops proofs | yes | no |
| PX1 | caught at stale use | storage drops proofs | yes | yes |
| AP1 | caught at faulty line | check with Superseded | yes | no |
| AP2 | caught at stale use | every use needs a check; decisions | yes | yes |
| AP3 | caught at stale use | every use needs a check | yes | no |
| HA1 | caught at stale use | storage drops proofs | yes | yes |
| HA2 | caught at stale use | storage drops proofs | yes | no |
| HA3 | caught, other reason | (not the bug) | yes | no |
| **Total** | **16 caught** (10 faulty line, 6 stale use), 1 other, 1 missed | | **18/18** | 4/18 |

In CC1, RC2, TQ1, TQ2 and AP1 the faulty line and the stale use are the same statement (the
project's fix added a test right there), so "faulty line" and "stale use" overlap for them.

### Missed or not really caught

- **SWR1, missing refresh.** Stale-while-revalidate shows old data on purpose; the bug was that
  no revalidation ever started. The checker bounds the age of data where it is used; it has no
  notion of an obligation to refresh. This is a liveness property and outside the design.
- **HA3, stale at the source.** The server reported old errors as active. The data had just
  been fetched; adding a check on fetch time would not have fixed anything. Age of a record is
  not the same as currency of its content.

### Clock-rule catches are conservative

GA1, GA2, RC1 and AIO1 are refused because the checker cannot show that the two instants come
from the same clock (after storage, a value's clock is not tracked). It does not know that
`fromtimestamp` used local time. The refusal is correct and the message names the right
remedy (use `check`), but the same refusal would hit correct manual code. Version 0.2 should
keep the clock of stored values so messages can say which clocks differ (proposal P4).

## Proposals for version 0.2 (not applied; the study used 0.1.0 unchanged)

- **P1. Sources with a known maximum lag.** Reading the local clock or a local sensor
  register is fresh by construction; requiring a `check` there (BC1) is noise.
- **P2. Version requirements as first-class sink requirements.** TQ1, TQ2, AP1 and HA2 needed
  a long time bound as a stand-in to force a check with a `Superseded` arm.
- **P3. Refresh obligations.** A stale-while-revalidate sink could require that a refresh is
  started whenever it is given data older than R (SWR1).
- **P4. Keep the clock of stored values** so clock errors name both clocks.
- **P5. Per-value freshness lifetimes.** HTTP caches and cookies carry their own lifetime;
  sinks with a requirement taken from the value (max-age) are needed to model them without a
  fixed scenario value (CC1, RC1, RC2, AIO1).
