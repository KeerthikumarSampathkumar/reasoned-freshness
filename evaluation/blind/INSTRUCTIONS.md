# Independent ("blind") conversion: instructions for helpers

Thank you for helping. This page is all you need. It takes about **2 to 4 hours for 5 cases**, or
about 4 times that for all 20, for someone who reads Go or Java (study 6 adds cases in
TypeScript and Python). No installation is needed beyond Python 3.

## Why this is needed

Reasoned Freshness tests checkers for *stale-data bugs*: code that reads a value held elsewhere
(a cache, another server, a file, an earlier version of an object) and later acts on it as if it
were still true. Each real bug is turned by hand into a small model program, once for the buggy
code and once for the project's fix, and the checkers are run on those programs.

All conversions so far were done by the same people who built the checkers. That is the biggest
threat to the results. You would convert some of the same bugs **without seeing our conversions or
our results**, so we can measure how much the results depend on who does the converting. Your
conversions are published as you send them, with your name (or anonymously, if you prefer),
together with the comparison, whichever way it comes out.

## Please do not open these before you send your conversions

- `evaluation/study4/cases/`, `evaluation/study5/cases/`, `evaluation/study6/cases/`, `evaluation/study7/cases/` (our conversions)
- `evaluation/study4/RESULTS.md`, `evaluation/study5/RESULTS.md`, `evaluation/study6/RESULTS.md`,
  `evaluation/study6/BLIND_ADDENDUM.md`, `evaluation/study7/RESULTS.md`, any `results.json`,
  `review.json`, `review.py`, `review_corrections.json`, `sensitivity.*`
- `evaluation/v03-design-data/`
- the project's dev.to article, and the README's and CHANGELOG's notes on studies 6 and 7, beyond what you
  have already read

Reading the language reference (`rf/ir.py`, `rf/ir2.py`, `rf/ir3.py`), the design documents in
`docs/`, `METHOD.md` and `SCREENING.md` files and `candidates.csv` is fine. **Please do not run
any checker or simulator on your programs before you send them** (the studies' rule: cases are
frozen before any checker sees them).

## The cases

See [`CASES.md`](CASES.md): 20 bugs, each with the project, the fix commit and its subject
(cases 11 to 17, from study 6, were added on 29 December 2026; cases 18 to 20, from study 7, on
31 December 2026). Do as many as you can, in the
order listed; 5 is already very useful. If you are drawn to the study 6 cases (TTL caches,
credentials, tokens), you may do them first, starting with 11 and 12. For each one, read the fix
commit's diff and the code it changes in the parent commit (on GitHub: open the commit, then
"Browse files" on the parent).

## What to write for each case

Fill in [`blind_cases_template.py`](blind_cases_template.py). For each case:

1. **`before`**: a model program for the buggy logic, as in the parent commit.
2. **`after`**: the same for the project's fix, or `None` with a sentence saying why it cannot be
   written in the language ("not expressible").
3. **`before_v02` / `after_v02`**: the version 0.2 forms (see rule 9). Often the same programs.
4. **study-5, study-6 and study-7 cases: `before_v03` / `after_v03`**: the version 0.3 forms (rule 10). Often the
   same programs as the v0.2 forms.
5. **Markers**: `faulty` = the statement the fix changed or replaces; `use` = the statement that
   acted on the stale value. Format `("main", op, key)`, where key is the destination variable
   for `read`/`derive`/`load`/`get`, `(sink, var)` for `sink`, `(act, target)` for `act`.
6. A short comment above each case: which functions you read, and each choice you made.

The statement forms are documented at the top of `rf/ir.py` (v0.1), `rf/ir2.py` (objects, v0.2)
and `rf/ir3.py` (v0.3). A program is a list of tuples such as `("read", "x", "cache")`,
`("check", "x", 0, {"fresh": [...], "Expired": [...]})`, `("sink", "act_name", "x")`.

## Conversion rules (registered; please follow them)

1. **Outside values are `read`s from a declared `Source`.** Caches, informers, listers, event
   streams, and values another process sent (messages, requests, records):
   `Source(clock="mono", may_lack_ts=True, versioned=True, max_ms=0 or None)`.
   Direct calls (an API GET, a remote store): `Source(clock="mono", max_ms=<timeout or None>)`.
   State in the same process read under a lock or owned by the code: `Source(clock="mono", max_ms=0)`.
2. **Actions are `sink`s** (`Sink(require_ms, max_ms)`). `require_ms` is the freshness bound the
   project states (in code, comments or docs); **if it states none, use 0**.
3. **Waits:** a fixed sleep is `("sleep", ms)`; an unbounded gap (a round trip, a queue, time
   passing, a restart) is `("await", None)`; a retry or periodic loop is `("loop", [...])`.
4. **Paths that end** (throw, return an error, give up) are `("fail", "x")`.
5. **Values kept for later** go into a declared `Cell` with `("store", ...)` and come back with
   `("load", ...)`. Declare in the cell every staleness reason a stored value can have.
6. **A fix that reads the value again before acting** is written as the new `read` followed by a
   `check` at the action's bound, whose non-fresh arms end the path, unless the code does
   something else there.
7. **A test on staleness that the fix adds** (a version, generation or epoch comparison, "has the
   leader changed", and so on) is written as a `check` whose `Superseded` arm does what the code
   does in that case. Say so in your comment.
8. **Write down every input an action relies on**, as its value or as a branch condition above it.
   **Do not fix or tidy the buggy code**, and keep paths the fix leaves unchanged as they are.
9. **v0.2 forms (objects).** Use objects (`ObjSource`, `Act`, `get`, `field`, `act`) only where
   one of these fits and the project supplies the identity or version:
   - a Kubernetes delete, or finalizer clean-up of children: requirement `inc`;
   - a Kubernetes update or patch whose content comes from an owner's spec: `norollback`
     (and `inc` if the target was selected through the owner);
   - a write to a field that only grows: `mono`;
   - outside Kubernetes, the same kinds where the system has an incarnation id or version.
   Kubernetes stable fields: `metadata.uid`, `metadata.deletionTimestamp`; others only with a
   cited document. Ordered versions: `metadata.generation`. Otherwise the v0.2 form is the v0.1
   program.
10. **v0.3 forms (study-5, study-6 and study-7 cases).** Same as the v0.2 form, except: where the code relies on a
    receiver that refuses a request and says so, you may use `sink_try` / `act_try` with arms
    `ok` and `Rejected`, **only if the refusal is documented** by the project or protocol (cite
    it); and a create that the receiver refuses if the object exists is `Act(effect="create")`
    with `pre "absent"`.
11. **Scope:** model the action the fix concerns and the stale value it uses; leave out other
    inputs of that action.
12. **Study 6 and study 7 cases (time-limited values).** Two points of rules 2 and 3 matter most here:
    - **Bounds come from the project.** A TTL, lease duration, token lifetime or max-age stated in
      code, configuration defaults or documentation is the sink's `require_ms`; only when none is
      stated is 0 used, and you say so in your comment.
    - **Waits are written where the code waits.** A sleep, a retry back-off, a network call, an
      `await`, a loop iteration or a queue between a check and the use is a `sleep` with the
      project's value when it has one, otherwise `("await", None)`. Do not add or remove a wait
      for any other reason, and say in your comment where each wait comes from in the code.

When a rule leaves something open, choose, and write your choice and reason in the comment.
Disagreeing with a rule is useful too: say so.

## Checking your file (without running any checker)

    python3 -c "import runpy; m = runpy.run_path('evaluation/blind/blind_cases_template.py'); print(len(m['CASES']), 'cases load')"

This only checks that the file loads. It does not judge the conversions.

## Sending it

Any of these:
- open a pull request adding your file as `evaluation/blind/<your-name-or-handle>/cases.py`;
- attach the file to the "Help wanted: independent conversion" issue on GitHub;
- or reply on that issue asking for an email address.

Please say how long it took, which cases you skipped and why, and whether you looked at anything
on the "do not open" list (that's fine to admit; we will report it).

## What happens next

Your file is hashed and committed as sent, **before** any checker runs on it. We then run the same
scoring on your programs and ours and publish a comparison: where the verdicts agree, where they
differ, and why. Differences are a finding, not a failure on your part.
