"""build_cases: the designs the build is compared on, each as a scratch game folder. Stdlib only.

    python tools/build_cases.py --list

Shared by ``tools/fresh_vs_normal.py`` (SPEC U1) and ``tools/steps_golden.py`` (the before/after
comparison of the build's steps). A case is one of:

- ``example:<name>``: ``agent/docs/examples/<name>.fk`` built on paper the way
  ``tests/test_examples_docs.paper_build`` builds it (the same script, plot sizes, the
  ``fk layout --write`` pass and the two-step build some chapters use);
- ``bench:<job>``: a job of ``tools/route_bench.JOBS`` as a one-file game on a 200x200 plot (its
  router box, ``Job.bounds``, is not applied: the build script has no word for it);
- ``game:<name>``: ``games/<name>`` copied whole, built with its own script
  (``<surface>.build.py``: it ends at ``write_layout``; a paste is no build step, and nothing here
  talks to a game).

``prepare(case, folder)`` writes the folder; ``build(script, fresh)`` runs its Python build
script (``fkcore.buildrun.run``, as ``fk build`` runs it, with ``--fresh`` for a fresh build);
``entities(folder)`` reads every ``.fkp`` the build wrote as rows, one per entity; ``reports``
reads the step reports with the run-to-run parts (seconds, the folder's path, the order of the
route report's ``level`` lines) masked.
"""
from __future__ import annotations

import importlib.util
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
EX = os.path.join(ROOT, "agent", "docs", "examples")
GAMES = os.path.join(ROOT, "games")
SCRIPT_NAME = "nauvis.build.py"

#: the recipe of tests/test_examples_docs.paper_build (kept equal by tests/test_steps_golden): the
#: template's steps up to write_layout, as a build script (``python nauvis.build.py GAME
#: [--fresh]``)
SCRIPT = '''"""The examples' build (tools/build_cases.py): the template's steps on paper."""
import sys

from fkcore.build import *  # noqa: F403 - the steps


def build(game, fresh=False):
    d = read_surface(game, "nauvis", fresh=fresh,
                     unread={"hand": "fast-inserter", "pole": "medium-electric-pole"})
    d = read_terrain(d, "none")
    d = elaborate(d)
    d = size(d)
    d = report_rates(d)
    d = asks(d)
    d = place(d)
    d = route(d, only="stale", retry_failed="changed", failed="keep", effort="normal",
              hand="any", ug=["yellow"])
    d = hands(d, "minimize", allow=["inserter", "fast-inserter", "bulk-inserter"])
    d = tier(d, "minimize", allow=["yellow"])
    d = judge(d)
    d = cover_robots(d, "logistic")
    d = cover_power(d, pole="any")
    d = floorplan(d)
    d = checks(d)
    return write_layout(d)


if __name__ == "__main__":
    build(sys.argv[1], fresh="--fresh" in sys.argv[2:])
'''
SIZES = {"gears": "16x16", "smelting": "26x26", "shared-belt": "26x23", "smelter-array": "33x50",
         "beltless": "13x7", "red": "30x30", "sized": "42x32", "mall": "34x44",
         "early-mall": "49x24", "compact-mall": "50x16", "bus4": "54x25", "busbase": "172x82",
         "furnace-column": "33x41", "robot-feed": "12x8", "steam": "16x26", "bus4ribs": "100x40",
         "blue6": "60x40", "beacon-cells": "44x40", "red-chain": "92x76", "belt-switch": "64x70",
         "mate": "40x40", "layout": "34x44", "territory": "40x40", "shape": "36x30"}
LAID_OUT = {"layout": None, "territory": None, "shape": "Mod"}
STEPS = {"shape": "# -- step 2"}
TERRAIN = {"ore-patch": "origin 0,0 rot 0 box 0,0 59,39",
           "mixed-patch": "origin 0,40 rot 0 box 0,0 59,39"}
#: what patch.build.py's text becomes here: a fresh build reads nothing of the ones before, and
#: the build writes its layouts (the example's script ends at ``place``)
_PATCH_EDITS = (('def build(game):', 'def build(game, fresh=False):'),
                ('read_surface(game, "nauvis",', 'read_surface(game, "nauvis", fresh=fresh,'),
                ('return place(d)', 'return write_layout(place(d))'),
                ('build(sys.argv[1])', 'build(sys.argv[1], fresh="--fresh" in sys.argv[2:])'))


def _bench_jobs():
    spec = importlib.util.spec_from_file_location("route_bench",
                                                  os.path.join(HERE, "route_bench.py"))
    mod = importlib.util.module_from_spec(spec)
    sys.modules.setdefault("route_bench", mod)
    spec.loader.exec_module(mod)
    return {j.name: j for j in mod.JOBS}


def cases(kinds=("example", "bench", "game")):
    """Every case's name, sorted within its kind."""
    out = []
    if "example" in kinds:
        out += [f"example:{f[:-3]}" for f in sorted(os.listdir(EX))
                if f.endswith(".fk") and f != "cells.fk"]
    if "bench" in kinds:
        out += [f"bench:{n}" for n in _bench_jobs()]
    if "game" in kinds:
        out += ["game:nauvis"]
    return out


def _write(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def _read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def _patch_script():
    """``patch.build.py`` (the terrain examples' script) with ``_PATCH_EDITS``."""
    text = _read(os.path.join(EX, "patch.build.py"))
    for a, b in _PATCH_EDITS:
        if text.count(a) != 1:
            raise SystemExit(f"patch.build.py: no single {a!r} to make {b!r} (tools/build_cases.py)")
        text = text.replace(a, b)
    return text


def prepare(case, folder):
    """Write ``case``'s game folder into ``folder`` (which exists and is empty). -> the build
    script's path. An example its chapter builds in two steps has had its first step built."""
    from fkcore import buildrun
    from fkcore.catalog import Catalog
    kind, name = case.split(":", 1)
    script = os.path.join(folder, SCRIPT_NAME)
    if kind == "game":
        src = os.path.join(GAMES, name)
        for f in os.listdir(src):
            p = os.path.join(src, f)
            if os.path.isfile(p):
                shutil.copy(p, folder)
        mine = sorted(f for f in os.listdir(folder) if f.endswith(".build.py"))
        if len(mine) != 1:
            raise SystemExit(f"games/{name}: {len(mine)} build scripts (<surface>.build.py)")
        return os.path.join(folder, mine[0])
    if kind == "bench":
        job = _bench_jobs()[name]
        _write(os.path.join(folder, f"{name}.fk"), job.text.lstrip("\n"))
        _write(script, SCRIPT)
        _write(os.path.join(folder, "nauvis.surface"),
               f"surface nauvis\nterrain none\nplace {name} = {name} origin 0,0 rot 0 box 0,0 199,199\n")
        return script
    for f in os.listdir(EX):
        p = os.path.join(EX, f)
        if os.path.isdir(p):
            shutil.copytree(p, os.path.join(folder, f))
        else:
            shutil.copy(p, folder)
    pw, ph = (int(v) for v in SIZES.get(name, "200x200").split("x"))
    text, terrain, plot = SCRIPT, "none", f"origin 0,0 rot 0 box 0,0 {pw - 1},{ph - 1}"
    if name in TERRAIN:
        text, terrain, plot = _patch_script(), "patch", TERRAIN[name]
    _write(script, text)
    _write(os.path.join(folder, "nauvis.surface"),
           f"surface nauvis\nterrain {terrain}\nplace {name} = {name} {plot}\n")
    cat = Catalog.load()
    if name in LAID_OUT:
        from fkcore import layout as layoutmod
        from fkcore.elaborate import elaborate_file
        src = os.path.join(folder, name + ".fk")
        w, h = SIZES[name].split("x")
        layoutmod.layout_file(src, elaborate_file(src, cat), cat, module=LAID_OUT[name],
                              write=True, plot=None if LAID_OUT[name] else (0, 0, int(w) - 1, int(h) - 1))
    if name in STEPS:
        src = os.path.join(folder, name + ".fk")
        whole = _read(src)
        _write(src, whole[:whole.index(STEPS[name])])
        buildrun.run(script, echo=lambda _l: None, resume=False)
        _write(src, whole)
    return script


def build(script, fresh=False, cat=None, resume=False):
    """One build of a prepared folder's script (``fkcore.buildrun.run``, ``--fresh`` for a
    fresh build). -> (exit code or the exception's text, the lines the build echoed).
    ``cat``: not used (a build script loads its own catalog; kept for the callers).
    ``resume`` (or the environment's ``FK_BUILD_RESUME=1``): the build saves its steps and
    takes the saved ones (SPEC U1: the second build is then the first's saved steps)."""
    from fkcore import buildrun
    resume = resume or os.environ.get("FK_BUILD_RESUME") == "1"
    said = []
    try:
        got = buildrun.run(script, argv=["--fresh"] if fresh else [], echo=said.append,
                           resume=resume)
        code = got.code
    except Exception as exc:                # noqa: BLE001 - the case's result
        code = f"{type(exc).__name__}: {exc}"
    return code, said


def entities(folder):
    """{file: {entity key: row text}} of every ``.fkp`` in the folder (the layouts the build
    wrote, and the committed ones a build that stopped early left)."""
    from fkcore import fkp
    out = {}
    for f in sorted(os.listdir(folder)):
        if not f.endswith(".fkp"):
            continue
        lay = fkp.load(os.path.join(folder, f))
        out[f] = {row[0]: _row(row) for row in lay.rows()}
    return out


def _row(row):
    """An entity's row text: its name, origin cell, direction and settings."""
    _key, name, x, y, d, attrs = row
    text = " ".join(f"{k}={attrs[k]!r}" for k in sorted(attrs))
    return f"{name} {x},{y} dir={d} {text}".rstrip()


_SECONDS = re.compile(r"\b\d+(?:\.\d+)? s\b")
_NOT_COMPARED = ("timings.txt",)


def reports(folder):
    """{step report: text} of ``out/*.txt``, with seconds masked (``N s``) and the folder's own
    path written ``<GAME>``; ``timings.txt`` is left out (it is nothing but seconds)."""
    out, od = {}, os.path.join(folder, "out")
    if not os.path.isdir(od):
        return out
    forms = sorted({folder, folder.replace("\\", "/"), os.path.realpath(folder),
                    os.path.realpath(folder).replace("\\", "/")}, key=len, reverse=True)
    for f in sorted(os.listdir(od)):
        if not f.endswith(".txt") or f in _NOT_COMPARED:
            continue
        text = _read(os.path.join(od, f))
        for form in forms:
            text = text.replace(form, "<GAME>")
        out[f] = _levels(_SECONDS.sub("N s", text))
    return out


def _levels(text):
    """The route report's ``level`` lines in name order. Until 12-07 the build wrote them
    slowest first (and only the slowest twelve, then ``... K more levels``), so their order
    followed the clock; the golden file was taken then, and the mask keeps the two comparable.
    Past twelve they are left out."""
    lines = text.split("\n")
    mine = [i for i, ln in enumerate(lines) if ln.startswith("  level     ")]
    if not mine:
        return text
    if any(" more levels, " in lines[i] for i in mine):
        keep = [ln for i, ln in enumerate(lines) if i not in set(mine)]
        keep.insert(mine[0], "  level     (more than twelve: not compared)")
        return "\n".join(keep)
    for i, ln in zip(mine, sorted(lines[i] for i in mine)):
        lines[i] = ln
    return "\n".join(lines)


def files(folder):
    """{file: text} of every ``.fkp`` in the folder, as written (byte for byte)."""
    return {f: _read(os.path.join(folder, f)) for f in sorted(os.listdir(folder))
            if f.endswith(".fkp")}


def run_case(case, folder):
    """The three builds of one case in ``folder``: ``first`` (normal, on what the case came
    with), ``second`` (normal again, on the first's history: its .fkp files, net files and
    compile store) and ``fresh`` (``fk build --fresh`` in the same folder). -> {build: {"code",
    "secs", "entities", "reports", "files"}}."""
    import time
    sys.path.insert(0, ROOT)
    from fkcore.catalog import Catalog
    cat = Catalog.load()
    script = prepare(case, folder)
    out = {}
    for name, fresh in (("first", False), ("second", False), ("fresh", True)):
        t0 = time.perf_counter()
        code, said = build(script, fresh=fresh, cat=cat)
        out[name] = {"code": code, "secs": round(time.perf_counter() - t0, 1),
                     "entities": entities(folder), "reports": reports(folder),
                     "files": files(folder),
                     "echo": [_SECONDS.sub("N s", ln) for ln in said]}
    return out


def run_case_stores(case, folder):
    """The same sources and the same committed layouts, built with the stores empty and with
    them warm (SPEC U1, read as: the committed layouts are an input like the source; reuse is
    what ``out/`` holds: the compile store, the nets' files, the failure memo, the checkpoints).

    - ``cold``: the case as it came, ``out/`` removed, built;
    - ``warm``: the case built once to fill ``out/``, its ``.fkp`` files put back as the case
      came with them (the ones the build added removed), built again.

    -> {"cold": ..., "warm": ...}, each as ``run_case``'s builds."""
    import time
    sys.path.insert(0, ROOT)
    from fkcore.catalog import Catalog
    cat = Catalog.load()
    script = prepare(case, folder)
    cold = folder + "-cold"
    shutil.copytree(folder, cold, ignore=shutil.ignore_patterns("out"))
    came = files(folder)

    def one(scr):
        t0 = time.perf_counter()
        code, said = build(scr, cat=cat)
        d = os.path.dirname(scr)
        return {"code": code, "secs": round(time.perf_counter() - t0, 1),
                "entities": entities(d), "reports": reports(d), "files": files(d),
                "echo": [_SECONDS.sub("N s", ln) for ln in said]}

    out = {"cold": one(os.path.join(cold, os.path.basename(script)))}
    build(script, cat=cat)                                  # the warming build
    for f in os.listdir(folder):
        if f.endswith(".fkp"):
            os.remove(os.path.join(folder, f))
    for f, text in came.items():
        with open(os.path.join(folder, f), "w", encoding="utf-8", newline="") as fh:
            fh.write(text)
    out["warm"] = one(script)
    shutil.rmtree(cold, True)
    return out


def run_cases(names, jobs=4, echo=None, mode="history"):
    """Each case in its own process (the router keeps per-call state in module globals, and a
    case must not see another's), ``jobs`` at a time, no console window. ``mode``: ``history``
    is ``run_case``, ``stores`` is ``run_case_stores``. -> {case: that result, or {"error":
    text}}."""
    import json
    import subprocess
    import tempfile
    from concurrent.futures import ThreadPoolExecutor
    nowin = getattr(subprocess, "CREATE_NO_WINDOW", 0)

    def one(case):
        with tempfile.TemporaryDirectory(prefix="fkcase-") as tmp:
            game = os.path.join(tmp, "game")
            os.makedirs(game)
            res = os.path.join(tmp, "result.json")
            p = subprocess.run([sys.executable, os.path.abspath(__file__), "--run", case,
                                "--folder", game, "--out", res, "--mode", mode], cwd=ROOT,
                               capture_output=True,
                               text=True, encoding="utf-8", errors="replace",
                               creationflags=nowin)
            try:
                with open(res, encoding="utf-8") as fh:
                    got = json.load(fh)
            except (OSError, ValueError):
                got = {"error": (p.stderr or p.stdout or f"exit {p.returncode}")[-600:]}
        if echo:
            echo(case, got)
        return case, got

    with ThreadPoolExecutor(jobs) as ex:
        return dict(ex.map(one, names))


def pick(args, kinds=None):
    """The cases ``args`` name: full names, or a kind (``example``), or none for all."""
    every = cases()
    if kinds:
        every = [c for c in every if c.split(":")[0] in kinds]
    if not args:
        return every
    out = []
    for a in args:
        hit = [c for c in every if c == a or c.split(":")[0] == a or c.split(":", 1)[1] == a]
        if not hit:
            raise SystemExit(f"no case {a!r} (python tools/build_cases.py --list)")
        out += [c for c in hit if c not in out]
    return out


if __name__ == "__main__":
    import argparse
    import json
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--run", metavar="CASE")
    ap.add_argument("--folder")
    ap.add_argument("--out")
    ap.add_argument("--mode", default="history", choices=("history", "stores"))
    a = ap.parse_args()
    if a.run:
        got = (run_case_stores if a.mode == "stores" else run_case)(a.run, a.folder)
        with open(a.out, "w", encoding="utf-8") as fh:
            json.dump(got, fh)
    else:
        for c in cases():
            print(c)
