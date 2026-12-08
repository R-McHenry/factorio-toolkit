"""fresh_vs_normal: a normal build against a fresh one, entity for entity (SPEC U1). Stdlib only.

    python tools/fresh_vs_normal.py [CASE ...] [--jobs N] [--json OUT] [--show N]

SPEC U1: "Reuse is invisible. A result taken from a store is identical to the result of computing
it fresh now. Any difference between a normal build and a fresh build is a bug." For each case of
``tools/build_cases.py`` (the examples under ``agent/docs/examples``, the bench designs of
``tools/route_bench.py``, ``games/nauvis``; a CASE is a full name, a bare name or a kind) this
builds three times in one scratch folder, each case in its own process:

1. ``first``: a normal build on what the case came with (nothing, for an example or a bench job;
   the committed ``.fkp`` files, for a game);
2. ``second``: a normal build again, on the first's history (its ``.fkp`` files, the net files in
   ``out/design``, the compile store in ``out/compiled``);
3. ``fresh``: ``fk build --fresh``, which reads none of that.

and compares every entity of every layout written (key, prototype, position, direction, attrs):
``second`` against ``fresh`` is U1 as written; ``first`` against ``fresh`` says whether a build
with no history is a fresh build (for a game it is not expected to be: the committed layouts are
history). One line per case, then the entities that differ, ``--show`` of them (default 6).

Exit status 0 when no case differs between ``second`` and ``fresh``, 1 otherwise; ``--json``
writes every difference.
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
    """One case's run -> {"codes", "secs", "entities", "second_vs_fresh", "first_vs_fresh",
    "first_vs_second"} (each a ``differences`` list), or {"error"}."""
    if "error" in got:
        return {"error": got["error"]}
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
    a = ap.parse_args(argv)
    names = build_cases.pick(a.cases)
    t0 = time.time()
    res = {}

    def said(case, got):
        j = res[case] = judge(got)
        if "error" in j:
            print(f"ERROR      {case}: {j['error'].strip().splitlines()[-1][:200]}", flush=True)
            return
        d = j["second_vs_fresh"]
        word = "identical" if not d else "DIFFERENT"
        print(f"{word:<10} {case}: {j['entities']} entities, codes {j['codes']}, "
              f"{j['secs']} s; second/fresh {len(d)}, first/fresh {len(j['first_vs_fresh'])}, "
              f"first/second {len(j['first_vs_second'])} differ", flush=True)

    build_cases.run_cases(names, a.jobs, echo=said)
    bad = [c for c in names if res[c].get("second_vs_fresh")]
    errs = [c for c in names if "error" in res[c]]
    first = [c for c in names if res[c].get("first_vs_fresh") and c not in bad]
    print()
    for c in names:
        j = res[c]
        for label in ("second_vs_fresh", "first_vs_fresh", "first_vs_second"):
            d = j.get(label) or []
            if not d:
                continue
            print(f"{c} {label.replace('_', ' ')}: {len(d)} entities differ ({kinds_of(d)})")
            for f, k, x, y in d[:a.show]:
                print(f"    {f} {k}\n        {label.split('_')[0]:<6} {x}\n        "
                      f"{label.split('_')[-1]:<6} {y}")
    print(f"\n{len(names)} cases in {time.time() - t0:.0f} s: "
          f"{len(names) - len(bad) - len(errs)} identical second/fresh, {len(bad)} different"
          + (f" ({', '.join(bad)})" if bad else "")
          + f", {len(errs)} errors; {len(first)} more differ first/fresh"
          + (f" ({', '.join(first)})" if first else ""))
    if a.json:
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump(res, fh, indent=1)
    return 1 if bad or errs else 0


if __name__ == "__main__":
    sys.exit(main())
