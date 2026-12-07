"""route_done: how far the router is from finished (router 5.0, the gate). Stdlib only.

    python tools/route_done.py                 # runs the tally and the bench, about 70 s
    python tools/route_done.py -v              # and every root, example and bridge by name
    python tools/route_done.py --bridges       # the bridge names alone (no run, under a second)
    python tools/route_done.py --tally T.json --bench B.json     # judge two runs already made

"Done" is four fixed targets (PLAN-ROUTER, "Changed 12-06 evening") and no bridge left. This
tool prints the distance to each as one whole number, 0 when the target is met:

1. **nets**: every tally net routes and passes the judge. The number is the nets of
   ``tools/route_engines.py``'s default set that failed and were not made to fail by their
   test (``ASKED_TO_FAIL``), plus the sources that did not build and the builds the rate judge
   could not read.
2. **router-bound**: router-bound shortfalls at zero or each one named. The number is the
   router-bound root shortfalls of the tally and of the bench (``tools/shortfall.py``: a root is
   a row that does not follow from another) that nobody has put a reason to (a net its test
   makes fail is not one). A reason is put
   by hand in ``tools/baselines/route_done-named.json`` ({"SOURCE#BUILD NET:ITEM": "why it
   stays"}; the file is not there until the first one is). Roots that name no element are
   printed apart: the classifier is meant to keep that at 0. So is the count of distinct
   connectors the roots name (one hand at capacity is often the root of several nets' rows).
3. **carriers**: carriers per example at or below 4.3.0. The number is the examples whose
   belts + underground ends + splitters are above the baseline's
   (``tools/baselines/route_engines-4.3.0-carriers.json``, made at ``cf7bdb6``). Inserters are
   no part of the number (the lead's reading, 12-07): they are printed apart, each rise beside
   the rate the example got before and gets now, since a route at full rate may need hands
   4.3.0 left out.
4. **bench**: the bench inside its budgets. The number is the jobs of ``tools/route_bench.py``
   that hit their budget or have a problem (a failed route, an open net, a judge or worker
   error), plus 1 when the whole bench ran past its own budget.

And **bridges**: the names of ``BRIDGES`` still defined anywhere in ``fkcore`` (the old engines
and the shims the finished router has no use for), found by reading the source, not importing.

The last line holds the five numbers and nothing that moves between two runs on one tree.

Exit status: 0 only when all four distances and the bridge count are 0 and the tool finished
inside ``BUDGET`` seconds; 1 when any is above 0; 2 when a run could not be made or read (a
crash, a timeout, no baseline); 3 when everything is 0 and only the time was over.
``--bridges`` exits 0 at count 0, else 1.
"""
from __future__ import annotations

import argparse
import ast
import glob
import json
import os
import subprocess
import sys
import tempfile
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

#: seconds the whole tool may take (chosen first; the tally is about 65 s of it, the bench runs
#: beside it)
BUDGET = 120.0
#: seconds either run may take before it is killed
RUN_BUDGET = 112.0
BASE = os.path.join(HERE, "baselines", "route_engines-4.3.0-carriers.json")
NAMED = os.path.join(HERE, "baselines", "route_done-named.json")

#: what the finished router has no use for. A plain name counts wherever in fkcore it is
#: defined (def, class or assignment, at any depth); ``module.name`` only at that module's top.
BRIDGES = ("_lane_na", "_lane_later", "_lanes_first", "_old_with_links", "_direct_rest",
           "_direct_claims", "_patch_net", "_Patch", "_widen", "_mark_m2m", "_tree_job",
           "_hub_job", "_hub_search", "TapSink", "DropSink", "LeftTap", "m2m.route", "_leave",
           "GROUP_BUDGET", "negotiate_on")

#: (source, net) of the tally that the test itself makes fail: not a distance
ASKED_TO_FAIL = {
    ("test_route.PatchTest.test_a_patch_that_cannot_be_laid_routes_the_net_again", "plates"),
    ("test_route.SmallTest.test_an_unreachable_net_fails_with_a_reason", "plate"),
    ("test_route_units.UnitsTest.test_a_world_net_never_lifts_a_module_it_only_runs_beside",
     "top"),
}


# -- bridges --------------------------------------------------------------------------------------
def _defs(tree):
    """(name, line, top level?) of every def, class and plain-name assignment in a module."""
    top = set(map(id, tree.body))
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            yield node.name, node.lineno, id(node) in top
        elif isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for t in targets:
                for n in ast.walk(t):
                    if isinstance(n, ast.Name):
                        yield n.id, node.lineno, id(node) in top


def bridges(root=ROOT):
    """{bridge name: ["fkcore/file.py:line", ...]} for the names of ``BRIDGES`` still defined."""
    plain = {b for b in BRIDGES if "." not in b}
    dotted = {tuple(b.split(".", 1)) for b in BRIDGES if "." in b}
    found = {}
    for path in sorted(glob.glob(os.path.join(root, "fkcore", "*.py"))):
        mod = os.path.splitext(os.path.basename(path))[0]
        with open(path, encoding="utf-8") as fh:
            tree = ast.parse(fh.read(), path)
        for name, line, top in _defs(tree):
            if name in plain:
                found.setdefault(name, []).append(f"fkcore/{mod}.py:{line}")
            elif top and (mod, name) in dotted:
                found.setdefault(f"{mod}.{name}", []).append(f"fkcore/{mod}.py:{line}")
    return {b: sorted(set(found[b])) for b in BRIDGES if b in found}


# -- the two runs ---------------------------------------------------------------------------------
def _run(script, args, out, log):
    """Run a tool of this folder to its ``--json out`` -> (seconds, error text or None)."""
    cmd = [sys.executable, os.path.join(HERE, script)] + args + ["--json", out]
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    t0 = time.perf_counter()
    try:
        with open(log, "w", encoding="utf-8") as fh:
            subprocess.run(cmd, cwd=ROOT, stdout=fh, stderr=subprocess.STDOUT,
                           stdin=subprocess.DEVNULL, timeout=RUN_BUDGET, creationflags=flags)
    except subprocess.TimeoutExpired:
        return time.perf_counter() - t0, f"{script} was still running at {RUN_BUDGET:g} s"
    secs = time.perf_counter() - t0
    if not os.path.exists(out):
        tail = ""
        try:
            with open(log, encoding="utf-8", errors="replace") as fh:
                tail = " | ".join(fh.read().strip().splitlines()[-3:])
        except OSError:
            pass
        return secs, f"{script} wrote no result: {tail[:300]}"
    return secs, None


def measure(tmp):
    """Run the tally and the bench side by side -> (tally, bench, {name: secs}, [error])."""
    res = {}

    def one(name, script, args):
        out = os.path.join(tmp, f"{name}.json")
        secs, err = _run(script, args, out, os.path.join(tmp, f"{name}.log"))
        data = None
        if err is None:
            with open(out, encoding="utf-8") as fh:
                data = json.load(fh)
        res[name] = (data, secs, err)

    threads = [threading.Thread(target=one, args=("tally", "route_engines.py",
                                                  ["--short", "--report-only"])),
               threading.Thread(target=one, args=("bench", "route_bench.py",
                                                  ["--report-only"]))]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    errs = [res[n][2] for n in ("tally", "bench") if res[n][2]]
    return res["tally"][0], res["bench"][0], {n: round(res[n][1], 1) for n in res}, errs


# -- the four distances ---------------------------------------------------------------------------
def nets_distance(tally):
    """Target 1 -> {n, of, failed: [text], asked: n, problems: [source], unread: [build]}."""
    failed, asked = [], 0
    for n in tally["nets"]:
        if n["outcome"] == "routed":
            continue
        if (n["source"], n["net"]) in ASKED_TO_FAIL:
            asked += 1
            continue
        failed.append(f"{n['source']}#{n['build']} {n['net']}: {str(n.get('why', ''))[:120]}")
    problems = [f"{s['source']}: {s.get('result', '?')}" for s in tally.get("sources", [])
                if s.get("problem")]
    unread = [f"{f['source']}#{f['build']}: {f['error'][:120]}" for f in tally.get("short") or []
              if f.get("error")]
    return {"n": len(failed) + len(problems) + len(unread), "of": len(tally["nets"]),
            "failed": failed, "asked": asked, "problems": problems, "unread": unread}


def roots_distance(tally, bench, named):
    """Target 2 -> {n, tally, bench, named, unnamed, elements, roots: [{id, text, element,
    named}]}. ``elements``: the distinct connectors the roots name (one hand at capacity is
    often the root of several nets' rows)."""
    sys.path.insert(0, HERE)
    import shortfall
    roots = []

    def take(rid, r, where):
        if shortfall.reason_of(r) != "router" or shortfall.follows(r):
            return                        # design or accepted by the ladder: no router root
        roots.append({"id": rid, "where": where, "text": shortfall.line(r),
                      "element": bool(shortfall.named(r)), "named": named.get(rid),
                      "ladder": (r.get("ladder") or {}).get("text"),
                      "at": (rid.rsplit(" ", 1)[0], (r.get("binding") or {}).get("key") or rid)})

    for f in tally.get("short") or []:
        for r in f.get("rows") or []:
            if r.get("by") == "not routed" and (f["source"], r["net"]) in ASKED_TO_FAIL:
                continue                  # the net its test makes fail: target 1 leaves it out
            take(f"{f['source']}#{f['build']} {r['net']}:{r['item']}", r, "tally")
    for j in bench.get("jobs") or []:
        for r in j.get("short") or []:
            if "error" not in r:
                take(f"bench:{j['job']} {r['net']}:{r['item']}", r, "bench")
    return {"n": sum(1 for r in roots if not r["named"]),
            "tally": sum(1 for r in roots if r["where"] == "tally"),
            "bench": sum(1 for r in roots if r["where"] == "bench"),
            "named": sum(1 for r in roots if r["named"]),
            "unnamed": sum(1 for r in roots if not r["element"]),
            "elements": len({r.pop("at") for r in roots}),
            "stale": sorted(set(named) - {r["id"] for r in roots}), "roots": roots}


def carriers_distance(base, tally, echo):
    """Target 3 -> {n, of, over: [example], more, hands_up: [example], alone: [source]}."""
    sys.path.insert(0, HERE)
    import route_engines
    out = route_engines.carriers_report(base, tally, echo=echo)
    _rows, alone = route_engines.carriers_against(base, tally)
    return {"n": len(out["over"]) + sum(1 for _s, side in alone if side == "base"),
            "of": out["of"], "over": out["over"], "more": out["more"],
            "hands_up": out["hands_up"], "alone": [f"{s} ({side} only)" for s, side in alone],
            "base": base.get("head", "?")}


def bench_distance(bench):
    """Target 4 -> {n, of, late: [job], problems: [text], secs, budget, over}."""
    sys.path.insert(0, HERE)
    import route_bench
    jobs = bench.get("jobs") or []
    problems = route_bench.problems(jobs)
    bad = {p.split(":", 1)[0] for p in problems}
    late = [j["job"] for j in jobs if j.get("outcome") != "TIMEOUT" and j.get("job") not in bad
            and j.get("secs", 0) > j.get("budget", float("inf"))]
    over = bench.get("secs", 0) > bench.get("budget", float("inf"))
    return {"n": len(bad) + len(late) + (1 if over else 0), "of": len(jobs), "late": late,
            "problems": problems, "secs": bench.get("secs"), "budget": bench.get("budget"),
            "over": over}


# -- the report -----------------------------------------------------------------------------------
def report(tally, bench, base, named, verbose=False, echo=print):
    quiet = (lambda *_a, **_k: None)
    n1 = nets_distance(tally)
    echo(f"1. nets          {n1['n']:>4}   {n1['of'] - len(n1['failed']) - n1['asked']} of "
         f"{n1['of']} tally nets routed; {n1['asked']} made to fail by their tests"
         + (f"; {len(n1['problems'])} sources did not build" if n1["problems"] else "")
         + (f"; {len(n1['unread'])} builds the judge could not read" if n1["unread"] else ""))
    for t in n1["failed"] + n1["problems"] + n1["unread"]:
        echo(f"     {t}")
    n2 = roots_distance(tally, bench, named)
    echo(f"2. router-bound  {n2['n']:>4}   {n2['tally']} roots in the tally, {n2['bench']} in "
         f"the bench, at {n2['elements']} places; {n2['named']} with a reason put to them; "
         f"{n2['unnamed']} that name no element")
    for r in n2["roots"]:
        if verbose or not r["element"]:
            echo(f"     {r['id'].rsplit(' ', 1)[0]}: {r['text'][:230]}"
                 + (f"  [named: {r['named']}]" if r["named"] else ""))
    for rid in n2["stale"]:
        echo(f"     a reason is put to {rid}, which is no router-bound root now")
    if verbose:
        echo("")
    n3 = carriers_distance(base, tally, echo if verbose else quiet)
    echo(f"3. carriers      {n3['n']:>4}   of {n3['of']} examples above {n3['base']} in belts, "
         f"underground ends and splitters ({n3['more']} carriers more)"
         + (f": {', '.join(n3['over'])}" if n3["over"] else "")
         + f"; inserters up in {len(n3['hands_up'])}"
         + (f" ({', '.join(n3['hands_up'])}; -v prints the rates)" if n3["hands_up"] else ""))
    for t in n3["alone"]:
        echo(f"     {t}")
    n4 = bench_distance(bench)
    echo(f"4. bench         {n4['n']:>4}   of {n4['of']} jobs outside their budget or with a "
         f"problem; the bench took {n4['secs']} s of {n4['budget']:g}"
         + (" (over)" if n4["over"] else ""))
    for t in n4["problems"] + [f"{j}: past its budget" for j in n4["late"]]:
        echo(f"     {t}")
    return {"nets": n1, "router": n2, "carriers": n3, "bench": n4}


def bridge_report(verbose, echo=print):
    left = bridges()
    echo(f"   bridges       {len(left):>4}   of {len(BRIDGES)} names still defined in fkcore"
         + (": " + ", ".join(left) if left and not verbose else ""))
    if verbose:
        for name, where in left.items():
            echo(f"     {name}: {', '.join(where)}")
    return left


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--tally", metavar="T.json", help="a route_engines.py --short run to judge "
                    "in place of a new one (with --bench)")
    ap.add_argument("--bench", metavar="B.json", help="a route_bench.py run to judge")
    ap.add_argument("--base", default=BASE, help="the carriers baseline (default: 4.3.0's)")
    ap.add_argument("--named", default=NAMED, help="the reasons put to router-bound roots")
    ap.add_argument("--bridges", action="store_true", help="the bridge names alone")
    ap.add_argument("--json", help="write the distances here")
    ap.add_argument("--keep", metavar="DIR", help="keep the two runs' JSON and logs here")
    ap.add_argument("-v", "--verbose", action="store_true")
    a = ap.parse_args(argv)
    if a.bridges:
        return 1 if bridge_report(True) else 0
    if bool(a.tally) != bool(a.bench):
        ap.error("--tally and --bench go together")
    t0 = time.perf_counter()
    sys.path.insert(0, HERE)
    from route_engines import head
    try:
        with open(a.base, encoding="utf-8") as fh:
            base = json.load(fh)
    except OSError as exc:
        print(f"route_done: no carriers baseline: {exc}")
        return 2
    if base.get("carriers") is None:
        print(f"route_done: {a.base} holds no carrier counts")
        return 2
    named = {}
    if os.path.exists(a.named):
        with open(a.named, encoding="utf-8") as fh:
            named = json.load(fh)
    secs = {}
    if a.tally:
        with open(a.tally, encoding="utf-8") as fa, open(a.bench, encoding="utf-8") as fb:
            tally, bench = json.load(fa), json.load(fb)
        print(f"route_done: judging {a.tally} ({tally.get('head', '?')}) and {a.bench} "
              f"({bench.get('head', '?')})")
    else:
        print(f"route_done: {head()}; the tally and the bench, side by side (about 70 s)")
        with tempfile.TemporaryDirectory(prefix="route_done-") as tmp:
            where = a.keep or tmp
            os.makedirs(where, exist_ok=True)
            tally, bench, secs, errs = measure(where)
        if errs:
            for e in errs:
                print(f"route_done: {e}")
            return 2
    if tally.get("short") is None or tally.get("carriers") is None:
        print("route_done: the tally run has no shortfalls or no carrier counts (run it with "
              "--short, at version 2)")
        return 2
    out = report(tally, bench, base, named, a.verbose)
    left = bridge_report(a.verbose)
    total = round(time.perf_counter() - t0, 1)
    late = not a.tally and total > BUDGET
    nums = {k: out[k]["n"] for k in ("nets", "router", "carriers", "bench")}
    done = not any(nums.values()) and not left
    if secs:
        print(f"\n{total} s of {BUDGET:g} (the tally {secs.get('tally')} s, the bench "
              f"{secs.get('bench')} s)" + (": over its budget" if late else ""))
    print(f"\nroute_done: nets {nums['nets']}, router-bound {nums['router']}, carriers "
          f"{nums['carriers']}, bench {nums['bench']}; bridges {len(left)}"
          + (": done" if done else ": not done"))
    if a.json:
        data = {"tool": "route_done", "version": 1, "head": tally.get("head", "?"),
                "date": time.strftime("%Y-%m-%d %H:%M"), "secs": total, "distances": nums,
                "bridges": left, "done": done, "detail": out}
        with open(a.json, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(data, fh, indent=1, sort_keys=True)
            fh.write("\n")
        print(f"wrote {a.json}")
    if not done:
        return 1
    return 3 if late else 0


if __name__ == "__main__":
    sys.exit(main())
