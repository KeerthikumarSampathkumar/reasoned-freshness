"""Study 7, phase 3: score the frozen checkers on the frozen cases.

    python3 evaluation/study7/evaluate.py

Refuses to run unless the v0.1 checker (evaluation/real-bugs/FROZEN_CHECKER.sha256), the v0.2
checker (evaluation/study3/FROZEN_CHECKER_V02.sha256), the v0.3 checker
(evaluation/study5/FROZEN_CHECKER_V03.sha256) and the cases (evaluation/study7/CASES.sha256) all
match their hashes. Copied from study 6's evaluate.py with the paths changed and the study-7
summary added (METHOD section 2: Q1 decision rules and sensitivity, Q2 counts, Q3).

Study-7 rules, fixed before this script was first run (31 December 2026, after the cases were
frozen at commit 78aace2):

* Q1 = T-M1 over all 8 cases: the v0.1 verdict on the buggy version is weaker with option
  no_time (study 4's definition, unchanged). The reading follows study 7 METHOD section 2's table.
* Sensitivity (METHOD section 2): T-M1 without the cases whose `conversion_wait` is True, and T-M1
  counting cases with the same `same_code_as` once; also T-M1 among the CW cases.
* Q2: counts of fix_class and check_pattern as written in cases.py.
* Q3: buggy versions B0 does not flag, and buggy versions v0.1 misses.

Study 5's rules, kept unchanged:

* Everything of study 4's evaluate.py is kept: markers (a marker refers to every statement it
  matches), verdict categories, "time rule needed", the 10x scaling, B0, V-M2 classes, and the
  V-M3 search (3,000 seeded v0.2 runs for each part-V fix v0.2 rejects).
* Markers and B0 treat `sink_try` as a sink and `act_try` as an act (v0.3 forms only).
* v0.3 verdict on a buggy version: study 4's categories, with v0.2's words at the use marker.
* N-M1: per case, v0.3's verdict class on its v0.3 form against v0.2's on its v0.2 form, for the
  buggy version (caught / missed) and for the fix (accepted, accepted under assumptions,
  rejected, not expressible). A case counts once if either differs; the direction is listed.
* N-M2: `rules=set()` passed to the v0.3 checker on both versions; the names recorded are
  reported as they are.
* N-M4 (limit L4): a fix v0.3 rejects in which every error message contains "decision taken
  under a branch" or "under a branch".
* N-M5: for every fix v0.3 accepts, 300 seeded runs of the v0.3 simulator (rf/runtime3);
  runs with a violation are counted and reported.
* A run of a simulator that raises an exception is counted and reported, not hidden.
"""
import hashlib
import importlib.util
import json
import os
import sys
from dataclasses import replace

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
sys.path.insert(0, ROOT)
from rf.checker import check_program as check1      # noqa: E402
from rf.checker2 import analyze as analyze2          # noqa: E402
from rf.checker3 import analyze as analyze3          # noqa: E402
from rf.ir2 import ObjSource                         # noqa: E402
from rf.runtime import run as run1                   # noqa: E402
from rf.runtime2 import run as run2                  # noqa: E402
from rf.runtime3 import run as run3                  # noqa: E402

RUNS = 300
SEARCH = 3000
RANK = ["missed", "caught, other reason", "caught at stale use", "caught at faulty line"]
V02_USE = ("not proven fresh", "needs Inc", "needs NoRollback", "needs Mono")
L4_WORDS = ("under a branch",)


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, path))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def hashes_ok(path):
    with open(os.path.join(ROOT, path)) as f:
        for line in f:
            h, p = line.split()
            with open(os.path.join(ROOT, p), "rb") as g:
                if hashlib.sha256(g.read()).hexdigest() != h:
                    return False, p
    return True, None


def locate_all(prog, marker):
    fn, op, key = marker
    found = []

    def match(s):
        o = {"sink_try": "sink", "act_try": "act"}.get(s[0], s[0])
        if o != op:
            return False
        if op == "sink":
            return (s[1], s[2]) == tuple(key)
        if op == "act":
            return (s[1], s[3]) == tuple(key)
        return s[1] == key

    def walk(stmts, prefix):
        for i, s in enumerate(stmts):
            loc = f"{prefix}{i}"
            if match(s):
                found.append(loc)
            if s[0] in ("check", "check_link", "check_version"):
                for k, blk in s[3].items():
                    walk(blk, f"{loc}.{k}.")
            elif s[0] == "check_ge":
                for k, blk in s[4].items():
                    walk(blk, f"{loc}.{k}.")
            elif s[0] == "sink_try":
                for k, blk in s[3].items():
                    walk(blk, f"{loc}.{k}.")
            elif s[0] == "act_try":
                for k, blk in s[5].items():
                    walk(blk, f"{loc}.{k}.")
            elif s[0] == "if":
                walk(s[2], f"{loc}.then.")
                walk(s[3], f"{loc}.else.")
            elif s[0] == "loop":
                walk(s[1], f"{loc}.")
            elif s[0] == "repeat":
                walk(s[2], f"{loc}.")
    walk(prog.fns[fn].body, "")
    if not found:
        raise SystemExit(f"marker {marker} not found")
    return fn, set(found)


def verdict_of(errs, prog, faulty, use, use_words):
    ffn, flocs = locate_all(prog, faulty)
    ufn, ulocs = locate_all(prog, use)
    at_f = sorted(str(e) for e in errs if e.fn == ffn and e.loc in flocs)
    at_u = sorted(str(e) for e in errs if e.fn == ufn and e.loc in ulocs
                  and any(w in e.msg for w in use_words))
    any_u = [e for e in errs if e.fn == ufn and e.loc in ulocs]
    if at_f:
        v = "caught at faulty line"
    elif at_u:
        v = "caught at stale use"
    elif any_u:
        v = "caught, other reason"
    else:
        v = "missed"
    return v, at_f, at_u


def score1(c, opts=frozenset()):
    errs = check1(c["before"], opts)
    v, at_f, at_u = verdict_of(errs, c["before"], c["faulty"], c["use"], ("not proven fresh",))
    return v, errs, at_f, at_u


def score2(c, opts=frozenset()):
    errs, assumptions = analyze2(c["before_v02"], opts)
    v, _, _ = verdict_of(errs, c["before_v02"], c["faulty_v02"], c["use_v02"], V02_USE)
    return v, errs, assumptions


def score3(c, opts=frozenset()):
    rules = set()
    errs, assumptions = analyze3(c["before_v03"], opts, rules)
    v, _, _ = verdict_of(errs, c["before_v03"], c["faulty_v03"], c["use_v03"], V02_USE)
    return v, errs, assumptions, rules


def scale(p, k):
    """T-M6: every source's read time and every sink's bound times k (v0.1 programs)."""
    q = type(p)(p.name, {n: (replace(s, max_ms=None if s.max_ms is None else s.max_ms * k))
                         for n, s in p.sources.items()},
                {n: replace(s, require_ms=None if s.require_ms is None else s.require_ms * k,
                            max_ms=None if s.max_ms is None else s.max_ms * k)
                 for n, s in p.sinks.items()}, dict(p.cells))
    q.fns = dict(p.fns)
    return q


def baseline_b0(p):
    """B0: every sink whose variable is not checked on the same path (study 3 section 6),
    walking into loops; sink_try counts as a sink."""
    flagged = []

    def walk(stmts, checked, loc):
        checked = set(checked)
        for i, s in enumerate(stmts):
            l = f"{loc}{i}"
            if s[0] in ("read", "load"):
                checked.discard(s[1])
            elif s[0] == "check":
                for k, blk in s[3].items():
                    walk(blk, checked | ({s[1]} if k == "fresh" else set()), f"{l}.{k}.")
            elif s[0] == "if":
                walk(s[2], checked, f"{l}.then.")
                walk(s[3], checked, f"{l}.else.")
            elif s[0] == "loop":
                walk(s[1], checked, f"{l}.")
            elif s[0] == "repeat":
                walk(s[2], checked, f"{l}.")
            elif s[0] in ("sink", "sink_try"):
                if s[2] not in checked:
                    flagged.append(l)
                if s[0] == "sink_try":
                    for k, blk in s[3].items():
                        walk(blk, checked, f"{l}.{k}.")
    walk(p.fns["main"].body, set(), "")
    return flagged


def kinds(errs):
    out = set()
    for e in errs:
        m = e.msg
        out.add("Inc" if "needs Inc" in m else "NoRollback" if "needs NoRollback" in m else
                "Mono" if "needs Mono" in m else "age" if "not proven fresh" in m else "other")
    return sorted(out)


def violations(runner, prog, n):
    bad, crashed = 0, 0
    for s in range(n):
        try:
            if runner(prog, s).violations:
                bad += 1
        except Exception:          # reported, not hidden
            crashed += 1
    return f"{bad}/{n}" + (f" ({crashed} runs could not be simulated)" if crashed else "")


def fix_class(analyze, prog):
    if prog is None:
        return "not expressible", [], []
    rules = set()
    if analyze is analyze3:
        e, a = analyze3(prog, frozenset(), rules)
    else:
        e, a = analyze(prog)
    if e:
        return "rejected (" + ", ".join(kinds(e)) + ")", [str(x) for x in e], sorted(rules)
    return ("accepted" + (f" under {', '.join(sorted(a))}" if a else "")), [], sorted(rules)


def caught(v):
    return "missed" if v == "missed" else "caught"


def main():
    for path in ("evaluation/real-bugs/FROZEN_CHECKER.sha256",
                 "evaluation/study3/FROZEN_CHECKER_V02.sha256",
                 "evaluation/study5/FROZEN_CHECKER_V03.sha256",
                 "evaluation/study7/CASES.sha256"):
        ok, bad = hashes_ok(path)
        if not ok:
            print(f"{bad} differs from {path}; refusing to score")
            return 1
    cases = _load("evaluation/study7/cases/cases.py", "study7_cases").CASES
    rows = []
    for c in cases:
        v1, errs1, at_f, at_u = score1(c)
        weak = {o: score1(c, frozenset({o}))[0] for o in ("no_time", "no_pc", "min_derive")}
        time_needed = (v1 in ("caught at faulty line", "caught at stale use")
                       and RANK.index(weak["no_time"]) < RANK.index(v1))
        v10 = score1(dict(c, before=scale(c["before"], 10)))[0]
        v2, errs2, ass2 = score2(c)
        v2_no_time = score2(c, frozenset({"no_time"}))[0]
        v3, errs3, ass3, rules3_before = score3(c)
        if c["after"] is None:
            fix1, fix1_errs, sim_after = "not expressible", [], None
        else:
            e = check1(c["after"])
            fix1, fix1_errs = ("accepted" if not e else "rejected"), [str(x) for x in e]
            sim_after = violations(run1, c["after"], RUNS)
        fix2, fix2_errs, _ = fix_class(analyze2, c["after_v02"])
        search = (violations(run2, c["after_v02"], SEARCH)
                  if fix2.startswith("rejected") else None)
        fix3, fix3_errs, rules3_after = fix_class(analyze3, c["after_v03"])
        nm5 = violations(run3, c["after_v03"], RUNS) if fix3.startswith("accepted") else None
        l4 = bool(fix3_errs) and all(any(w in e for w in L4_WORDS) for e in fix3_errs)
        diff = []
        if caught(v3) != caught(v2):
            diff.append(f"buggy version: v0.2 {caught(v2)}, v0.3 {caught(v3)}")
        if fix3.split(" (")[0] != fix2.split(" (")[0]:
            diff.append(f"fix: v0.2 {fix2.split(' (')[0]}, v0.3 {fix3.split(' (')[0]}")
        objects = any(isinstance(s, ObjSource) for s in c["before_v02"].sources.values())
        row = {
            "id": c["id"], "order": c["order"], "part": c["part"], 
            "project": c["project"], "commit": c["commit"], "title": c["title"],
            "fix technique": c["technique"], "fix_class": c["fix_class"],
            "check_pattern": c["check_pattern"], "bound_note": c["bound_note"],
            "v0.2 form": c["v02_form"],
            "v0.3 form": c["v03_form"], "v0.2 objects used": objects,
            "v0.1 verdict (before)": v1, "v0.1 errors (before)": [str(x) for x in errs1],
            "v0.1 errors at faulty marker": at_f, "v0.1 freshness errors at use marker": at_u,
            "time rule needed": time_needed, "v0.1 weakenings": weak,
            "v0.1 verdict at 10x": v10,
            "v0.1 fix": fix1, "v0.1 fix errors": fix1_errs, "after_status": c["after_status"],
            "v0.2 verdict (before)": v2, "v0.2 verdict without time rule": v2_no_time,
            "v0.2 errors (before)": [str(x) for x in errs2],
            "v0.2 assumptions (before)": sorted(ass2),
            "v0.2 fix": fix2, "v0.2 fix errors": fix2_errs,
            "v0.3 verdict (before)": v3, "v0.3 errors (before)": [str(x) for x in errs3],
            "v0.3 assumptions (before)": sorted(ass3),
            "v0.3 fix": fix3, "v0.3 fix errors": fix3_errs,
            "N-M1 differences (v0.3 vs v0.2)": diff,
            "N-M2 v0.3 rules (before)": sorted(rules3_before),
            "N-M2 v0.3 rules (fix)": rules3_after,
            "N-M4 fix rejected only for decisions under a branch (L4)": l4,
            "N-M5 simulator on v0.3-accepted fix (violating runs)": nm5,
            "simulator before v0.1 (violating runs)": violations(run1, c["before"], RUNS),
            "simulator after v0.1 (violating runs)": sim_after,
            "simulator before v0.2 (violating runs)": violations(run2, c["before_v02"], RUNS),
            "simulator before v0.3 (violating runs)": violations(run3, c["before_v03"], RUNS),
            "V-M3 search on rejected v0.2 fix (violating runs)": search,
            "B0 flagged sinks (before)": baseline_b0(c["before"]),
            "B0 flagged sinks (after)": None if c["after"] is None else baseline_b0(c["after"]),
        }
        rows.append(row)
        print(f"{c['id']:7} {c['part']} v0.1 {v1:22} fix1 {fix1:15} | v0.2 {v2:22} "
              f"fix2 {fix2.split(' (')[0]:15} | v0.3 {v3:22} fix3 {fix3.split(' (')[0]:15}"
              + (f" | N-M1 {diff}" if diff else "") + (f" | N-M5 {nm5}" if nm5 else ""))

    import collections
    m1 = [r["id"] for r in rows if r["time rule needed"]]
    conv_wait = {c["id"] for c in cases if c.get("conversion_wait")}
    m1_no_conv = [x for x in m1 if x not in conv_wait]
    same = {c["id"]: (c.get("same_code_as") or c["id"]) for c in cases}
    m1_distinct = sorted({min(x, same[x]) for x in m1})
    cw = [r["id"] for r in rows if r["check_pattern"] == "CW"]

    def reading(n, q):
        if q < 5:
            return "inconclusive (fewer than 5 qualifying cases)"
        if n >= 3:
            return "reproduced: credential-consumer bugs that need the time rule exist in a new set of projects"
        if n >= 1:
            return "such bugs exist here but are rare; no rate is claimed from fewer than 3 cases"
        return "not reproduced: study 6's finding does not extend to these projects"

    def fixes(key):
        vals = [r[key] for r in rows]
        return {"accepted": sum(v.startswith("accepted") for v in vals),
                "rejected": sum(v.startswith("rejected") for v in vals),
                "not expressible": sum(v == "not expressible" for v in vals)}
    summary = {
        "cases": len(rows),
        "Q1 T-M1 (time rule needed)": len(m1), "Q1 cases": m1,
        "Q1 reading (METHOD section 2)": reading(len(m1), len(rows)),
        "Q1 without cases whose wait is a conversion choice": {
            "removed": sorted(conv_wait), "T-M1": len(m1_no_conv),
            "reading": reading(len(m1_no_conv), len(rows) - len(conv_wait))},
        "Q1 counting shared buggy code once": {"cases": m1_distinct, "T-M1": len(m1_distinct)},
        "Q1 among CW cases": {"CW cases": cw, "time rule needed": [x for x in m1 if x in cw]},
        "Q2 fix class": dict(collections.Counter(r["fix_class"] for r in rows)),
        "Q2 check pattern": dict(collections.Counter(r["check_pattern"] for r in rows)),
        "v0.1 verdicts (before)": dict(collections.Counter(r["v0.1 verdict (before)"] for r in rows)),
        "v0.1 weakenings (before), verdicts with no_time": dict(collections.Counter(
            r["v0.1 weakenings"]["no_time"] for r in rows)),
        "v0.1 verdicts at 10x": dict(collections.Counter(r["v0.1 verdict at 10x"] for r in rows)),
        "buggy versions missed": {"v0.1": [r["id"] for r in rows if r["v0.1 verdict (before)"] == "missed"],
                                  "v0.3": [r["id"] for r in rows if r["v0.3 verdict (before)"] == "missed"]},
        "fixes": {"v0.1": fixes("v0.1 fix"), "v0.3": fixes("v0.3 fix")},
        "v0.3 differs from v0.1 (N-M1 style)": {r["id"]: [f"v0.1 {r['v0.1 fix']}", f"v0.3 {r['v0.3 fix']}"]
                                               for r in rows if r["v0.1 fix"].split(" (")[0] != r["v0.3 fix"].split(" (")[0]},
        "B0 flags (before)": sum(1 for r in rows if r["B0 flagged sinks (before)"]),
        "Q3 buggy versions B0 does not flag": [r["id"] for r in rows if not r["B0 flagged sinks (before)"]],
        "Q3 buggy versions v0.1 misses": [r["id"] for r in rows if r["v0.1 verdict (before)"] == "missed"],
        "B0 flags (after), expressible fixes": f"{sum(1 for r in rows if r['B0 flagged sinks (after)'])} of "
                                               f"{sum(1 for r in rows if r['B0 flagged sinks (after)'] is not None)}",
        "simulator, v0.3-accepted fixes (violating runs of 300)": {
            r["id"]: r["N-M5 simulator on v0.3-accepted fix (violating runs)"] for r in rows
            if r["N-M5 simulator on v0.3-accepted fix (violating runs)"] is not None},
    }
    with open(os.path.join(HERE, "results.json"), "w") as f:
        json.dump({"summary": summary, "cases": rows}, f, indent=1)
    print(json.dumps(summary, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
