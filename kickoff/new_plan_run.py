r"""new_plan_run: a planned run's folder. The player plans in the speedrun planner (``fk sim``) on its
own copy of the map, from a start save made here; there is no live game.

    python kickoff/new_plan_run.py RUN_DIR [--sha HEAD] [--seed N] [--no-start]

RUN_DIR is what ``kickoff/new_run.py`` makes with the brief ``agent/prompts/plan-v1.md`` and the
overlay ``kickoff/template-plan`` (the facts, the measured practices, the base described in
numbers, the ported examples, GOAL.md), and then:

  sim/portal-mods.txt    the mods the planner runs beside Space Age (``robot_attrition``)
  sim/write/saves/       ``bare``: a fresh map from the fk-play scenario with world 3's map-gen
                         settings (``--seed`` another seed), made on a hidden laptop server;
                         ``start``: that map after the kickoff's setup (``fk sim kickoff``: the
                         bootstrap roboport and its 100 robots, the kit chests, the spider, the
                         starter research)
  game/map.terrain.json  the start's ground, read from the planner
  game/plan/             where the plan goes (a plan's paths, and fk sim play's, are read from
                         game\ and from the plan's own folder)
  CLAUDE.md              the session's pointer to AGENTS.md
  launch.json            the first message
  .git, .gitignore       a repository for the plan, without the planner's saves and the builds'
                         out\ folders

Stdlib and the toolkit's own modules; the laptop's Factorio (FK_LAPTOP_FACTORIO).
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from kickoff import new_run  # noqa: E402

MAPGEN = os.path.join(os.path.dirname(ROOT), "v4-hand", "kickoff", "map-gen-w3.json")
MODS = "robot_attrition 0.7.0\n"
TERRAIN_AREA = "-384,-384,383,383"

FIRST = ("Plan the Factorio run as your AGENTS.md describes.\n\n"
         "The folder is set up and the planner's start save is in place. Get a short plan "
         "scoring early, then make it better.")

CLAUDE = """# A planned Factorio run

`AGENTS.md` is the brief: read it first, then `GOAL.md`, `docs\\FACTS.md`, `docs\\BASE.md` and
`docs\\PRACTICES.md`. `docs\\TOOLKIT.md` is the toolkit reference; its section "The speedrun
planner: `fk sim`" is the part this run lives in.

`fk` is your command: `bin\\fk.cmd <command>` in PowerShell, or `python bin/fk.py <command>` in
Git Bash.
"""


def fk(run, *args, timeout=600):
    p = subprocess.run([sys.executable, os.path.join(run, "bin", "fk.py")] + list(args),
                       env=dict(os.environ, FK_RUN=run), stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, text=True, timeout=timeout,
                       creationflags=0x08000000 if os.name == "nt" else 0)
    return p.returncode, p.stdout


def bare_map(dest, seed=None, report=print):
    """A fresh map from the fk-play scenario, saved at once as ``dest`` (a .zip)."""
    from tools.laptop_server import LaptopServer
    mapgen = MAPGEN
    if seed is not None:
        with open(MAPGEN, encoding="utf-8") as fh:
            gen = json.load(fh)
        gen["seed"] = int(seed)
        mapgen = os.path.join(os.path.dirname(dest), "map-gen.json")
        with open(mapgen, "w", encoding="utf-8") as fh:
            json.dump(gen, fh)
    with LaptopServer("plan-kickoff", scenario="fk-play", map_gen=mapgen, boot_s=120) as srv:
        # a server started from a scenario has no saves folder, and server_save needs one
        os.makedirs(os.path.join(srv.write, "saves"), exist_ok=True)
        src = os.path.join(srv.write, "saves", "bare.zip")
        with srv.rcon() as r:
            tick = r.lua("rcon.print(game.tick)").strip()
            r.lua("game.server_save('bare') rcon.print('ok')")
            t0 = time.time()
            while not os.path.exists(src) and time.time() - t0 < 30:
                time.sleep(0.5)
            time.sleep(1)
        shutil.copyfile(src, dest)
    report(f"bare map: saved at tick {tick}, {os.path.getsize(dest) // 1024} kB")
    return tick


def start_save(run, seed=None, report=print):
    """``bare`` and ``start`` into the run's planner, and the start's terrain into game/."""
    sim = os.path.join(run, "sim")
    os.makedirs(sim, exist_ok=True)
    with open(os.path.join(sim, "portal-mods.txt"), "w", encoding="utf-8") as fh:
        fh.write(MODS)
    tmp = os.path.join(sim, "bare-new.zip")
    bare_map(tmp, seed, report)
    out = []
    for args in (("sim", "add-save", tmp, "bare"), ("sim", "start", "bare"), ("sim", "kickoff"),
                 ("sim", "stop"), ("sim", "start"),
                 ("sim", "game", "read-terrain", "--surface", "nauvis", f"--area={TERRAIN_AREA}"),
                 ("sim", "stop")):
        if args == ("sim", "start"):
            # the stock and what the network can build, read again from the start with its kit
            # (the planner's first start read them off the bare map)
            for name in ("avail.json", "stock.json"):
                path = os.path.join(run, "game", "out", name)
                if os.path.exists(path):
                    os.remove(path)
        code, text = fk(run, *args)
        out.append((args, code, text))
        report(f"fk {' '.join(args)}: exit {code}\n  " + "\n  ".join(text.strip().splitlines()[-6:]))
        if code != 0:
            raise SystemExit(f"new_plan_run: fk {' '.join(args)} failed")
    os.remove(tmp)
    return out


def make(run, sha="HEAD", seed=None, start=True, report=print):
    cfg = new_run.make(run, prompt="plan-v1", sha=sha, local={}, player="claude", overlay="plan",
                       loop=False)
    os.makedirs(os.path.join(run, "game", "plan"), exist_ok=True)
    with open(os.path.join(run, "CLAUDE.md"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(CLAUDE)
    with open(os.path.join(run, ".gitignore"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("sim/\nout/\n.toolkit/\n__pycache__/\n")
    subprocess.run(["git", "init", "-q", run], check=True,
                   creationflags=0x08000000 if os.name == "nt" else 0)
    with open(os.path.join(run, "launch.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump({"first": FIRST}, fh, indent=1)
    cfg.update(kind="plan", map_gen=os.path.basename(MAPGEN), seed=seed)
    with open(os.path.join(run, "run.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(cfg, fh, indent=1)
    if start:
        start_save(run, seed, report)
    return cfg


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("run")
    ap.add_argument("--sha", default="HEAD")
    ap.add_argument("--seed", type=int, help="a map seed other than world 3's")
    ap.add_argument("--no-start", action="store_true", help="the folder only, no start save")
    a = ap.parse_args(argv)
    cfg = make(os.path.abspath(a.run), a.sha, a.seed, not a.no_start)
    print(json.dumps(cfg, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
