"""Check what modules and beacons make of a machine (``fk/facts/work.py``) against the game.

    python tools/measure_work.py [--count 240] [--seed 7] [--write tests/data/work.json]

Builds ``--count`` random set-ups in a private planner game: a machine that takes modules, of a
random quality, on one of its recipes (some that take no productivity), a random fill of its slots,
and up to 12 beacons of random qualities round it with none, one or two random modules each. Then it
reads the game's own figures of each machine (``crafting_speed``, ``productivity_bonus``,
``consumption_bonus``, the quality effect, how many beacons reach it), prints the largest difference
from ``machine_work`` and, with ``--write``, keeps the set-ups with the game's figures: the record
``tests/test_work.py`` holds the code to.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import factgame  # noqa: E402

#: machine -> its recipes (None: a furnace takes what it is given, or the silo's own recipe)
RECIPES = {"assembling-machine-2": ("electronic-circuit", "speed-module"),
           "assembling-machine-3": ("iron-gear-wheel", "transport-belt"),
           "electromagnetic-plant": ("electronic-circuit", "speed-module"),
           "foundry": ("casting-low-density-structure", "casting-pipe"),
           "cryogenic-plant": ("sulfuric-acid",), "chemical-plant": ("plastic-bar",),
           "biochamber": ("nutrients-from-yumako-mash",), "oil-refinery": ("basic-oil-processing",),
           "centrifuge": ("uranium-processing", "kovarex-enrichment-process"),
           "electric-furnace": (None,), "recycler": (None,), "rocket-silo": (None,)}
STEP = 48                       # tiles between two set-ups
BATCH = 30                      # set-ups a call builds


def spots(w, h, r, reach=3, b=3):
    """Beacon corners (from the machine's corner) that reach a machine of w x h, none overlapping."""
    all_ = [(x, y) for x in range(-b - reach + 1, w + reach) for y in range(-b - reach + 1, h + reach)
            if not (-b < x < w and -b < y < h)]
    r.shuffle(all_)
    out = []
    for x, y in all_:
        if all(abs(x - a) >= b or abs(y - c) >= b for a, c in out):
            out.append((x, y))
    return out


def cases(count, seed):
    from fk.facts import facts, work
    from fk.facts.catalog import Catalog
    r = random.Random(seed)
    f, cat, out = facts.load(), Catalog.load(), []
    qs, mods = list(f["qualities"]), list(f["modules"])
    in_beacon = [m for m in mods if work.takes_module(m, f["entities"]["beacon"])]
    for i in range(count):
        m = list(RECIPES)[i % len(RECIPES)]
        recipe = r.choice(RECIPES[m])
        row = f["entities"][m]
        fits = [x for x in mods if work.takes_module(x, row, f["recipes"].get(recipe) or {})]
        w, h = cat.size(m)
        n = r.choice((0, 0, 1, 1, 2, 3, 4, 5, 6, 8, 10, 12))
        def pick(names, k):
            return [f"{r.choice(names)}@{r.choice(qs)}".replace("@normal", "") for _ in range(k)]
        out.append({"machine": pick([m], 1)[0], "recipe": recipe,
                    "modules": pick(fits, r.randint(0, row["module_slots"])),
                    "beacons": [[pick(["beacon"], 1)[0], pick(in_beacon, r.randint(0, 2)), list(at)]
                                for at in spots(w, h, r)[:n]]})
    return out


BUILD = r"""
local cs = helpers.json_to_table(%s)
local s = game.surfaces["work"]
if not s then s = game.create_surface("work", {width = 3000, height = 3000}) s.generate_with_lab_tiles = true end
local function key(k) local n, q = k:match("^(.-)@(.*)$") return n or k, q or "normal" end
local function fill(e, mods) for _, m in ipairs(mods) do local n, q = key(m)
  if e.get_module_inventory().insert{name = n, quality = q, count = 1} == 0 then return 1 end end return 0 end
local bad = 0
for i, c in ipairs(cs) do
  local n = %d + i - 1
  local X, Y = (n %% 20) * %d - 480, math.floor(n / 20) * %d - 480
  s.request_to_generate_chunks({X, Y}, 2) s.force_generate_chunk_requests()
  local name, q = key(c.machine)
  local p = prototypes.entity[name]
  local e = s.create_entity{name = name, position = {X + p.tile_width / 2, Y + p.tile_height / 2}, force = "lab", quality = q}
  if c.recipe and p.type == "assembling-machine" then e.set_recipe(c.recipe) end
  bad = bad + fill(e, c.modules)
  for _, b in ipairs(c.beacons) do
    local bn, bq = key(b[1])
    local z = s.create_entity{name = bn, position = {X + b[3][1] + 1.5, Y + b[3][2] + 1.5}, force = "lab", quality = bq}
    if z then bad = bad + fill(z, b[2]) else bad = bad + 1 end
  end
  s.create_entity{name = "substation", position = {X + 18, Y}, force = "lab", quality = "legendary"}
  s.create_entity{name = "substation", position = {X - 12, Y}, force = "lab", quality = "legendary"}
  local i = s.create_entity{name = "electric-energy-interface", position = {X + 20, Y + 3}, force = "lab"}
  i.electric_buffer_size = 1e12 i.power_production = 1e10 i.energy = 1e12
end
rcon.print(bad)
"""

READ = r"""
local s, o = game.surfaces["work"], {}
for n = %d, %d do
  local X, Y = (n %% 20) * %d - 480, math.floor(n / 20) * %d - 480
  local e = s.find_entities_filtered{area = {{X, Y}, {X + 2, Y + 2}}, type = {"assembling-machine", "furnace", "rocket-silo"}}[1]
  o[#o + 1] = {e.crafting_speed, e.productivity_bonus, e.consumption_bonus, (e.effects or {}).quality or 0, e.beacons_count or 0}
end
rcon.print(helpers.table_to_json(o))
"""


def read(g, cs):
    for i in range(0, len(cs), BATCH):
        text = json.dumps(json.dumps([{k: v for k, v in c.items() if v is not None}
                                      for c in cs[i:i + BATCH]]))
        bad = g.lua(BUILD % (text, i, STEP, STEP)).strip()
        if bad != "0":
            raise SystemExit(f"set-ups from {i}: {bad} things the game would not take")
    g.run_to(g.tick() + 120)
    out = []
    for i in range(0, len(cs), 100):
        out += json.loads(g.lua(READ % (i, min(i + 100, len(cs)) - 1, STEP, STEP)))
    return out


def ours(c):
    from fk.facts import work
    w = work.machine_work(c["machine"], c["recipe"], modules=c["modules"],
                          beacons=[(b, m) for b, m, _ in c["beacons"]])
    return [w.speed, w.productivity, w.consumption - 1.0, w.quality, len(c["beacons"])]


def main(argv=None):
    ap = factgame.options(argparse.ArgumentParser(description=__doc__.split("\n")[0]))
    ap.add_argument("--count", type=int, default=240)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--write", help="keep the set-ups and the game's figures in this file")
    o = ap.parse_args(argv)
    cs = cases(o.count, o.seed)
    with factgame.game(o, "work") as g:
        got = read(g, cs)
        mods = factgame.mods_of(g)
    names = ("speed", "productivity", "consumption", "quality", "beacons")
    worst = [0.0] * 5
    for c, game in zip(cs, got):
        gap = [abs(a - b) for a, b in zip(ours(c), game)]
        worst = [max(a, b) for a, b in zip(worst, gap)]
        if max(gap) > 0.002:
            print("differs:", json.dumps(c), "\n   here", ours(c), "\n   game", game)
    print(f"{len(cs)} set-ups; largest difference: "
          + ", ".join(f"{n} {w:.6f}" for n, w in zip(names, worst)))
    if o.write:
        rows = [dict(c, beacons=[[b, m] for b, m, _ in c["beacons"]],
                     game=[round(v, 6) for v in game]) for c, game in zip(cs, got)]
        with open(o.write, "w", encoding="utf-8", newline="\n") as f:
            f.write('{"source": "tools/measure_work.py --count %d --seed %d, Factorio %s",\n'
                    ' "game": "crafting_speed, productivity_bonus, consumption_bonus, quality effect, '
                    'beacons_count",\n "set_ups": [\n' % (o.count, o.seed, mods.get("base")))
            f.write(",\n".join(json.dumps(r) for r in rows) + "\n]}\n")


if __name__ == "__main__":
    main()
