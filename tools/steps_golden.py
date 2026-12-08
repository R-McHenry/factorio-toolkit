"""steps_golden: what the build writes for every case, to compare before and after a change.

    python tools/steps_golden.py snapshot OUT.json [CASE ...] [--jobs N] [--dump DIR]
    python tools/steps_golden.py compare A.json B.json [--dump-a DIR --dump-b DIR]
    python tools/steps_golden.py check [CASE ...] [--golden tests/golden/steps.json]

The comparison ``fkcore/steps.py`` was built against (A1 of the SPEC work: the step wrappers of
``fkcore.flow`` became printers of what the step functions return, and ``fk build`` had to write
what it wrote before). For each case of ``tools/build_cases.py`` (every example, every bench
job, ``games/nauvis``) and each of its three builds (``first``, ``second`` on the first's
history, ``fresh``), ``snapshot`` records:

- ``code``: the build's exit code (or the exception it raised);
- ``files``: a sha1 of every ``.fkp`` in the game folder as written (byte for byte);
- ``entities``: the number of entity rows in each;
- ``reports``: a sha1 of every step report ``out/<step>.txt`` with seconds masked (``N s``) and
  the scratch folder's path written ``<GAME>`` (``out/timings.txt`` is left out);
- ``echo``: a sha1 of the lines the build said, seconds masked.

``--dump DIR`` also writes the texts themselves (``DIR/<case>/<build>/...``) so a difference can
be read with a diff tool. ``compare`` names every case, build and file whose record differs and
exits 1 on any. ``check`` snapshots now and compares with the committed golden file
(``tests/golden/steps.json``, taken on main 971f768 before the change).

The golden file is this tree's routes as its router lays them: a router change that moves a
belt changes it, and it is taken again then (``snapshot tests/golden/steps.json``). Stdlib only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import build_cases  # noqa: E402

GOLDEN = os.path.join(ROOT, "tests", "golden", "steps.json")
BUILDS = ("first", "second", "fresh")


def _sha(text):
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:16]


def record(got):
    """One case's ``build_cases.run_case`` result -> its record (see the module's text)."""
    if "error" in got:
        return {"error": got["error"].strip().splitlines()[-1][:300]}
    out = {}
    for b in BUILDS:
        g = got[b]
        out[b] = {"code": g["code"],
                  "files": {f: _sha(t) for f, t in sorted(g["files"].items())},
                  "entities": {f: len(e) for f, e in sorted(g["entities"].items())},
                  "reports": {f: _sha(t) for f, t in sorted(g["reports"].items())},
                  "echo": _sha("\n".join(g["echo"]))}
    return out


def _dump(folder, case, got):
    if "error" in got:
        return
    for b in BUILDS:
        d = os.path.join(folder, case.replace(":", "-"), b)
        os.makedirs(d, exist_ok=True)
        g = got[b]
        texts = dict(g["files"])
        texts.update(g["reports"])
        texts["_echo.txt"] = "\n".join(g["echo"]) + "\n"
        for f, t in texts.items():
            with open(os.path.join(d, f), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(t)


def snapshot(names, jobs=4, dump=None, quiet=False):
    """{case: record} of ``names``."""
    out = {}

    def said(case, got):
        out[case] = record(got)
        if dump:
            _dump(dump, case, got)
        if not quiet:
            r = out[case]
            print(f"  {case}: " + (r["error"] if "error" in r else " ".join(
                f"{b} {r[b]['code']}" for b in BUILDS)), flush=True)

    build_cases.run_cases(names, jobs, echo=said)
    return {c: out[c] for c in names}


def differences(a, b):
    """The lines that say where two snapshots differ ([] when they do not)."""
    lines = []
    for case in sorted(set(a) | set(b)):
        ra, rb = a.get(case), b.get(case)
        if ra is None or rb is None:
            lines.append(f"{case}: only in {'A' if rb is None else 'B'}")
            continue
        if "error" in ra or "error" in rb:
            if ra != rb:
                lines.append(f"{case}: {ra.get('error', 'built')} | {rb.get('error', 'built')}")
            continue
        for bld in BUILDS:
            x, y = ra[bld], rb[bld]
            if x["code"] != y["code"]:
                lines.append(f"{case} {bld}: exit {x['code']} | {y['code']}")
            for part in ("files", "reports"):
                for f in sorted(set(x[part]) | set(y[part])):
                    if x[part].get(f) != y[part].get(f):
                        n = (f" ({x['entities'].get(f)} | {y['entities'].get(f)} entities)"
                             if part == "files" else "")
                        how = "differs" if f in x[part] and f in y[part] else \
                            "only in A" if f in x[part] else "only in B"
                        lines.append(f"{case} {bld}: {'out/' if part == 'reports' else ''}{f} "
                                     f"{how}{n}")
            if x["echo"] != y["echo"]:
                lines.append(f"{case} {bld}: what the build said differs")
    return lines


def _load(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)["cases"]


def _save(path, cases, secs):
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump({"cases": cases, "count": len(cases)}, fh, indent=1, sort_keys=True)
        fh.write("\n")
    print(f"{len(cases)} cases in {secs:.0f} s -> {path}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("snapshot")
    s.add_argument("out")
    s.add_argument("cases", nargs="*")
    s.add_argument("--jobs", type=int, default=4)
    s.add_argument("--dump")
    c = sub.add_parser("compare")
    c.add_argument("a")
    c.add_argument("b")
    k = sub.add_parser("check")
    k.add_argument("cases", nargs="*")
    k.add_argument("--golden", default=GOLDEN)
    k.add_argument("--jobs", type=int, default=4)
    k.add_argument("--dump")
    a = ap.parse_args(argv)
    t0 = time.time()
    if a.cmd == "snapshot":
        _save(a.out, snapshot(build_cases.pick(a.cases), a.jobs, a.dump), time.time() - t0)
        return 0
    if a.cmd == "compare":
        lines = differences(_load(a.a), _load(a.b))
    else:
        want = _load(a.golden)
        names = build_cases.pick(a.cases)
        got = snapshot(names, a.jobs, a.dump, quiet=True)
        lines = differences({c: want[c] for c in names if c in want}, got)
        print(f"{len(names)} cases built three times in {time.time() - t0:.0f} s")
    print("\n".join(lines) if lines else "identical")
    return 1 if lines else 0


if __name__ == "__main__":
    sys.exit(main())
