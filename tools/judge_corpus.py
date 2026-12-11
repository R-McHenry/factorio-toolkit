"""judge_corpus: the corpus's stored layouts through the one judge (``steps.judge``), each graded
against its design's own ask table (``steps.asks``), beside the corpus's asks.json and the
oracle's record where the entry has one.

    python tools/judge_corpus.py [NAME ...] [--nets] [--rows] [--json]

A line an entry: the verdict, the classes of its nets, how many consumer ends the table and
asks.json both rate and how many of those figures differ, and how many graded consumer ends are
more than 5% from the oracle's measurement (admitted.json, else oracle-last.json, when it is of
this layout). Reads only; starts no game."""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import corpus as C  # noqa: E402
from fkcore import fkp, steps  # noqa: E402
from fkcore.catalog import Catalog  # noqa: E402


def one(e, cat):
    lay = fkp.load(e.path("layout.fkp"))
    flat = C.elaborate(e, cat, layout=lay)
    table = steps.asks(flat, cat)
    hand, bulk = C.force_hands(e)
    j = steps.judge(flat, lay, cat, table, force=steps.Force(hand, bulk))
    names = C.end_names(flat)
    rated = differ = 0
    for r in j.rows:
        a = e.ends.get(names.get(r.end, r.end))
        if r.role != "consumer" or a is None or a.get("item") != r.item:
            continue
        if a.get("rate") is None and r.asked is None:
            continue
        rated += 1
        if a.get("rate") is None or r.asked is None or abs(a["rate"] - r.asked) > 1e-6 * a["rate"]:
            differ += 1
    adm = e.admitted or e.json("oracle-last.json")
    if adm and adm.get("layout_sha256") != C.sha256(e.path("layout.fkp")):
        adm = None
    gaps = seen = 0
    if adm:
        got = {d["end"]: d["got"] for d in map(C.oracle_row, adm.get("rows", []))}
        for r in j.rows:
            o = got.get(names.get(r.end, r.end))
            if r.role != "consumer" or o is None or r.got is None:
                continue
            seen += 1
            # C5 (fkcore/tolerances.py JUDGE): the judge's figure capped at the ask, as
            # ``corpus.py judge`` compares it
            gaps += C.judge_gap(r.asked, r.got, o) > C.JUDGE_TOL
    return {"entry": e.name, "verdict": j.verdict.line, "complete": j.verdict.complete,
            "nets": {n: [x.status, x.cls, x.why] for n, x in j.nets.items()},
            "findings": sorted({c.code for c in table.checks}),
            "table_vs_asks_json": [differ, rated],
            "oracle": None if not adm else {"admitted": bool(e.admitted), "ends": seen,
                                            "gaps": int(gaps)},
            "rows": [[r.net, r.end, r.role, r.item, r.asked, r.got, r.met, r.why]
                     for r in j.rows]}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    as_json, rows, show = "--json" in argv, "--rows" in argv, "--nets" in argv
    which = [a for a in argv if not a.startswith("--")]
    cat = Catalog.load()
    out = []
    for e in C.entries(which="all"):
        if (which and e.name not in which) or not e.has("layout.fkp"):
            continue
        try:
            out.append(one(e, cat))
        except Exception as exc:                # noqa: BLE001 - one entry's error is its line
            out.append({"entry": e.name, "error": f"{type(exc).__name__}: {exc}"})
    if as_json:
        print(json.dumps(out, indent=1))
        return 0
    tally = {}
    for o in out:
        if "error" in o:
            print(f"{o['entry']:<22} ERROR {o['error']}")
            continue
        for _s, c, _w in o["nets"].values():
            tally[c or _s] = tally.get(c or _s, 0) + 1
        orc = o["oracle"]
        d, n = o["table_vs_asks_json"]
        print(f"{o['entry']:<22} {o['verdict']}; table against asks.json: {d} of {n} differ; "
              + ("no oracle record" if orc is None else
                 f"oracle ({'admitted' if orc['admitted'] else 'not admitted'}): "
                 f"{orc['gaps']} of {orc['ends']} ends over {C.JUDGE_TOL:.0%}")
              + (f"; {', '.join(o['findings'])}" if o["findings"] else ""))
        for net, (s, c, w) in o["nets"].items():
            if s != "complete" and show:
                print(f"    net {net}: {c or s}: {w}"[:230])
        if rows:
            for r in o["rows"]:
                print("      " + " ".join(str(x) for x in r))
    print(f"{len(out)} entries; "
          f"{sum(1 for o in out if o.get('complete'))} complete; nets: "
          + ", ".join(f"{k} {v}" for k, v in sorted(tally.items())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
