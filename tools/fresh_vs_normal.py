"""fresh_vs_normal: is reuse invisible (SPEC U1)? Builds compared entity for entity. Stdlib only.

    python tools/fresh_vs_normal.py [CASE ...] [--jobs N] [--json OUT] [--show N]
    python tools/fresh_vs_normal.py --no-history [CASE ...]

SPEC U1: "Reuse is invisible. A result taken from a store is identical to the result of computing
it fresh now. Any difference between a normal build and a fresh build is a bug." Each case of
``tools/build_cases.py`` (the examples under ``agent/docs/examples``, the bench designs of
``tools/route_bench.py``, ``games/nauvis``; a CASE is a full name, a bare name or a kind) is built
in a process of its own, and every entity of every layout written is compared (key, prototype,
position, direction, attrs).

**The default mode: stores empty against stores warm.** The committed layouts (the ``.fkp``
files beside the source) are an input of the build, like the source; what is reused is what
``out/`` holds (the compile store, the nets' files, the failure memo). The same sources and the
same committed layouts are built twice (``build_cases.run_case_stores``):

1. ``cold``: with ``out/`` removed;
2. ``warm``: after a build has filled ``out/`` and the ``.fkp`` files have been put back as the
   case came with them.

Any entity that differs between the two is a U1 finding.

**--no-history: a build on its history against ``fk build --fresh``.** Three builds in one
folder: ``first`` (on what the case came with), ``second`` (again, on the first's ``.fkp``
files and stores), ``fresh`` (``--fresh``: none of that is read). ``second`` against ``fresh``
is U1 read as "the committed layouts are a store too"; a game with committed routes differs
there by design (its routes are pinned).

One line per case, then the entities that differ, ``--show`` of them (default 6). Exit status 0
when no case differs (``cold``/``warm``, or ``second``/``fresh``), 1 otherwise; ``--json`` writes
every difference.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_cases  # noqa: E402


def differences(a, b):
    """The entities that differ between two ``build_cases.entities`` reads:
    [(file, key, row in a or None, row in b or None)]."""
    out = []
    for f in sorted(set(a) | set(b)):
        ea, eb = a.get(f, {}), b.get(f, {})
        for k in sorted(set(ea) | set(eb)):
            if ea.get(k) != eb.get(k):
                out.append((f, k, ea.get(k), eb.get(k)))
    return out


def judge(got):
    """One case's run -> a dict of ``differences`` lists by the pair compared, with "codes",
    "secs", "entities"; or {"error"}. A ``run_case_stores`` result gives "cold_vs_warm"; a
    ``run_case`` result "second_vs_fresh", "first_vs_fresh", "first_vs_second"."""
    if "error" in got:
        return {"error": got["error"]}
    if "cold" in got:
        ents = {b: got[b]["entities"] for b in ("cold", "warm")}
        return {"codes": [got[b]["code"] for b in ("cold", "warm")],
                "secs": [got[b]["secs"] for b in ("cold", "warm")],
                "entities": sum(len(v) for v in ents["cold"].values()),
                "cold_vs_warm": differences(ents["cold"], ents["warm"])}
    ents = {b: got[b]["entities"] for b in ("first", "second", "fresh")}
    return {"codes": [got[b]["code"] for b in ("first", "second", "fresh")],
            "secs": [got[b]["secs"] for b in ("first", "second", "fresh")],
            "entities": sum(len(v) for v in ents["fresh"].values()),
            "second_vs_fresh": differences(ents["second"], ents["fresh"]),
            "first_vs_fresh": differences(ents["first"], ents["fresh"]),
            "first_vs_second": differences(ents["first"], ents["second"])}


def kinds_of(diffs):
    """A short count of what differs: by the first path part of the key (``~net`` routes,
    ``power`` poles, an instance) and how (moved, only in one)."""
    n = {}
    for _f, k, a, b in diffs:
        head = "route" if k.startswith("~") else k.split("/")[0]
        how = "changed" if a and b else "only-first" if a else "only-second"
        n[(head, how)] = n.get((head, how), 0) + 1
    return ", ".join(f"{c} {h} {how}" for (h, how), c in sorted(n.items(), key=lambda kv: -kv[1])[:5])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cases", nargs="*")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--json")
    ap.add_argument("--show", type=int, default=6)
    ap.add_argument("--no-history", action="store_true",
                    help="a build on its history against fk build --fresh")
    a = ap.parse_args(argv)
    names = build_cases.pick(a.cases)
    main_pair = "second_vs_fresh" if a.no_history else "cold_vs_warm"
    pairs = (("second_vs_fresh", "first_vs_fresh", "first_vs_second") if a.no_history
             else ("cold_vs_warm",))
    t0 = time.time()
    res = {}

    def said(case, got):
        j = res[case] = judge(got)
        if "error" in j:
            print(f"ERROR      {case}: {j['error'].strip().splitlines()[-1][:200]}", flush=True)
            return
        word = "identical" if not j[main_pair] else "DIFFERENT"
        print(f"{word:<10} {case}: {j['entities']} entities, codes {j['codes']}, "
              f"{j['secs']} s; " + ", ".join(f"{p.replace('_vs_', '/')} {len(j[p])}"
                                             for p in pairs) + " differ", flush=True)

    build_cases.run_cases(names, a.jobs, echo=said,
                          mode="history" if a.no_history else "stores")
    bad = [c for c in names if res[c].get(main_pair)]
    errs = [c for c in names if "error" in res[c]]
    first = [c for c in names if res[c].get("first_vs_fresh") and c not in bad]
    print()
    for c in names:
        j = res[c]
        for label in pairs:
            d = j.get(label) or []
            if not d:
                continue
            print(f"{c} {label.replace('_', ' ')}: {len(d)} entities differ ({kinds_of(d)})")
            for f, k, x, y in d[:a.show]:
                print(f"    {f} {k}\n        {label.split('_')[0]:<6} {x}\n        "
                      f"{label.split('_')[-1]:<6} {y}")
    print(f"\n{len(names)} cases in {time.time() - t0:.0f} s: "
          f"{len(names) - len(bad) - len(errs)} identical {main_pair.replace('_vs_', '/')}, "
          f"{len(bad)} different" + (f" ({', '.join(bad)})" if bad else "")
          + f", {len(errs)} errors"
          + (f"; {len(first)} more differ first/fresh"
             + (f" ({', '.join(first)})" if first else "") if a.no_history else ""))
    if a.json:
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump(res, fh, indent=1)
    return 1 if bad or errs else 0


if __name__ == "__main__":
    sys.exit(main())
