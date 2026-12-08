"""steps_golden: what the build writes for every case, to compare before and after a change.

    python tools/steps_golden.py snapshot OUT.json [CASE ...] [--jobs N] [--dump DIR]
    python tools/steps_golden.py compare A.json B.json [--dump-a DIR --dump-b DIR]
    python tools/steps_golden.py check [CASE ...] [--golden tests/golden/steps.json]
    python tools/steps_golden.py paths [CASE ...]      # .fkb, the script reader, the Python script

The comparison ``fkcore/steps.py`` was built against (A1 of the SPEC work: the step wrappers of
``fkcore.flow`` became printers of what the step functions return, and ``fk build`` had to write
what it wrote before). For each case of ``tools/build_cases.py`` (every example, every bench
job, ``games/nauvis``) and each of its three builds (``first``, ``second`` on the first's
history, ``fresh``), ``snapshot`` records:

- ``code``: the build's exit code (or the exception it raised);
- ``files``: a sha1 of every ``.fkp`` in the game folder as written (byte for byte);
- ``entities``: the number of entity rows in each;
- ``verdicts``: the verdict lines of ``out/judge.txt`` (each factory's and the build's).

Not compared (12-08, the lead): the step reports and what the build said. Their text moves with
the machine's load (progress lines, the order of the slowest levels) and the golden kept being
taken again for that; ``--dump`` still writes them for reading.

``--dump DIR`` also writes the texts themselves (``DIR/<case>/<build>/...``) so a difference can
be read with a diff tool. ``compare`` names every case, build and file whose record differs and
exits 1 on any. ``check`` snapshots now and compares with the committed golden file
(``tests/golden/steps.json``, taken on main 971f768 before the change; taken again 12-08 when the cases' script gained the
``asks`` and ``judge`` steps: reports and echo moved, no ``.fkp`` did).

The golden file is this tree's routes as its router lays them: a router change that moves a
belt changes it, and it is taken again then (``snapshot tests/golden/steps.json``). Stdlib only.
"""
from __future__ import annotations

import argparse
import re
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


_PLACE = re.compile(r"   \((?:line|step) \d+ of [^)]*\)$")
_COUNT = re.compile(r"^\[\s*\d+(?:/\d+)?\] ")
#: the router's progress lines come by the clock (one every 30 s of routing), so a build on a
#: loaded machine says more of them: no part of what the build said
_PROGRESS = re.compile(r"^\s*route: \d+s in, ")


def loose(text):
    """A report or the build's echo without what names a step's place in its script: the
    ``(line N of F)`` of a report's first line, the ``[ k/n]`` of a summary line, and the
    spacing of the step's own text. What is left is the same for a ``.fkb`` and for the Python
    script written from it."""
    out = []
    for ln in text.split("\n"):
        if ln.startswith("# ") and _PLACE.search(ln):
            ln = " ".join(_PLACE.sub("", ln).split())
        elif _COUNT.match(ln):
            ln = " ".join(_COUNT.sub("", ln).split())
        out.append(ln)
    return "\n".join(out)


def record(got, mask=None):
    """One case's ``build_cases.run_case`` result -> its record (see the module's text).
    ``mask``: a function each report and the echo go through first (``loose``)."""
    if "error" in got:
        return {"error": got["error"].strip().splitlines()[-1][:300]}
    mask = mask or (lambda t: t)
    out = {}
    for b in BUILDS:
        g = got[b]
        out[b] = {"code": g["code"],
                  "files": {f: _sha(t) for f, t in sorted(g["files"].items())},
                  "entities": {f: len(e) for f, e in sorted(g["entities"].items())},
                  "verdicts": _verdicts(g["reports"])}
    return out


def _verdicts(reports):
    """The verdict lines of the judge's report, in order (none where the build has no judge)."""
    text = next((t for f, t in reports.items() if os.path.basename(f) == "judge.txt"), "")
    return [ln.strip() for ln in text.splitlines() if "verdict: " in ln]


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


def snapshot(names, jobs=4, dump=None, quiet=False, path=None, mask=None):
    """{case: record} of ``names``. ``path``: which way the builds are run
    (``build_cases.build``: ``fkb``, ``script``, ``python``)."""
    out = {}

    def said(case, got):
        out[case] = record(got, mask)
        if dump:
            _dump(dump, case, got)
        if not quiet:
            r = out[case]
            print(f"  {case}: " + (r["error"] if "error" in r else " ".join(
                f"{b} {r[b]['code']}" for b in BUILDS)), flush=True)

    was = os.environ.get("FK_BUILD_PATH")
    if path:
        os.environ["FK_BUILD_PATH"] = path
    try:
        build_cases.run_cases(names, jobs, echo=said)
    finally:
        if path:
            if was is None:
                os.environ.pop("FK_BUILD_PATH", None)
            else:
                os.environ["FK_BUILD_PATH"] = was
    return {c: out[c] for c in names}


def paths(names, jobs=4):
    """The three ways a build is run, compared on ``names``: ``flow.run`` on the ``.fkb``
    against ``fkcore.script.run_fkb`` (the same file read into calls: everything equal), and
    against the Python script ``fkcore.script.to_python`` writes from it (the layouts equal,
    the reports and the echo equal but for what names a step's place: ``loose``).
    -> (differences fkb/script, differences fkb/python)."""
    fkb = snapshot(names, jobs, quiet=True, path="fkb")
    scr = snapshot(names, jobs, quiet=True, path="script")
    fkb_l = snapshot(names, jobs, quiet=True, path="fkb", mask=loose)
    py_l = snapshot(names, jobs, quiet=True, path="python", mask=loose)
    return differences(fkb, scr), differences(fkb_l, py_l)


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
            for part in ("files",):
                for f in sorted(set(x[part]) | set(y[part])):
                    if x[part].get(f) != y[part].get(f):
                        n = (f" ({x['entities'].get(f)} | {y['entities'].get(f)} entities)"
                             if part == "files" else "")
                        how = "differs" if f in x[part] and f in y[part] else \
                            "only in A" if f in x[part] else "only in B"
                        lines.append(f"{case} {bld}: {f} {how}{n}")
            if x.get("verdicts") != y.get("verdicts"):
                lines.append(f"{case} {bld}: the verdict differs: {x.get('verdicts')} | "
                             f"{y.get('verdicts')}")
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
    w = sub.add_parser("paths")
    w.add_argument("cases", nargs="*")
    w.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args(argv)
    t0 = time.time()
    if a.cmd == "paths":
        names = build_cases.pick(a.cases)
        one, two = paths(names, a.jobs)
        print(f"{len(names)} cases, three builds each, four runs in {time.time() - t0:.0f} s")
        print("fkb against script (everything): " + ("identical" if not one else ""))
        print("\n".join(one), end="\n" if one else "")
        print("fkb against python (layouts; reports but for the step's place): "
              + ("identical" if not two else ""))
        print("\n".join(two), end="\n" if two else "")
        return 1 if one or two else 0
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
