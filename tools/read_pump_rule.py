"""Read from the game where an offshore pump may stand, into ``fk/facts/data/pump_rule.json``
(Z1, Z4: the ground is data and the build script decides what it means).

    python tools/read_pump_rule.py [--factorio PATH] [--keep] [--attach FOLDER]

Starts a private planner game (``fk.planner.game``) under ``.game/pumprule-*``; handlers only in
the planner's scenario, none registered here; one RCON call per shape, each well under five
seconds.

Water shapes are pasted with ``set_tiles`` on the ``lab`` surface (straight shores facing each
way, outer and inner corners, one- and two-tile inlets, a one-tile pond, a one-tile island and a
one-tile spit, a staircase shore). Round each, every cell and each of the four directions is
tried with ``surface.can_place_entity{..., build_check_type = defines.build_check_type.manual}``
(a player's hand). From the placements allowed and refused, a rule per direction is fitted: the
cells, relative to the pump's cell, that must be water and that must be land, the fewest that
separate every allowed placement from every refused one. The rule is then checked on shores it
was not fitted on (random blobs from a fixed seed) and the count of disagreements kept; the
prototype's own ``tile_buildability_rules`` are kept beside it for the record. Which tiles count
as water and as land is read from each tile prototype's collision layers (``water_tile``,
``ground_tile``) and checked on a straight shore of each water tile.

The game is stopped by pid and its folder removed afterwards (unless ``--keep`` or ``--attach``).
"""
from __future__ import annotations

import argparse
import json
import os
import random
import shutil
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

OUT = os.path.join(ROOT, "fk", "facts", "data", "pump_rule.json")
PUMP = "offshore-pump"
DIRS = (0, 4, 8, 12)
WINDOW = 3                                  # the rule's cells lie within this many cells

INFO = r"""
local p = prototypes.entity[%s]
local rules = {}
for _, r in ipairs(p.tile_buildability_rules or {}) do
  local function ls(m) local t = {} for k in pairs((m or {}).layers or {}) do t[#t + 1] = k end table.sort(t) return t end
  rules[#rules + 1] = {area = {r.area.left_top.x, r.area.left_top.y, r.area.right_bottom.x, r.area.right_bottom.y},
    required = ls(r.required_tiles), colliding = ls(r.colliding_tiles), remove_on_collision = r.remove_on_collision}
end
local tiles = {}
for n, t in pairs(prototypes.tile) do
  local L = t.collision_mask.layers
  if L.water_tile or L.ground_tile then
    if L.water_tile or n:find('^lab') then
      tiles[n] = {water = L.water_tile or false, ground = L.ground_tile or false, fluid = t.fluid and t.fluid.name or nil}
    end
  end
end
rcon.print(helpers.table_to_json{size = {p.tile_width, p.tile_height}, rules = rules, tiles = tiles,
  land = game.get_surface('lab').get_tile(0, 0).name})
"""

#: one shape: paste ``water`` (a list of {x, y}) as tile WATER over land LAND at offset, try every
#: cell of the box and each direction, print the allowed "x,y,d" (relative), then restore
SHAPE = r"""
local s, f = game.get_surface('lab'), game.forces['lab']
local OX, OY, W, LAND, X0, Y0, X1, Y1 = %d, %d, %s, %s, %d, %d, %d, %d
local cells = {%s}
local tiles = {}
for y = Y0 - 4, Y1 + 4 do for x = X0 - 4, X1 + 4 do tiles[#tiles + 1] = {name = LAND, position = {OX + x, OY + y}} end end
s.set_tiles(tiles, false, false, false, false)
local wt = {}
for _, c in ipairs(cells) do wt[#wt + 1] = {name = W, position = {OX + c[1], OY + c[2]}} end
s.set_tiles(wt, false, false, false, false)
local M = defines.build_check_type.manual
local out = {}
for y = Y0, Y1 do for x = X0, X1 do
  for _, d in ipairs({0, 4, 8, 12}) do
    if s.can_place_entity{name = %s, position = {OX + x + 0.5, OY + y + 0.5}, direction = d, force = f,
        build_check_type = M} then out[#out + 1] = x .. ',' .. y .. ',' .. d end
  end
end end
local back = 0
for _, c in ipairs(cells) do if s.get_tile(OX + c[1], OY + c[2]).name == W then back = back + 1 end end
s.set_tiles(tiles, false, false, false, false)
rcon.print(back .. ' ' .. table.concat(out, ' '))
"""


def shapes() -> dict:
    """The fitting shapes: {name: set of water cells}, each within -8..8."""
    R = range(-8, 9)
    out = {
        "shore-north": {(x, y) for x in R for y in R if y < 0},
        "shore-south": {(x, y) for x in R for y in R if y > 0},
        "shore-west": {(x, y) for x in R for y in R if x < 0},
        "shore-east": {(x, y) for x in R for y in R if x > 0},
        "outer-corner": {(x, y) for x in R for y in R if x < 0 or y < 0},
        "inner-corner": {(x, y) for x in R for y in R if x < 0 and y < 0},
        "inlet-1": {(x, y) for x in R for y in R if y < -3 or (x == 0 and y < 3)},
        "inlet-1-side": {(x, y) for x in R for y in R if x > 3 or (y == 0 and x > -3)},
        "inlet-2": {(x, y) for x in R for y in R if y > 3 or (x in (0, 1) and y > -3)},
        "pond-1": {(0, 0)},
        "pond-2": {(0, 0), (1, 0)},
        "pond-2v": {(0, 0), (0, 1)},
        "island-1": {(x, y) for x in R for y in R if (x, y) != (0, 0)},
        "spit-1": {(x, y) for x in R for y in R if y < -3 or (y < 3 and x != 0)},
        "stairs": {(x, y) for x in R for y in R if x + y < 0},
        "stairs-2": {(x, y) for x in R for y in R if x - y > 1},
        "checker": {(x, y) for x in range(-4, 5) for y in range(-4, 5) if (x + y) % 2 == 0},
    }
    # small ponds: the depth and width of water a pump needs
    for w in range(1, 6):
        for h in range(1, 4):
            out[f"pond-{w}x{h}"] = {(x, y) for x in range(w) for y in range(h)}
    out.update(blobs(7, 6))
    return out


def blobs(seed: int, n: int = 3) -> dict:
    """Shores the rule was not fitted on: random blobs of water (a fixed seed)."""
    rng = random.Random(seed)
    out = {}
    for i in range(n):
        cells = set()
        for _ in range(7):
            cx, cy, r = rng.randint(-6, 6), rng.randint(-6, 6), rng.uniform(1.0, 4.5)
            cells |= {(x, y) for x in range(-9, 10) for y in range(-9, 10)
                      if (x - cx) ** 2 + ((y - cy) * rng.uniform(0.6, 1.4)) ** 2 <= r * r}
        out[f"blob-{seed}-{i}"] = cells
    return out


def try_shape(game, water, *, at, tile="water", land="lab-dark-1", pad=2) -> set:
    """The (x, y, d) the game allows a pump at round ``water`` (relative cells), pasted at ``at``."""
    xs = [c[0] for c in water]
    ys = [c[1] for c in water]
    X0, Y0, X1, Y1 = min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad
    cells = ", ".join("{%d, %d}" % c for c in sorted(water))
    got = game.lua(SHAPE % (at[0], at[1], json.dumps(tile), json.dumps(land), X0, Y0, X1, Y1,
                            cells, json.dumps(PUMP))).strip().split()
    if int(got[0]) != len(water):
        raise RuntimeError(f"the game kept {got[0]} of {len(water)} water tiles")
    out = set()
    for t in got[1:]:
        x, y, d = (int(v) for v in t.split(","))
        out.add((x, y, d))
    return out, (X0, Y0, X1, Y1)


def examples(water, allowed, box):
    """Every (x, y, d, allowed?) in box."""
    X0, Y0, X1, Y1 = box
    return [((x, y, d), (x, y, d) in allowed) for y in range(Y0, Y1 + 1)
            for x in range(X0, X1 + 1) for d in DIRS]


def _lits(water, x, y):
    """The literals true at (x, y): ((dx, dy), is water) for every cell of the window."""
    return {((dx, dy), (x + dx, y + dy) in water)
            for dx in range(-WINDOW, WINDOW + 1) for dy in range(-WINDOW, WINDOW + 1)}


def fit(cases) -> dict:
    """cases: [(water, [((x, y, d), allowed), ...])]. Per direction: the literals true in every
    allowed placement (over shapes varied enough, only the ones the game asks for stay), checked
    to refuse every refused placement. Raises where no rule over the window separates them."""
    rule = {}
    for d in DIRS:
        pos, neg = [], []
        for water, ex in cases:
            for (x, y, dd), ok in ex:
                if dd != d:
                    continue
                (pos if ok else neg).append(_lits(water, x, y))
        if not pos:
            raise RuntimeError(f"direction {d}: the game allowed no placement")
        common = set.intersection(*pos)
        for n in neg:
            if common <= n:
                raise RuntimeError(f"direction {d}: no rule over the window separates the cases")
        keep = sorted(common)
        rule[str(d)] = {"water": sorted([list(c) for c, w in keep if w]),
                        "land": sorted([list(c) for c, w in keep if not w])}
    return rule


def check(rule, cases) -> list:
    """The placements where ``rule`` and the game disagree: [((x, y, d), game says)]."""
    bad = []
    for water, ex in cases:
        for (x, y, d), ok in ex:
            r = rule[str(d)]
            mine = all((x + dx, y + dy) in water for dx, dy in r["water"]) and \
                all((x + dx, y + dy) not in water for dx, dy in r["land"])
            if mine != ok:
                bad.append(((x, y, d), ok))
    return bad


def measure(game, progress=print) -> dict:
    info = json.loads(game.lua(INFO % json.dumps(PUMP)).strip())
    version = game.lua("rcon.print(script.active_mods['base'])").strip()
    game.lua("local s = game.get_surface('lab') s.request_to_generate_chunks({-300, -300}, 3) "
             "s.force_generate_chunk_requests() rcon.print('ok')")
    land = info["land"]
    fitting = []
    k = 0
    for name, water in shapes().items():
        allowed, box = try_shape(game, water, at=(-360 + 40 * (k % 4), -360 + 40 * (k // 4)),
                                 land=land)
        k += 1
        fitting.append((water, examples(water, allowed, box)))
        progress(f"{name}: {len(allowed)} allowed")
    rule = fit(fitting)
    bad_fit = check(rule, fitting)
    testing = []
    for name, water in blobs(30).items():
        allowed, box = try_shape(game, water, at=(-360 + 40 * (k % 4), -360 + 40 * (k // 4)),
                                 land=land)
        k += 1
        testing.append((water, examples(water, allowed, box)))
        progress(f"{name}: {len(allowed)} allowed")
    bad_test = check(rule, testing)
    # which tiles are water to a pump: a straight shore of each, pumps tried along it
    tiles = {}
    shore = shapes()["shore-north"]
    for t, row in sorted(info["tiles"].items()):
        if not row["water"] or row["ground"]:
            continue
        allowed, box = try_shape(game, shore, at=(-200, -360), tile=t, land=land)
        ex = examples(shore, allowed, box)
        tiles[t] = {"fluid": row.get("fluid"), "allowed_on_shore": len(allowed),
                    "rule_disagrees": len(check(rule, [(shore, ex)]))}
        progress(f"tile {t}: {len(allowed)} allowed on a straight shore")
    return {"version": version, "info": info, "rule": rule, "fit_cases": sum(len(e) for _, e in fitting),
            "fit_disagree": len(bad_fit), "test_cases": sum(len(e) for _, e in testing),
            "test_disagree": len(bad_test), "tiles": tiles, "land": land}


def table(doc) -> dict:
    return {
        "version": doc["version"],
        "source": "read from the game over RCON in a private planner game "
                  "(tools/read_pump_rule.py): water shapes pasted with set_tiles on the lab "
                  "surface, every cell and direction round them tried with can_place_entity and "
                  "build_check_type manual; the rule fitted per direction (cells relative to "
                  "the pump's cell that must be water, that must be land), then checked on "
                  "random shores it was not fitted on",
        "entity": PUMP,
        "size": doc["info"]["size"],
        "rule": doc["rule"],
        "fitted_on": doc["fit_cases"], "fit_disagreements": doc["fit_disagree"],
        "checked_on": doc["test_cases"], "check_disagreements": doc["test_disagree"],
        "prototype_rules": doc["info"]["rules"],
        "tiles": {n: {"water": r["water"], "ground": r["ground"], "fluid": r.get("fluid"),
                      **({"allowed_on_shore": doc["tiles"][n]["allowed_on_shore"],
                          "rule_disagrees": doc["tiles"][n]["rule_disagrees"]}
                         if n in doc["tiles"] else {})}
                  for n, r in sorted(doc["info"]["tiles"].items())},
        "land_tested": doc["land"],
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--factorio", default=os.environ.get("FK_FACTORIO"))
    ap.add_argument("--keep", action="store_true", help="keep the game's folder")
    ap.add_argument("--attach", help="a running planner's folder to use instead of starting one")
    ap.add_argument("--out", default=OUT)
    o = ap.parse_args(argv)
    from fk.game.server import game_root
    from fk.planner import game as pgame
    folder, g = None, None
    try:
        if o.attach:
            g = pgame.attach(o.attach, factorio=o.factorio)
        else:
            os.makedirs(game_root(), exist_ok=True)
            folder = tempfile.mkdtemp(prefix="pumprule-", dir=game_root())
            g = pgame.start(folder, factorio=o.factorio)
        doc = table(measure(g))
    finally:
        if g is not None and folder is not None:
            g.stop()
        if folder is not None and not o.keep:
            for _ in range(40):
                shutil.rmtree(folder, ignore_errors=True)
                if not os.path.exists(folder):
                    break
                time.sleep(0.25)
    with open(o.out, "w", encoding="utf-8", newline="\n") as f:
        json.dump(doc, f, indent=1, sort_keys=True)
        f.write("\n")
    print(f"rule: {json.dumps(doc['rule'])}")
    print(f"fit disagreements {doc['fit_disagreements']} of {doc['fitted_on']}, "
          f"check disagreements {doc['check_disagreements']} of {doc['checked_on']}")
    print(f"wrote {o.out}")


if __name__ == "__main__":
    main()
