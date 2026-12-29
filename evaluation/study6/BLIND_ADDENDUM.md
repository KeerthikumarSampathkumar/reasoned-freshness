# Study 6: addendum on independent conversion (29 December 2026)

**Written after study 6 was scored** (results committed 28 December 2026, commit `f27f584`). It changes no registered rule, no frozen file and no reported verdict. Helpers doing
the independent conversion: please read this only after you have sent your conversions.

## 1. The registered blind sample is added to the helpers' pack

METHOD section 8 set aside a blind sample of 5 cases for an independent converter; SCREENING.md
drew it before any conversion (`random.Random(20261228)`): **A#70, B#12, B#15, B#89, B#103**.
Until today it was recorded only in `candidates.csv`; it was not in the helpers' pack in
`evaluation/blind/`. It is now added there as cases 13 to 17, in the drawn order. This is
completing the registered plan, not a change to it.

## 2. Two cases added by choice, after the results

Study 6's main finding (RESULTS.md) is that the time rule was needed by real bugs; read
conservatively, by 2 distinct buggy code paths: **A#137** (Caffeine: a reload outliving its
entry) and **A#148** (CockroachDB: AWS credentials expiring in flight). Neither is in the random
blind sample, so an independent conversion of the sample alone would not test the part of the
result that matters most. Both are therefore added to the helpers' pack as **cases 11 and 12**.

These two were **chosen after seeing the results, not drawn at random**. They are reported
separately from the random sample and are not used to estimate how often conversions agree.

Not added: A#4 (its catch is on a path the fix does not change, RESULTS.md), A#149 (same buggy
code as A#148) and A#135 (its catch rests on a wait added by conversion choice C3; an independent
conversion of it would be informative too, and it may be added later by a further dated addendum).

## 3. What will be compared, stated now

The helper's file is hashed and committed as received, before any checker runs on it (as for
studies 4 and 5). Then it is scored with study 6's `evaluate.py` rules. For cases 11 and 12 the
report gives, for each:

1. whether the helper wrote a wait (`sleep`, `await` or a loop) between the check and the use in
   the buggy version;
2. the bounds the helper used (`require_ms`, `max_ms`) and where they came from;
3. **whether the time rule is needed** (T-M1: the v0.1 verdict on the buggy version is weaker with
   `no_time`);
4. the verdicts of v0.1 and v0.3 on the fix.

How the reading of study 6 will be stated, whichever way it comes out:

| Helper's conversions of A#137 and A#148 | What RESULTS.md will add |
|---|---|
| T-M1 met in both | the conservative count (2 distinct bugs) is reproduced by an independent converter |
| T-M1 met in one | 1 distinct bug reproduced; the other rests on our conversion only |
| T-M1 met in neither | the time-rule finding is **not reproduced** and rests on our conversions only |

The registered verdict of study 6 (T-M1 = 5, "falsified") is not changed by this; the comparison is
reported next to it.

## 4. Threats

- The helper sees which two cases were added by hand (cases 11 and 12 are labelled as such) but
  not why until they have sent their file.
- The README and the CHANGELOG summarise study 6's finding in one or two lines. A helper who reads
  them knows that some study 6 case needed the time rule, though not which. The instructions ask
  helpers to say what they read.

Written with the help of Claude (Anthropic), an AI assistant, under the author's direction.
