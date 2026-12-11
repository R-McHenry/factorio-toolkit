"""fuzz_bench: the review's 190 fuzz designs (``tools/fuzz/f1.json`` to ``f4.json``, 40 + 60 + 50 +
40), each routed and graded with a toolkit, one json line a design; and the table that compares two
such runs (``assessment-20261206\\COMPARE.md`` was made this way, as ``fuzz_worker.py``).

    python tools/fuzz_bench.py run OUT_DIR [--root ROOT] [--sets f1,f2,f3,f4] [--limit 300]
                                          [--first N]
    python tools/fuzz_bench.py table DIR [DIR_B]

``run`` routes each design with the toolkit at ``ROOT`` (default: this checkout; another tree, a
worktree of an older commit with its own kernel built, gives the before column) in one process
at a time, one design after another, and writes ``OUT_DIR/<set>.jsonl``. A design that runs past
``--limit`` seconds gets a ``TIMEOUT`` line and the run goes on with the next one. ``--first N``:
the first N designs of each set only.

A line: ``i``, ``name``, ``secs`` (the route step alone), ``outcome`` (routed, failed, ERROR or
TIMEOUT), ``failed`` {net: why}, ``hash`` (of every entity), ``n`` (the carriers: belt, ug,
split, ins, other), ``open`` and ``leaks`` (``connect``), ``checks`` (``routed.notes``, the rate prediction's notes), ``rates``
{"net:item": [asked, got]} (``routed.solve`` and ``shortfall.design_asks``: the review's basis,
so the figures compare with COMPARE.md's), ``shorts``; and where the toolkit has the 5.0 judge,
``verdict`` (its line) and ``classes`` {class: nets}.

``table`` prints COMPARE.md's measures for one run or two side by side: designs routed whole,
nets failed, share of the asked rate delivered (got, capped at asked, over asked), designs at full
rate (every net's got at least its ask; and at 99%, SPEC A7), nets at zero, carriers, inserters,
the checks, and seconds; then per set, and per design the time ratio of B over A.
"""
import argparse
import glob
import hashlib
import json
import os
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SETS = ("f1", "f2", "f3", "f4")


def _tolerances():
    """This checkout's fkcore/tolerances.py, read as a file: ``run`` imports fkcore from the
    ``--root`` it is given, which may be another checkout (as ``corpus._tolerances``)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "_fk_tolerances", os.path.join(ROOT, "fkcore", "tolerances.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


#: A7: an ask is met at this share of it
ASK = _tolerances().ASK
NOWIN = getattr(subprocess, "CREATE_NO_WINDOW", 0)


# -- one design ------------------------------------------------------------------------------------
def one(d, cat, mods):
    """Route and grade one design ({name, text}) -> its line (a dict, without ``i``)."""
    connect, expand, lang, route, routed, elaborate, shortfall, steps = mods
    res = {"name": d["name"]}
    try:
        t0 = time.perf_counter()
        f = lang.parse(d["text"], d["name"] + ".fk")
        flat = elaborate(f, dict(f.modules), cat, d["name"])
        lay, _n = expand.expand_factory(flat, cat)
        b = tuple(d["bounds"]) if d.get("bounds") else None
        # (5.2.1: ``FK_FUZZ_COST``, a ``route --cost`` spec for every design: ``carry=off`` for
        # the column without the hands as carriers)
        r = steps.route(flat, lay, cat, bounds=b,
                        costs=os.environ.get("FK_FUZZ_COST") or None)
        res["secs"] = round(time.perf_counter() - t0, 3)
        res["failed"] = {n: str(w)[:200] for n, w in r.failed.items()}
        res["outcome"] = "routed" if not r.failed else "failed"
        # each entity by its origin cell and direction
        lines = sorted(f"{k} {name} {x} {y} {d} {sorted(attrs.items())}"
                       for k, name, x, y, d, attrs in r.layout.rows())
        res["hash"] = hashlib.sha1("\n".join(lines).encode()).hexdigest()[:10]
        res["n"] = {}
        for k, e in r.layout.entities.items():
            if k.startswith("~"):
                kind = ("ug" if "underground" in e.name else "belt" if "transport-belt" in e.name
                        else "split" if "splitter" in e.name else "ins" if "inserter" in e.name
                        else "other")
                res["n"][kind] = res["n"].get(kind, 0) + 1
        rep = steps.connect_layout(r.layout, cat, connect.endpoints(flat), route._ports(flat))
        res["open"] = sorted(n for n, x in rep.nets.items() if x.status != "connected")
        res["leaks"] = [str(x)[:160] for x in rep.leaks]
        try:
            rr = steps.routed_rates(flat, r.layout, cat)
            checks = routed.notes(rr, d["name"])       # the rate prediction's notes
            res["checks"] = sorted(f"{c.code} {c.where}: {c.msg}"[:240] for c in checks)
            rates = {}
            for net in flat.nets:
                for item in flat.nets[net].items:
                    per = shortfall.design_asks(flat, rr, net, item, cat)
                    if not per:
                        continue
                    a = sum(x for _k, x, _g in per)
                    g = sum(x for _k, _a, x in per)
                    rates[f"{net}:{item}"] = [round(a, 3) if a != float("inf") else "inf",
                                              round(g, 3)]
            res["rates"] = rates
        except Exception as exc:                                    # noqa: BLE001 - recorded
            res["judge_error"] = f"{type(exc).__name__}: {str(exc)[:200]}"
        if hasattr(steps, "judge"):
            try:
                j = steps.judge(flat, r.layout, cat, steps.asks(flat, cat), failed=r.failed)
                res["verdict"] = j.verdict.line
                classes = {}
                for jn in j.nets.values():
                    if jn.status != "complete":
                        key = jn.cls or jn.status
                        classes[key] = classes.get(key, 0) + 1
                res["classes"] = classes
            except Exception as exc:                                # noqa: BLE001 - recorded
                res["verdict_error"] = f"{type(exc).__name__}: {str(exc)[:200]}"
        sh = getattr(r, "shorts", None) or []
        res["shorts"] = ({k: str(v)[:300] for k, v in list(sh.items())[:6]}
                         if isinstance(sh, dict) else [str(s)[:300] for s in sh][:6])
    except Exception as exc:                                        # noqa: BLE001 - recorded
        import traceback
        res["outcome"] = "ERROR"
        res["error"] = f"{type(exc).__name__}: {str(exc)[:300]}"
        res["tb"] = traceback.format_exc()[-900:]
    return res


def worker(root, designs, out, start, limit, count):
    """Route designs ``start`` .. ``count`` of ``designs`` with the toolkit at ``root``, appending
    to ``out``; one past ``limit`` seconds writes TIMEOUT and ends the process with 9."""
    sys.path.insert(0, root)
    sys.path.insert(1, os.path.join(root, "tools"))
    sys.dont_write_bytecode = True
    from fkcore import connect, expand, lang, route, routed
    from fkcore.catalog import Catalog
    from fkcore.elaborate import elaborate
    import shortfall
    from fkcore import steps
    cat = Catalog.load()
    mods = (connect, expand, lang, route, routed, elaborate, shortfall, steps)
    D = json.load(open(designs, encoding="utf-8"))[:count]
    state = {"i": start, "t": time.time(), "done": False}
    fh = open(out, "a", encoding="utf-8")

    def watch():
        while not state["done"]:
            time.sleep(0.5)
            if time.time() - state["t"] > limit:
                fh.write(json.dumps({"i": state["i"], "name": D[state["i"]]["name"],
                                     "outcome": "TIMEOUT", "secs": limit}) + "\n")
                fh.flush()
                os._exit(9)
    threading.Thread(target=watch, daemon=True).start()
    for i in range(start, len(D)):
        state["i"], state["t"] = i, time.time()
        fh.write(json.dumps({"i": i, **one(D[i], cat, mods)}) + "\n")
        fh.flush()
    state["done"] = True
    return 0


def run(out_dir, root=ROOT, sets=SETS, limit=300.0, first=None, echo=print):
    """Every design of ``sets`` routed with the toolkit at ``root``, one process at a time, into
    ``out_dir/<set>.jsonl`` (started afresh). -> {set: [lines]}"""
    os.makedirs(out_dir, exist_ok=True)
    got = {}
    for s in sets:
        designs = os.path.join(HERE, "fuzz", s + ".json")
        n = len(json.load(open(designs, encoding="utf-8")))
        n = min(n, first) if first else n
        out = os.path.join(out_dir, s + ".jsonl")
        open(out, "w").close()
        start, t0 = 0, time.time()
        while start < n:
            subprocess.run([sys.executable, "-I", os.path.abspath(__file__), "worker", root,
                            designs, out, str(start), str(limit), str(n)],
                           creationflags=NOWIN, check=False)
            done = [json.loads(ln) for ln in open(out, encoding="utf-8") if ln.strip()]
            nxt = max((r["i"] for r in done), default=-1) + 1
            if nxt <= start:                     # the worker died without a line: skip one
                with open(out, "a", encoding="utf-8") as fh:
                    fh.write(json.dumps({"i": start, "name": "?", "outcome": "ERROR",
                                         "error": "the worker ended without a line"}) + "\n")
                nxt = start + 1
            start = nxt
        got[s] = [json.loads(ln) for ln in open(out, encoding="utf-8") if ln.strip()]
        echo(f"{s}: {len(got[s])} designs, {time.time() - t0:.1f} s wall")
    return got


# -- the table -------------------------------------------------------------------------------------
def load(d):
    """{set: [lines]} of a run's folder."""
    return {os.path.basename(p)[:-6]: [json.loads(ln) for ln in open(p, encoding="utf-8")
                                       if ln.strip()]
            for p in sorted(glob.glob(os.path.join(d, "f*.jsonl")))}


def measures(rows):
    """COMPARE.md's measures over ``rows`` (lines of one or more sets)."""
    m = {"designs": len(rows), "routed whole": 0, "nets failed": 0, "asked": 0.0, "got": 0.0,
         "full": 0, "full 99%": 0, "nets": 0, "zeros": 0, "carriers": 0, "inserters": 0,
         "WRONG-LANE": 0, "leaks": 0, "too-thin": 0, "seconds": 0.0,
         "errors": 0, "timeouts": 0}
    for r in rows:
        m["routed whole"] += r.get("outcome") == "routed"
        m["errors"] += r.get("outcome") == "ERROR"
        m["timeouts"] += r.get("outcome") == "TIMEOUT"
        m["nets failed"] += len(r.get("failed") or {})
        m["seconds"] += r.get("secs") or 0.0
        n = r.get("n") or {}
        m["carriers"] += sum(n.get(k, 0) for k in ("belt", "ug", "split"))
        m["inserters"] += n.get("ins", 0)
        m["leaks"] += len(r.get("leaks") or [])
        for c in r.get("checks") or ():
            for code in ("WRONG-LANE", "too-thin"):
                m[code] += c.startswith(code + " ")
        rates = [(a, g) for a, g in (r.get("rates") or {}).values() if a != "inf"]
        for a, g in rates:
            m["nets"] += 1
            m["asked"] += a
            m["got"] += min(g, a)
            m["zeros"] += g <= 1e-9
        if r.get("rates") is not None:
            m["full"] += all(g >= a - 1e-9 for a, g in rates)
            m["full 99%"] += all(g >= a * ASK for a, g in rates)
    m["delivered"] = m["got"] / m["asked"] if m["asked"] else 0.0
    return m


ROWS = (("Designs routed whole", lambda m: f"{m['routed whole']} of {m['designs']}"),
        ("Nets failed", lambda m: m["nets failed"]),
        ("Share of asked rate delivered", lambda m: f"{100 * m['delivered']:.1f}%"),
        ("Designs at full rate", lambda m: m["full"]),
        ("Designs at full rate within 1% (A7)", lambda m: m["full 99%"]),
        ("Nets at zero", lambda m: f"{m['zeros']} of {m['nets']}"),
        ("Belts, underground ends, splitters", lambda m: f"{m['carriers']:,}"),
        ("Inserters", lambda m: f"{m['inserters']:,}"),
        ("WRONG-LANE checks", lambda m: m["WRONG-LANE"]),
        ("Leaks", lambda m: m["leaks"]),
        ("too-thin checks", lambda m: m["too-thin"]),
        ("Errors, timeouts", lambda m: f"{m['errors']}, {m['timeouts']}"),
        ("Seconds, all designs", lambda m: f"{m['seconds']:.1f}"))


def table(a_dir, b_dir=None):
    """The comparison as markdown lines."""
    runs = [load(a_dir)] + ([load(b_dir)] if b_dir else [])
    heads = [os.path.basename(os.path.normpath(d)) for d in [a_dir] + ([b_dir] if b_dir else [])]
    alls = [measures([r for s in sorted(run) for r in run[s]]) for run in runs]
    out = ["| Measure | " + " | ".join(heads) + " |", "|---" * (len(heads) + 1) + "|"]
    out += [f"| {name} | " + " | ".join(str(f(m)) for m in alls) + " |" for name, f in ROWS]
    out += ["", "| Set | " + " | ".join(f"{h} s | {h} delivered | {h} zeros" for h in heads)
            + " |", "|---" * (3 * len(heads) + 1) + "|"]
    for s in sorted(runs[0]):
        cells = []
        for run in runs:
            m = measures(run.get(s, []))
            cells += [f"{m['seconds']:.1f}", f"{100 * m['delivered']:.1f}%", str(m["zeros"])]
        out.append(f"| {s} | " + " | ".join(cells) + " |")
    if b_dir:
        a = {r["name"]: r for s in runs[0] for r in runs[0][s]}
        b = {r["name"]: r for s in runs[1] for r in runs[1][s]}
        ratios = sorted(b[n]["secs"] / a[n]["secs"] for n in a
                        if n in b and a[n].get("secs") and b[n].get("secs"))
        if ratios:
            q = lambda p: ratios[min(len(ratios) - 1, int(p * len(ratios)))]   # noqa: E731
            out += ["", f"Time per design, {heads[1]} over {heads[0]}: median {q(0.5):.2f}x, "
                        f"90th percentile {q(0.9):.2f}x, worst {ratios[-1]:.2f}x "
                        f"({len(ratios)} designs)."]
        same = sum(1 for n in a if n in b and a[n].get("hash") == b[n].get("hash"))
        out.append(f"Identical layouts: {same} of {len(a)}.")
    return out


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["worker"]:
        root, designs, out, start, limit, count = argv[1:7]
        return worker(root, designs, out, int(start), float(limit), int(count))
    p = argparse.ArgumentParser(prog="fuzz_bench", description=__doc__.split("\n\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("out")
    r.add_argument("--root", default=ROOT)
    r.add_argument("--sets", default=",".join(SETS))
    r.add_argument("--limit", type=float, default=300.0)
    r.add_argument("--first", type=int)
    t = sub.add_parser("table")
    t.add_argument("a")
    t.add_argument("b", nargs="?")
    a = p.parse_args(argv)
    if a.cmd == "run":
        run(a.out, os.path.abspath(a.root), [s for s in a.sets.split(",") if s], a.limit, a.first)
    else:
        print("\n".join(table(a.a, a.b)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
