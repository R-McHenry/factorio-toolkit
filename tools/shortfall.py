"""shortfall: is a rate shortfall the design's or the router's? (5.0, the bench's ``--short``).

The judge and the classifier are ``fkcore.flowcut`` (5.0, W7: the unit judge). This file is
what the tools call: ``analyse`` gives a layout's shortfalls as rows, each made from a
``flowcut.Short`` (``Short.row``), and the names the bench and the tally read (``design_asks``,
``short_of``, ``line``, ``headline``) are flowcut's own.

Run it to check the unit judge against the whole-layout judge on the bench's jobs::

    python tools/shortfall.py                 # every bench job
    python tools/shortfall.py mall_cell -v    # one job, its rows and its cuts

Per job it routes the job, judges the whole layout (``routed.solve`` over every entity, as the
bench does), then judges each unit on its own (``flowcut.judge_unit``: the top level "", and
every sealed module, each over its own entities with its ports and the ports of the units
sealed inside it as the boundary) and compares the rows:

- a job with no sealed module has one unit, the top level, and no boundary: its rows must be
  the whole layout's, field for field;
- with sealed modules, the top level judged with everything inside it (``inner=True``) must
  again be the whole layout's rows field for field, and each unit's own rows must be the whole
  layout's rows of that unit's nets by net, item, asked, got, verdict and what binds (its
  bounds are cut in its own frame, so their numbers may differ; ``-v`` prints them).

It prints each judge's time (the best of ``--repeat`` runs; the design's rate model is solved
once per job and handed to every judge, so the times are the judge's own) and exits 1 when any
row differs.
"""
from __future__ import annotations

import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from fkcore import flowcut                                          # noqa: E402
from fkcore.flowcut import (FOLLOW, INF, SLACK, Short, bounds, cut,  # noqa: E402,F401
                            design_asks, follows, headline, headline_text, is_short,
                            judge_unit, line, named, reason_of, short_of,
                            short_rows)


def analyse(flat, lay, cat, rr=None, checks=None, bounds=None, name=None, margin=4, failed=None):
    """-> [row] of every shortfall of a routed layout, classified (``flowcut``'s doc): the
    ``Short``s of the whole layout's judge, each as its row. ``failed``: {net: why} the router
    failed (``RouteResult.failed``); a short row of such a net says so."""
    judge = judge_unit(flat, lay, cat, None, None, bounds=bounds, margin=margin, failed=failed,
                       name=name, rr=rr, checks=checks)
    return [s.row for s in judge.shorts if s.port is None]


# -- the check: unit judge against whole-layout judge, on the bench's jobs -------------------------
_SAME = ("net", "item", "basis", "asked", "got", "verdict", "by")


def _best(fn, repeat):
    best, out = None, None
    for _ in range(max(1, repeat)):
        t0 = time.perf_counter()
        out = fn()
        dt = time.perf_counter() - t0
        best = dt if best is None else min(best, dt)
    return best, out


def check_job(job, cat, repeat=3, verbose=False, echo=print):
    """Route one bench job and compare its judges -> {job, whole_ms, units: [{unit, ms,
    classify_ms, rows, same}], differs: [text]}."""
    from fkcore import centres, expand, lang, rates, route, routed
    from fkcore.elaborate import elaborate
    f = lang.parse(job.text, f"{job.name}.fk")
    flat = elaborate(f, dict(f.modules), cat, job.name)
    lay, _notes = expand.expand_factory(flat, cat)
    r = route.route_layout(flat, centres.enter(lay, cat), cat, bounds=job.bounds)
    lay = r.layout
    model = rates.solve(flat)       # the design's rates: one per netlist, as a caller has it

    def whole():
        rr = routed.solve(flat, lay, cat, model)
        _lines, checks = routed.report(rr, job.name)
        return analyse(flat, lay, cat, rr=rr, checks=checks, bounds=job.bounds,
                       failed=r.failed)
    t_whole, rows = _best(whole, repeat)
    out = {"job": job.name, "whole_ms": round(t_whole * 1e3, 1), "units": [], "differs": []}
    if flat.sealed:                 # one judge: the top level with everything inside it
        deep = judge_unit(flat, lay, cat, None, "", inner=True, name=job.name, failed=r.failed,
                          bounds=job.bounds).rows
        if deep != rows:
            out["differs"].append(f"{job.name} top level with every unit inside: "
                                  f"{len(deep)} rows against {len(rows)}")
            out["differs"] += [f"  unit : {line(x)}" for x in deep if x not in rows]
            out["differs"] += [f"  whole: {line(x)}" for x in rows if x not in deep]
    for unit in [""] + sorted(flat.sealed):
        def one(unit=unit):
            return judge_unit(flat, lay, cat, None, unit, name=job.name, failed=r.failed,
                              bounds=job.bounds if not unit else None, model=model)
        t_unit, judge = _best(one, repeat)
        t0 = time.perf_counter()
        mine = judge.rows
        t_class = time.perf_counter() - t0
        if flat.sealed:
            theirs = [x for x in rows if x["net"] in judge.nets or
                      (x["basis"] == "port" and x["net"][5:] in (judge.rr.ports or {}))]
            a = [tuple(x.get(k) for k in _SAME) for x in mine]
            b = [tuple(x.get(k) for k in _SAME) for x in theirs]
        else:
            theirs, a, b = rows, mine, rows
        same = a == b
        if not same:
            out["differs"].append(f"{job.name} unit {unit or '(top)'}: {len(mine)} rows against "
                                  f"{len(theirs)}")
            for x, t in zip(mine, a):
                if t not in b:
                    out["differs"].append(f"  unit : {line(x)}")
            for x, t in zip(theirs, b):
                if t not in a:
                    out["differs"].append(f"  whole: {line(x)}")
        out["units"].append({"unit": unit, "ms": round(t_unit * 1e3, 1),
                             "classify_ms": round(t_class * 1e3, 1), "rows": len(mine),
                             "ents": len(judge.rr.lay.entities),
                             "ports": len(judge.port_rows), "same": same})
        if verbose:
            echo(f"    unit {unit or '(top)'}: {t_unit * 1e3:.1f} ms, {len(mine)} rows, "
                 f"{len(judge.port_rows)} boundary rows")
            for s in judge.shorts:
                echo(f"      {s.text}")
                if not s.follows and not s.via:
                    for el in cut(judge, s.net, s.item)[:3]:
                        echo(f"        cut: {el.kind} {el.node[0]}"
                             f"{'.' + el.node[1] if el.node[1] else ''} @{el.tile} asked "
                             f"{el.asked:.2f} carries {el.carries:.2f} ({el.why}; {el.own})")
                    b = bounds(judge, s.net, s.item)
                    echo("        bounds: " + ", ".join(
                        f"{k} {'inf' if v == INF else f'{v:.2f}'}" for k, v in b.items())
                        + f" of {b.asked:.2f}" + (f"; binds: {b.binding}" if b.binding else ""))
    return out


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="the unit judge against the whole-layout judge, "
                                 "on the bench's jobs")
    ap.add_argument("jobs", nargs="*")
    ap.add_argument("-v", "--verbose", action="store_true", help="each unit's rows and cuts")
    ap.add_argument("--repeat", type=int, default=3, help="time each judge this often, keep "
                    "the best (default 3)")
    a = ap.parse_args(argv)
    sys.path.insert(0, HERE)
    import route_bench
    from fkcore.catalog import Catalog
    cat = Catalog.load()
    names = {j.name for j in route_bench.JOBS}
    unknown = [n for n in a.jobs if n not in names]
    if unknown:
        ap.error(f"no job {', '.join(unknown)}")
    bad, slow = [], []
    print(f"{'job':<18} {'whole':>8}  units (ms to judge; the top level first)")
    for job in route_bench.JOBS:
        if a.jobs and job.name not in a.jobs:
            continue
        res = check_job(job, cat, a.repeat, a.verbose)
        units = res["units"]
        top, rest = units[0], units[1:]
        tail = f"top {top['ms']:.1f}"
        if rest:
            tail += (f"; {len(rest)} sealed: worst {max(u['ms'] for u in rest):.1f}, "
                     f"sum {sum(u['ms'] for u in rest):.1f}")
        tail += f"; rows {top['rows']}" + ("" if all(u["same"] for u in units) else "  DIFFERS")
        print(f"{res['job']:<18} {res['whole_ms']:>6.1f}ms  {tail}")
        bad += res["differs"]
        limit = 500.0 if job.name == "mall_cell" else 50.0
        worst = max(u["ms"] for u in units)
        if worst > limit:
            slow.append(f"{job.name}: {worst:.1f} ms (the limit {limit:g})")
    for b in bad:
        print(b)
    print(f"\n{'0 rows differ' if not bad else 'rows differ'}; "
          + (f"over the time limit: {'; '.join(slow)}" if slow else "every unit judge inside "
             "its time (50 ms; mall_cell 500 ms)"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
