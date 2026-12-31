# Study 7: results — do credential consumers need the time rule?

31 December 2026. Scored by `evaluate.py` (study 6's script with the paths changed and the study-7
summary added; SHA-256 at its first run
`8d3424d9fbaf116677df19fdcf0109a2463b47e99a8c7aa03835239e08242b83`, unchanged since) on the frozen
checkers and the frozen cases (`CASES.sha256`, commit `78aace2`, 31 December 2026 15:12 IST). The
method was registered at commit `083389b` (14:25 IST) before any commit from the six projects was
read. Figures are in `results.json`; a per-case review is in `review.json`. Two runs give identical
results.

## The answer, by the registered rule

**T-M1 = 2 of 8** (#18 google-cloud-go, #83 external-secrets). METHOD section 2 reads 1 or 2 as:
**such bugs exist here but are rare; no rate is claimed from fewer than 3 cases.** Study 6's finding
is therefore **not reproduced at its registered strength** (T-M1 ≥ 3), but it is not overturned
either: the time rule was needed again, by two new bugs in two new projects.

The registered sensitivity changes nothing: no wait was a conversion choice (T-M1 stays 2), and the
two cases do not share code (2 distinct bugs).

| Case | Needs the time rule? | What the catch rests on |
|---|---|---|
| #18 google-cloud-go | **yes** | a token checked against its expiry is then sent with a request the library does not bound; the receiver checks it later. Real code, no added wait. The simulator found no violating run in 300. |
| #83 external-secrets | **yes, with a caveat** | a cached Vault token is checked (LookupSelf) and then used for a read that can take up to 60 s. The catch depends on two bounds from Vault's documented defaults, not the project's code (768 h token TTL, 60 s request timeout): at 10x bounds it is missed, and the simulator found no violating run in 300. In the blind sample. |

Both are the same pattern as study 6's clearest case (CockroachDB, A#148): **a credential checked
as valid, then used after a network call, with the fix adding a margin before expiry.** Across
studies 6 and 7, a value checked as valid and then used after a slow call now has four real
instances in four projects: credentials in CockroachDB, Google's auth library and External
Secrets' Vault provider, and a cache entry outliving its reload in Caffeine.

## The registered expectations (METHOD section 7)

| Expectation | Probability given | Result | Held? |
|---|---|---|---|
| At least 5 qualifying cases | 70% | 8 | yes |
| At least 10 qualifying cases | 40% | 8 | no |
| At least 3 cases labelled CW | 40% | 3 | yes |
| At least 5 cases labelled E1 | 50% | 5 | yes |
| T-M1 ≥ 3 (reproduced) | 25% | 2 | no |
| T-M1 = 1 or 2 | 30% | 2 | **yes** |
| T-M1 = 0 | 45% | 2 | **no** (the author's main expectation) |
| Most fixes refresh before expiry with a margin | 60% | 2 of 8 (#18, #83) | no |
| v0.1 rejects at least one fix because its margin is shorter than the use that follows | 30% | #18 | yes |
| B0 misses at least 1 buggy version | 60% | 4 | yes |
| Every buggy version is flagged by v0.1 | 85% | 8 of 8 | yes |

## Other findings

1. **The baseline missed half the buggy versions (Q3).** B0 flags 4 of 8: it misses both time-rule
   cases (#18, #83, checked then used too late) and both re-dated values (#16, #96). v0.1 flags all
   8. This repeats study 6 (B0 14 of 23) and again contrasts with studies 1 to 5, where B0 caught
   every buggy version.
2. **What caught the other six.** The re-stamping rule (#16, #96), the storage rule (#32, #70,
   #100: a cached value used without a new check) and the never-checked shape (#86). None needs the
   time rule.
3. **Fixes.** v0.1 accepts 4 of the 6 expressible fixes (#32, #83, #86, #96); 2 are not expressible
   (#70: a timer on another clock; #100: a periodic refresh). v0.1 rejects #18's fix, whose 225 s
   margin does not cover a request with no time limit, and #16's, for the same unchanged path. In
   other words, by the model **Google's default token cache is not safe even after both fixes**: it
   returns a token until its expiry and the request that carries it has no bound. That is a model
   verdict, not a demonstrated failure. v0.3 gives the same verdicts as v0.1 (no fix relies on a
   documented refusal).
4. **Soundness on real cases.** 0 violating runs in 300 for each of the 4 accepted fixes; the
   simulator finds violations in two buggy versions (#32 34/300, #86 264/300).
5. **Where the bugs were.** The three cloud SDKs (AWS, Azure, Google) gave 2 cases, both in
   Google's library; External Secrets and cert-manager gave 5; go-spiffe 1.

## What this does and does not show

- It shows that the check-then-use-after-a-call pattern, which the time rule is for, recurs in real
  credential code outside the projects of study 6, and that the simple baseline misses it.
- It does not show that the pattern is common: 2 of 8 qualifying cases, from 126 commits in six
  projects chosen to find it. Together with studies 1 to 6: the rule was never needed in 73 general
  stale-data bugs and was needed in 4 to 6 of 31 time-limited ones.
- Both catches depend on how long the use after the check may take: #18 on a request the library
  does not bound, #83 on a 60 s client timeout. Different bounds, or a different reading of the
  code, could change them; that is what the blind conversion is for.

## Threats to validity

- **Same hands, and study 6 known.** The author and the AI assistant chose the projects, screened,
  converted and scored, knowing study 6's result. The blind sample (#32, #83, #86) includes one of
  the two time-rule cases.
- **Borderline screening decisions** (SCREENING.md) all went against qualifying, and all were
  time-related; an independent screener could add cases.
- **Reading shortfall:** 33 long commit messages were searched rather than read in full beyond
  1,500 characters (SCREENING.md).
- **Bounds from a dependency** (#83, CONVERSION C3).
- **Model, not system.**

## Acknowledgements

Scored and written with the help of Claude (Anthropic), an AI assistant, under the author's
direction. The author directs the work and reviews the results.
