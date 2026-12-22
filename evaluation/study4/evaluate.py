"""Study 4, phase 3: score the frozen checkers on the frozen cases.

    python3 evaluation/study4/evaluate.py

Refuses to run unless the v0.1 checker (evaluation/real-bugs/FROZEN_CHECKER.sha256), the v0.2
checker (evaluation/study3/FROZEN_CHECKER_V02.sha256) and the cases (CASES.sha256) all match
their hashes. Measures are those of study 3 (METHOD section 3 here, section 2 there).

Rules of this script, fixed before it was first run (22 December 2026):

* Markers. Study 1's `locate` requires a marker to match exactly one statement. In study 4 a
  marker can match several statements (the same statement before and inside a retry loop, as in
  #190 and #511). A marker refers to every statement it matches; a verdict at the marker holds
  if it holds at any of them. Each row lists where the errors are.
* Verdict categories (study 1 `score`, unchanged otherwise): "caught at faulty line" if an error
  is at the faulty marker; else "caught at stale use" if a freshness error ("not proven fresh")
  is at the use marker; else "caught, other reason" if any error is at either; else "missed".
  For v0.2 forms the use marker also counts identity, rollback and monotone errors ("needs Inc",
  "needs NoRollback", "needs Mono"), since those are v0.2's errors at a stale use.
* T-M1 / time rule needed: the verdict is at the faulty line or stale use, and the checker with
  the time rule removed ("no_time") gives a weaker verdict (as study 3).
* B0 (study 3 section 6): every sink that receives a variable not checked on the same path,
  with no time rule; study 3's walker is extended to walk into `loop` and `repeat` bodies, which
  study 3's cases did not have.
* V-M2 classes for v0.2 fixes: accepted; accepted under the assumptions the checker reports;
  rejected (with the kinds of error); not expressible (after_v02 is None).
* V-M3: for each part-V fix v0.2 rejects, 3,000 seeded v0.2 simulator runs; the number of runs
  with a violation is reported.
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
from rf.ir2 import ObjSource                         # noqa: E402
from rf.runtime import run as run1                   # noqa: E402
from rf.runtime2 import run as run2                  # noqa: E402

RUNS = 300
SEARCH = 3000
RANK = ["missed", "caught, other reason", "caught at stale use", "caught at faulty line"]
V02_USE = ("not proven fresh", "needs Inc", "needs NoRollback", "needs Mono")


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
        if s[0] != op:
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
    v, at_f, at_u = verdict_of(errs, c["before_v02"], c["faulty_v02"], c["use_v02"], V02_USE)
    return v, errs, assumptions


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
    walking into loops."""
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
            elif s[0] == "sink" and s[2] not in checked:
                flagged.append(l)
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


def main():
    for path in ("evaluation/real-bugs/FROZEN_CHECKER.sha256",
                 "evaluation/study3/FROZEN_CHECKER_V02.sha256",
                 "evaluation/study4/CASES.sha256"):
        ok, bad = hashes_ok(path)
        if not ok:
            print(f"{bad} differs from {path}; refusing to score")
            return 1
    cases = _load("evaluation/study4/cases/cases.py", "study4_cases").CASES
    rows = []
    for c in cases:
        v1, errs1, at_f, at_u = score1(c)
        weak = {o: score1(c, frozenset({o}))[0] for o in ("no_time", "no_pc", "min_derive")}
        time_needed = (v1 in ("caught at faulty line", "caught at stale use")
                       and RANK.index(weak["no_time"]) < RANK.index(v1))
        v10 = score1(dict(c, before=scale(c["before"], 10)))[0]
        v2, errs2, ass2 = score2(c)
        v2_no_time = score2(c, frozenset({"no_time"}))[0]
        if c["after"] is None:
            fix1, fix1_errs, sim_after = "not expressible", [], None
        else:
            e = check1(c["after"])
            fix1, fix1_errs = ("accepted" if not e else "rejected"), [str(x) for x in e]
            sim_after = violations(run1, c["after"], RUNS)
        if c["after_v02"] is None:
            fix2, fix2_errs, search = "not expressible", [], None
        else:
            e2, a2 = analyze2(c["after_v02"])
            if e2:
                fix2 = "rejected (" + ", ".join(kinds(e2)) + ")"
                search = violations(run2, c["after_v02"], SEARCH) if c["part"] == "V" else None
            else:
                fix2 = "accepted" + (f" under {', '.join(sorted(a2))}" if a2 else "")
                search = None
            fix2_errs = [str(x) for x in e2]
        objects = any(isinstance(s, ObjSource) for s in c["before_v02"].sources.values())
        row = {
            "id": c["id"], "order": c["order"], "part": c["part"], "label": c["label"],
            "project": c["project"], "commit": c["commit"], "title": c["title"],
            "fix technique": c["technique"], "v0.2 form": c["v02_form"],
            "v0.2 objects used": objects,
            "v0.1 verdict (before)": v1, "v0.1 errors (before)": [str(x) for x in errs1],
            "v0.1 errors at faulty marker": at_f, "v0.1 freshness errors at use marker": at_u,
            "time rule needed": time_needed, "v0.1 weakenings": weak,
            "v0.1 verdict at 10x": v10,
            "v0.1 fix": fix1, "v0.1 fix errors": fix1_errs, "after_status": c["after_status"],
            "v0.2 verdict (before)": v2, "v0.2 verdict without time rule": v2_no_time,
            "v0.2 errors (before)": [str(x) for x in errs2],
            "v0.2 assumptions (before)": sorted(ass2),
            "v0.2 fix": fix2, "v0.2 fix errors": fix2_errs,
            "after_status_v02": c["after_status_v02"],
            "simulator before v0.1 (violating runs)": violations(run1, c["before"], RUNS),
            "simulator after v0.1 (violating runs)": sim_after,
            "simulator before v0.2 (violating runs)": violations(run2, c["before_v02"], RUNS),
            "V-M3 search on rejected v0.2 fix (violating runs)": search,
            "B0 flagged sinks (before)": baseline_b0(c["before"]),
            "B0 flagged sinks (after)": None if c["after"] is None else baseline_b0(c["after"]),
        }
        rows.append(row)
        print(f"{c['id']:7} {c['part']} v0.1 {v1:22} no_time {weak['no_time']:22} "
              f"fix1 {fix1:15} | v0.2 {v2:22} fix2 {fix2:32} | "
              f"sim {row['simulator before v0.1 (violating runs)']}"
              + ("" if search is None else f" search {search}"))

    T = [r for r in rows if r["part"] == "T"]
    V = [r for r in rows if r["part"] == "V"]
    m1 = [r["id"] for r in T if r["time rule needed"]]

    def count(rs, key):
        out = {}
        for r in rs:
            k = r[key].split(" (")[0] if key.endswith("fix") else r[key]
            out[k] = out.get(k, 0) + 1
        return out
    v_fix = [r["v0.2 fix"] for r in V]
    acc = sum(1 for f in v_fix if f.startswith("accepted"))
    expressible = sum(1 for f in v_fix if f != "not expressible")
    summary = {
        "cases": len(rows), "part T": len(T), "part V": len(V),
        "T-M1 (time rule needed)": len(m1), "T-M1 cases": m1,
        "T-M1 interpretation (METHOD section 3)":
            ("the time rule caught at least one real bug the rest of the checker missed" if m1 else
             ("clear negative result for the time rule" if len(T) >= 5 else
              "time rule still untested: T-M1 = 0 with fewer than 5 qualifying cases")),
        "time rule needed, all 18 cases": [r["id"] for r in rows if r["time rule needed"]],
        "T-M2 verdicts (v0.1)": count(T, "v0.1 verdict (before)"),
        "T-M3 fixes (v0.1)": count(T, "v0.1 fix"),
        "T-M7 verdicts (v0.2)": count(T, "v0.2 verdict (before)"),
        "V-M1 verdicts (v0.2)": count(V, "v0.2 verdict (before)"),
        "V-M2 fixes (v0.2)": count(V, "v0.2 fix"),
        "V-M2 accepted (with or without assumptions)": f"{acc} of {len(V)} "
                                                       f"({acc} of {expressible} expressible)",
        "V-M2 on cases with v0.2 objects": {r["id"]: r["v0.2 fix"] for r in V if r["v0.2 objects used"]},
        "V-M4 verdicts (v0.1)": count(V, "v0.1 verdict (before)"),
        "V-M4 fixes (v0.1)": count(V, "v0.1 fix"),
        "V-M5 B0 flags any sink (before), all cases": sum(1 for r in rows if r["B0 flagged sinks (before)"]),
        "V-M5 B0 flags any sink (after), expressible fixes":
            f"{sum(1 for r in rows if r['B0 flagged sinks (after)'])} of "
            f"{sum(1 for r in rows if r['B0 flagged sinks (after)'] is not None)}",
    }
    with open(os.path.join(HERE, "results.json"), "w") as f:
        json.dump({"summary": summary, "cases": rows}, f, indent=1)
    print(json.dumps(summary, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
