"""rehearse_plan: a planned run's kickoff and the player's first steps, on this machine (no server
but the laptop's own hidden ones).

    python tools/rehearse_plan.py [--keep]

1. kickoff/new_plan_run.py: a run folder (out/rehearsal-plan-run, the toolkit pinned at HEAD), the
   bare map on a hidden laptop server, the kit set up in the planner (``start``), the terrain read.
2. As the player, with the run's own ``bin/fk.py`` only:
   - the boot makers example (docs/examples/boot-makers.fk) put into the world beside the kit, and
     ``fk build``: the verdict;
   - a first plan, ``game/plan/plan.sim``: from start, the world pasted (the plant and the boot
     makers), a save once 10 gears are made, 8 game minutes; ``fk sim play --fresh --to-end``;
   - a Lua read of the plant and what was made.
3. Numbers into out/rehearsal-plan.json; the planner stopped at the end, whatever happens.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from kickoff import new_plan_run  # noqa: E402

RUN = os.path.join(ROOT, "out", "rehearsal-plan-run")
REPORT = {}

#: the boot makers beside the kit, inside its roboport's logistic area and clear of the plant's
#: pole line (world tiles: map + 1000)
BOOT = """
import BootMaker, BootLabs from "boot-makers.fk"
gears = BootMaker<recipe=iron-gear-wheel, ins=iron-plate, out=iron-gear-wheel, cap=40> @(983, 1012)
cable = BootMaker<recipe=copper-cable, ins=copper-plate, out=copper-cable, cap=80> @(989, 1012)
circ  = BootMaker<recipe=electronic-circuit, ins="iron-plate,copper-cable", out=electronic-circuit, cap=40> @(995, 1012)
labs  = BootLabs @(983, 1021)
"""

PLAN = """from start
speed 1000
paste ../world.fkp @-1000,-1000 as world
[ when made:iron-gear-wheel>=10, save gears10 ]
end +8m
"""

READ = """local s = game.surfaces.nauvis
local re = s.find_entities_filtered{name = 'nuclear-reactor'}[1]
local t = s.find_entities_filtered{name = 'steam-turbine'}
local on = 0 for _, e in pairs(t) do if e.status == defines.entity_status.working then on = on + 1 end end
local st = game.forces.player.get_item_production_statistics('nauvis')
rcon.print(string.format('reactor=%.0f turbines=%d/%d ghosts=%d gears=%d cable=%d circuits=%d',
  re and re.temperature or -1, on, #t, s.count_entities_filtered{type = 'entity-ghost'},
  st.get_input_count('iron-gear-wheel'), st.get_input_count('copper-cable'),
  st.get_input_count('electronic-circuit')))
"""


def note(step, **kw):
    REPORT.setdefault(step, {}).update(kw)
    print(f"[{step}] " + ", ".join(f"{k}={v}" for k, v in kw.items()), flush=True)


def fk(*args, timeout=900, cwd=None):
    t0 = time.time()
    p = subprocess.run([sys.executable, os.path.join(RUN, "bin", "fk.py")] + list(args),
                       env=dict(os.environ, FK_RUN=RUN), cwd=cwd or RUN, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, text=True, timeout=timeout,
                       creationflags=0x08000000 if os.name == "nt" else 0)
    return p.returncode, p.stdout, round(time.time() - t0, 1)


def main(argv):
    shutil.rmtree(RUN, ignore_errors=True)
    lines = []
    t0 = time.time()
    cfg = new_plan_run.make(RUN, report=lines.append)
    text = "\n".join(lines)
    REPORT["kickoff_text"] = text
    kick = {"seconds": round(time.time() - t0, 1), "toolkit": cfg["toolkit_sha"]}
    for key, pat in (("bare_tick", r"bare map: saved at tick (\d+)"),
                     ("bootstrap", r"kickoff bootstrap: .*?built (\d+/\d+)"),
                     ("chests_short", r"kickoff kit: chests (\d+ short \{.*?\})"),
                     ("spider", r"kickoff spider: (.*)"),
                     ("construction_robots", r"'construction_robots': (\d+)"),
                     ("logistic_robots", r"'logistic_robots': (\d+)"),
                     ("start_tick", r"saved state start at tick (\d+)"),
                     ("mods", r"\(mods: ([^)]*)\)")):
        m = re.search(pat, text)
        kick[key] = m.group(1).strip() if m else None
    kick["patches"] = [l.strip() for l in text.splitlines()
                       if re.match(r"\s*(iron-ore|copper-ore|stone|coal|crude-oil|uranium-ore):", l)]
    note("kickoff", **kick)
    try:
        shutil.copy(os.path.join(RUN, "docs", "examples", "boot-makers.fk"),
                    os.path.join(RUN, "game", "boot-makers.fk"))
        with open(os.path.join(RUN, "game", "world.fk"), "a", encoding="utf-8") as fh:
            fh.write(BOOT)
        code, text, s = fk("build", "--wait")
        REPORT["build_text"] = text
        verdict = next((l for l in text.splitlines() if l.startswith("verdict:")), None)
        short = re.search(r"short\[([^\]]*)\]", text)
        note("build", exit=code, seconds=s, verdict=verdict, short=short.group(1) if short else None)
        with open(os.path.join(RUN, "game", "plan", "plan.sim"), "w", encoding="utf-8") as fh:
            fh.write(PLAN)
        code, text, s = fk("sim", "play", "plan/plan.sim", "--fresh", "--to-end", timeout=1800)
        REPORT["play_text"] = text
        paste = re.search(r"paste world: (\d+) rows, (\d+) new ghosts", text)
        when = re.search(r"when made:iron-gear-wheel>=10: holds, (\S+)", text)
        took = re.search(r"this play ([\d.]+) s", text)
        note("play", exit=code, wall_s=s, play_s=took.group(1) if took else None,
             paste_rows_ghosts=paste.groups() if paste else None,
             gears10_after=when.group(1) if when else None,
             minutes=[l for l in text.splitlines() if re.match(r"0h\d\dm tick", l)])
        with open(os.path.join(RUN, "game", "rehearse-read.lua"), "w", encoding="utf-8") as fh:
            fh.write(READ)
        code, text, s = fk("sim", "game", "lua", "--file", "rehearse-read.lua",
                           cwd=os.path.join(RUN, "game"))
        note("read", exit=code, at_end=text.strip().splitlines()[-1] if text.strip() else "")
    finally:
        fk("sim", "stop")
        fk("sim", "stop")
    with open(os.path.join(ROOT, "out", "rehearsal-plan.json"), "w", encoding="utf-8") as fh:
        json.dump(REPORT, fh, indent=1, default=str)
    print("report: out/rehearsal-plan.json")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
