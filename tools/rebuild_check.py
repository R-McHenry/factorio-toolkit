"""rebuild_check: does a build of the same source give the same layout every time? Stdlib only.

    python tools/rebuild_check.py ROOT SCRIPT [--times N] [--skip NAME ...] [--watch GLOB ...]
                                  [--toolkit DIR] [--fresh] [--keep DIR]
    python tools/rebuild_check.py --template EXAMPLE [--times N] ...

exp10's finding 20: three ``fk build game/build.py`` in a row alternated between two layouts
(``plan/st/b0a.fkp`` b7e2e32d, ac86a5f0, b7e2e32d): what a build wrote was an input of the next
that changed it. This builds a design ``--times`` times (default 3) in one folder, each build
on what the one before wrote, and compares the md5 of every file it watches after each.

``ROOT`` is copied into a scratch folder first (the original is never built in or changed;
``--skip`` names folders or files the copy leaves out, ``sim`` for a big one), and ``SCRIPT``,
a path inside it (``game/build.py``, ``game/nauvis.build.fkb``), is
built there with ``python -m fkcore build SCRIPT --no-resume`` from ROOT, the toolkit on
``PYTHONPATH`` (``--toolkit``, default this checkout). ``--watch``: the files compared, globs
under ROOT (default every ``*.fkp`` the build writes for use: the committed ones beside the
source and ``out/stages``; a step's own ``out/<step>`` layout is left out, as the first build
on a design with no committed layout yet reads less than the next). ``--fresh``: one more build
after, ``fk build --fresh``, compared too (SPEC U1 read with the committed layouts as a store: a
design whose committed routes were laid on other ground differs there by design, so that line
is a report, not the verdict). ``--keep``: build in DIR and leave it.

``--template EXAMPLE``: the kickoff template game with a small smelting factory east of the kit
(``tests/test_stage_cut``'s), built with ``agent/docs/examples/EXAMPLE`` (``build-power.py``,
``build-stages.py``) or the template's own script (``nauvis.build.fkb``).

Exit status 0 when every build wrote the same files, 1 when any differ, 2 when a build fails.
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLKIT = os.path.dirname(HERE)

#: the small factory of tests/test_stage_cut (east of the kit, one roboport and a pole line)
SMALL = """
import FurnaceCell from "cells.fk"
ore   = Chest<requester, item=iron-ore, rate=2/s>  @(1060, 1002)
fur   = Stack<cell=FurnaceCell, n=3>               @(1063, 1006)
gears = AsmRow<n=2, recipe=iron-gear-wheel>        @(1078, 1002)
box   = Chest<provider, limit=4>                   @(1078, 1012)
net o:    ore -> fur.ore_in
net p:    fur.pl_out -> gears
net gear: gears -> box
"""


def template(folder, example, toolkit=TOOLKIT):
    """The template game with the small factory in ``folder``/game -> (root, script)."""
    game = os.path.join(folder, "game")
    shutil.copytree(os.path.join(toolkit, "kickoff", "template", "game"), game)
    if example != "nauvis.build.fkb":
        shutil.copy(os.path.join(toolkit, "agent", "docs", "examples", example), game)
    with open(os.path.join(game, "world.fk"), "a", encoding="utf-8", newline="\n") as fh:
        fh.write(SMALL)
    return folder, f"game/{example}"


def copy_root(src, dst, skip=()):
    skip = set(skip)

    def ignore(d, names):
        rel = os.path.relpath(d, src).replace("\\", "/")
        return [n for n in names if n in skip or f"{rel}/{n}".lstrip("./") in skip
                or n == ".git"]
    shutil.copytree(src, dst, ignore=ignore)


def watched(root, globs):
    out = {}
    pats = globs or ["**/*.fkp"]
    for pat in pats:
        for p in glob.glob(os.path.join(root, pat), recursive=True):
            rel = os.path.relpath(p, root).replace("\\", "/")
            if not globs and ("/out/" in f"/{rel}" and "/out/stages/" not in f"/{rel}"):
                continue
            if os.path.isfile(p):
                with open(p, "rb") as fh:
                    out[rel] = hashlib.md5(fh.read()).hexdigest()
    return out


def build(root, script, toolkit, fresh=False, log=None):
    env = dict(os.environ, PYTHONPATH=toolkit)
    cmd = [sys.executable, "-m", "fkcore", "build", script, "--no-resume"] + (
        ["--fresh"] if fresh else [])
    began = time.time()
    p = subprocess.run(cmd, cwd=root, env=env, capture_output=True, text=True)
    if log:
        with open(log, "w", encoding="utf-8") as fh:
            fh.write(p.stdout + p.stderr)
    return p.returncode, time.time() - began, p.stdout + p.stderr


def check(root, script, times=3, toolkit=TOOLKIT, globs=(), fresh=False, echo=print):
    """``times`` builds in ``root`` -> (status, [{file: md5}] one per build)."""
    runs = []
    for i in range(times + (1 if fresh else 0)):
        is_fresh = fresh and i == times
        code, took, out = build(root, script, toolkit, fresh=is_fresh,
                                log=os.path.join(root, f"rebuild-{i + 1}.log"))
        if code != 0:
            echo(f"build {i + 1}{' (fresh)' if is_fresh else ''}: failed ({code}), "
                 f"{took:.0f} s:\n{out[-2000:]}")
            return 2, runs
        runs.append(watched(root, globs))
        short = " ".join(f"{os.path.basename(f)} {h[:8]}" for f, h in sorted(runs[-1].items()))
        echo(f"build {i + 1}{' (fresh)' if is_fresh else ''}: {took:.0f} s: {short}")
    same = runs[:times]
    differ = sorted({f for r in same for f in r if any(r2.get(f) != r.get(f) for r2 in same)})
    if differ:
        echo(f"DIFFER: {len(differ)} files change from build to build: {', '.join(differ[:12])}")
    else:
        echo(f"same: {times} builds wrote {len(same[0])} files byte for byte the same")
    if fresh:
        off = sorted(f for f in runs[-1] if runs[-1].get(f) != same[-1].get(f))
        echo(f"fresh: {'the same' if not off else f'{len(off)} files differ from the normal build: ' + ', '.join(off[:12])}"
             " (a report: committed routes laid on other ground differ by design)")
    return (1 if differ else 0), runs


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("root", nargs="?")
    ap.add_argument("script", nargs="?")
    ap.add_argument("--template", metavar="EXAMPLE")
    ap.add_argument("--times", type=int, default=3)
    ap.add_argument("--skip", nargs="*", default=[])
    ap.add_argument("--watch", nargs="*", default=[])
    ap.add_argument("--toolkit", default=TOOLKIT)
    ap.add_argument("--fresh", action="store_true")
    ap.add_argument("--keep", metavar="DIR")
    a = ap.parse_args(argv)
    if not a.template and not (a.root and a.script):
        ap.error("give ROOT SCRIPT, or --template EXAMPLE")
    work = a.keep or tempfile.mkdtemp(prefix="fk-rebuild-")
    if a.keep and os.path.exists(work):
        shutil.rmtree(work)
    try:
        if a.template:
            os.makedirs(work, exist_ok=True)
            root, script = template(work, a.template, a.toolkit)
        else:
            root, script = work, a.script
            if os.path.exists(work):
                os.rmdir(work)
            copy_root(a.root, work, a.skip)
        print(f"rebuild_check: {a.template or a.root} ({script}), {a.times} builds in {root}, "
              f"toolkit {a.toolkit}")
        status, _runs = check(root, script, a.times, a.toolkit, a.watch, a.fresh)
    finally:
        if not a.keep:
            shutil.rmtree(work, ignore_errors=True)
    return status


if __name__ == "__main__":
    sys.exit(main())
