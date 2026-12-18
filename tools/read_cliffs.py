"""Read from the game the cells each cliff occupies, per cliff prototype and orientation, into
``fk/facts/data/cliffs.json`` (Z1: a cliff in a terrain file is the cells it occupies).

    python tools/read_cliffs.py [--factorio PATH] [--keep]

Starts a private planner game (``fk.planner.game``) under ``.game/cliffs-*`` and, one RCON call
per cliff prototype (handlers only in the planner's scenario, none registered here), creates each
of the prototype's orientations on the ``lab`` surface, one at a time, far from the others, and
reads its position, its bounding box and every cell round it where the game refuses a 1x1 entity
(a transport belt or a wooden chest, ``can_place_entity``). The cells are kept relative to the
cell the cliff's position falls in (``floor`` of each coordinate, G7): the game snaps a cliff to a
grid of whole steps, so the offsets hold wherever the cliff stands. The cliff is destroyed and the
same cells are tested again, so a cell refused for another reason is never counted. The game is
stopped by pid and its folder removed afterwards (unless ``--keep``).
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

OUT = os.path.join(ROOT, "fk", "facts", "data", "cliffs.json")

NAMES = r"""
local names = {}
for n, p in pairs(prototypes.entity) do if p.type == 'cliff' then names[#names + 1] = n end end
table.sort(names)
rcon.print(table.concat(names, ' '))
"""

#: one prototype: its orientations in turn (``%s`` is its name)
ONE = r"""
local s, f = game.get_surface('lab'), game.forces['lab']
local name = %s
s.request_to_generate_chunks({32, 32}, 3)
s.force_generate_chunk_requests()
local ors = {'west-to-east', 'north-to-south', 'east-to-west', 'south-to-north',
  'west-to-north', 'north-to-east', 'east-to-south', 'south-to-west',
  'west-to-south', 'north-to-west', 'east-to-north', 'south-to-east',
  'west-to-none', 'none-to-east', 'east-to-none', 'none-to-west',
  'north-to-none', 'none-to-south', 'south-to-none', 'none-to-north'}
local function refused(x, y)
  for _, t in ipairs({'transport-belt', 'wooden-chest'}) do
    if not s.can_place_entity{name = t, position = {x + 0.5, y + 0.5}, force = f} then return true end
  end
  return false
end
local out = {}
for i, o in ipairs(ors) do
  local ok, e = pcall(s.create_entity, {name = name, position = {16 * ((i - 1) %% 5), 16 * math.floor((i - 1) / 5)},
    cliff_orientation = o})
  if ok and e then
    local p, b = e.position, e.bounding_box
    local cx, cy = math.floor(p.x), math.floor(p.y)
    local cells = {}
    for y = math.floor(b.left_top.y) - 2, math.ceil(b.right_bottom.y) + 1 do
      for x = math.floor(b.left_top.x) - 2, math.ceil(b.right_bottom.x) + 1 do
        if refused(x, y) then cells[#cells + 1] = {x, y} end
      end
    end
    e.destroy()
    local kept = {}
    for _, c in ipairs(cells) do
      if not refused(c[1], c[2]) then kept[#kept + 1] = (c[1] - cx) .. ',' .. (c[2] - cy) end
    end
    out[#out + 1] = string.format('%%s %%.4f %%.4f %%.4f %%.4f %%.4f %%.4f %%s', o, p.x, p.y,
      b.left_top.x, b.left_top.y, b.right_bottom.x, b.right_bottom.y, table.concat(kept, ';'))
  else
    out[#out + 1] = o .. ' none'
  end
end
rcon.print(table.concat(out, '\n'))
"""


def read(factorio=None, keep=False) -> dict:
    from fk.game.server import game_root
    from fk.planner import game as pgame
    os.makedirs(game_root(), exist_ok=True)
    folder = tempfile.mkdtemp(prefix="cliffs-", dir=game_root())
    g = None
    rows = {}
    try:
        g = pgame.start(folder, factorio=factorio)
        version = g.lua("rcon.print(script.active_mods['base'])").strip()
        for name in g.lua(NAMES).split():
            rows[name] = {}
            for line in g.lua(ONE % json.dumps(name)).strip().splitlines():
                w = line.split()
                if len(w) < 2 or w[1] == "none":
                    continue
                cells = [[int(v) for v in c.split(",")] for c in w[7].split(";")] if len(w) > 7 else []
                rows[name][w[0]] = {"position": [float(w[1]), float(w[2])],
                                    "box": [float(v) for v in w[3:7]],
                                    "cells": sorted(cells, key=lambda c: (c[1], c[0]))}
    finally:
        if g is not None:
            g.stop()
        if not keep:
            for _ in range(40):
                shutil.rmtree(folder, ignore_errors=True)
                if not os.path.exists(folder):
                    break
                time.sleep(0.25)
    return {"version": version, "rows": rows}


def table(doc) -> dict:
    """The facts file: by cliff prototype, by orientation, the occupied cells relative to the
    cliff's position cell; the box is kept for the record."""
    empty = [(n, o) for n, os_ in doc["rows"].items() for o, r in os_.items() if not r["cells"]]
    if empty:
        raise SystemExit(f"cliffs the reader found no cell of: {empty}")
    return {
        "version": doc["version"],
        "source": "read from the game over RCON in a private planner game (tools/read_cliffs.py): "
                  "each cliff prototype created in each orientation on the lab surface; cells "
                  "are those round it where can_place_entity refuses a transport-belt or a "
                  "wooden-chest with the cliff and allows both without it, relative to the cell "
                  "its position falls in (floor x, floor y); position and box (left, top, right, "
                  "bottom) as the game gave them at that place",
        "cliffs": {n: {o: {"cells": r["cells"], "box": r["box"], "position": r["position"]}
                       for o, r in sorted(os_.items())}
                   for n, os_ in sorted(doc["rows"].items()) if os_},
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--factorio", default=os.environ.get("FK_FACTORIO"))
    ap.add_argument("--keep", action="store_true", help="keep the game's folder")
    ap.add_argument("--out", default=OUT)
    o = ap.parse_args(argv)
    doc = table(read(o.factorio, o.keep))
    with open(o.out, "w", encoding="utf-8", newline="\n") as f:
        json.dump(doc, f, indent=1)
        f.write("\n")
    for n, os_ in doc["cliffs"].items():
        sizes = ", ".join(f"{o} {len(r['cells'])}" for o, r in os_.items())
        print(f"{n}: {sizes}")
    print(f"wrote {o.out}")


if __name__ == "__main__":
    main()
