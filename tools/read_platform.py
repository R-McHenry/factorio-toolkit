"""Read from the game what a design on a space platform needs, into ``platform.json`` of a data
set (Z7-Z9; ``fk.facts.platform``).

    python tools/read_platform.py [--set NAME | --out DIR] [factgame options]

In a private planner game (``tools/factgame.py``; Space Age on), a space platform is created on
the ``lab`` force (``create_space_platform`` + ``apply_starter_pack``) and its surface's chunks
generated. One RCON call per measurement, each well under five seconds, no handler registered.
What is read:

- **tiles**: the foundation tile and the empty tile of a platform and their collision layers;
  the cells of foundation the starter pack pastes round the hub, relative to the hub's origin cell.
- **surface properties**: the platform surface's own (``get_property``), each planet's
  (``prototypes.space_location[..].surface_properties``) and each property's default.
- **surface conditions**: every placeable entity's ``surface_conditions`` (property, min, max).
  Checked: each placeable entity tried with ``can_place_entity`` (``build_check_type.manual``,
  a player's hand) on open foundation on the platform and on the lab surface (nauvis's
  properties); a refusal where the conditions pass is kept with the entity as ``refused_else``
  (it wants a resource, water, a rail... not the surface).
- **empty space**: every placeable entity tried on empty space alone; those the game lets stand
  there are kept (none expected).
- **edge rules** of the thruster and the asteroid collector: the prototype's
  ``tile_buildability_rules`` turned into cells relative to the entity's origin cell per
  direction (cells whose tile must be foundation, cells whose tile must be empty space). Checked
  per direction: the predicted pattern is pasted with ``set_tiles`` (the rule's foundation cells
  foundation, every other cell of a window two cells wider empty), the entity must be allowed;
  then each cell of the window is flipped alone (foundation <-> empty) and the entity must be
  refused exactly when the cell is one of the rule's; the same with the window's margin
  foundation. Every disagreement is kept. An entity that does not turn (``supports_direction``
  false: the thruster) is measured facing north only; the game ignores a direction given it.
- **foundation over a rule** (``foundation_over_rule``): a thruster and an asteroid collector
  each stand facing north where their rule holds, on foundation joined to the hub's; foundation
  is then asked on the empty cell next to their foundation by the toolkit's own paste Lua
  (``fk/game/lua/foundation.lua``), once as a tile ghost (the hub given foundation, a control
  ghost on a cell of no rule beside it, ``GHOST_TICKS`` run) and once pasted at once (``FREE``,
  the planner's way): recorded whether the entity still stands and what the cell holds.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import factgame  # noqa: E402

from fk.geom import cells as C  # noqa: E402

FILE = "platform.json"
FOUNDATION = "space-platform-foundation"
EMPTY = "empty-space"
EDGE = ("thruster", "asteroid-collector")
DIRS = (0, 4, 8, 12)
BATCH = 40

MAKE = r"""
local f = game.forces['lab']
local p = f.create_space_platform{name = 'fk-facts', planet = 'nauvis',
                                  starter_pack = 'space-platform-starter-pack'}
p.apply_starter_pack()
local s = p.surface
s.request_to_generate_chunks({0, 0}, 9)
s.force_generate_chunk_requests()
local L = game.get_surface('lab')
L.request_to_generate_chunks({0, 0}, 4)
L.force_generate_chunk_requests()
rcon.print(s.name)
"""

INFO = r"""
local s = game.get_surface(%s)
local function layers(m) local t = {} for k in pairs((m or {}).layers or {}) do t[#t + 1] = k end table.sort(t) return t end
local tiles = {}
for _, n in ipairs({%s, %s}) do tiles[n] = {layers = layers(prototypes.tile[n].collision_mask)} end
local hub, found = nil, {}
for _, e in pairs(s.find_entities_filtered{name = 'space-platform-hub'}) do hub = {e.position.x, e.position.y} end
for _, t in pairs(s.find_tiles_filtered{name = %s, area = {{-40, -40}, {40, 40}}}) do found[#found + 1] = {t.position.x, t.position.y} end
local props, defaults = {}, {}
for n, sp in pairs(prototypes.surface_property) do props[n] = s.get_property(n) defaults[n] = sp.default_value end
local planets = {}
for n, loc in pairs(prototypes.space_location) do
  if loc.type == 'planet' then planets[n] = loc.surface_properties or {} end
end
local conds, sizes, rules, flags = {}, {}, {}, {}
for n, e in pairs(prototypes.entity) do
  if e.items_to_place_this and #e.items_to_place_this > 0 then
    local c = {}
    for _, sc in ipairs(e.surface_conditions or {}) do c[#c + 1] = {sc.property, sc.min, sc.max} end
    conds[n] = c
    sizes[n] = {e.tile_width, e.tile_height, e.type}
  end
end
for _, n in ipairs({%s, %s}) do
  local e = prototypes.entity[n]
  local r = {}
  for _, b in ipairs(e.tile_buildability_rules or {}) do
    r[#r + 1] = {area = {b.area.left_top.x, b.area.left_top.y, b.area.right_bottom.x, b.area.right_bottom.y},
                 required = layers(b.required_tiles), colliding = layers(b.colliding_tiles),
                 remove_on_collision = b.remove_on_collision}
  end
  rules[n] = r
  flags[n] = {rotatable = e.supports_direction, flags = e.flags}
end
rcon.print(helpers.table_to_json{tiles = tiles, hub = hub, foundation = found, props = props,
  defaults = defaults, planets = planets, conditions = conds, sizes = sizes, rules = rules,
  flags = flags, version = script.active_mods['base']})
"""

# open ground of one tile over a box, then each entity tried at the box's middle
TRY = r"""
local a = helpers.json_to_table(%s)
local s = game.get_surface(a.surface)
local tiles = {}
if a.tile then
  for x = a.box[1], a.box[3] do for y = a.box[2], a.box[4] do tiles[#tiles + 1] = {name = a.tile, position = {x, y}} end end
  s.set_tiles(tiles, false, false, false, false)
end
local out = {}
for _, q in ipairs(a.tries) do
  out[q[1]] = s.can_place_entity{name = q[1], position = {q[2], q[3]}, direction = 0, force = 'lab',
                                 build_check_type = defines.build_check_type.manual}
end
rcon.print(helpers.table_to_json(out))
"""

FLIP = r"""
local a = helpers.json_to_table(%s)
local s = game.get_surface(a.surface)
local F, E = a.found_tile, a.empty_tile
local found = {}
for _, c in ipairs(a.found) do found[c[1] .. ',' .. c[2]] = true end
local function paste(margin)
  local t = {}
  for x = a.win[1], a.win[3] do for y = a.win[2], a.win[4] do
    local k = x .. ',' .. y
    local name = found[k] and F or (a.rule[k] and E or margin)
    t[#t + 1] = {name = name, position = {x, y}}
  end end
  s.set_tiles(t, false, false, false, false)
end
local function ok()
  return s.can_place_entity{name = a.name, position = a.pos, direction = a.dir, force = 'lab',
                            build_check_type = defines.build_check_type.manual}
end
local res = {}
for _, margin in ipairs({E, F}) do
  paste(margin)
  local r = {base = ok(), refused = {}}
  for x = a.win[1], a.win[3] do for y = a.win[2], a.win[4] do
    local was = s.get_tile(x, y).name
    s.set_tiles({{name = (was == F) and E or F, position = {x, y}}}, false, false, false, false)
    if not ok() then r.refused[#r.refused + 1] = {x, y} end
    s.set_tiles({{name = was, position = {x, y}}}, false, false, false, false)
  end end
  res[margin] = r
end
rcon.print(helpers.table_to_json(res))
"""


# Foundation pasted on a standing thruster's or collector's empty cells (Z9): the rigs stand on
# foundation of their own, joined to the hub's by a bridge, each entity made where its rule holds;
# the hub is given foundation to build ghosts from.
RIG = r"""
local a = helpers.json_to_table(%s)
local s = game.get_surface(a.surface)
local t = {}
for _, c in ipairs(a.found) do t[#t + 1] = {name = a.found_tile, position = c} end
s.set_tiles(t, false, false, false, false)
local out = {}
for _, r in ipairs(a.rigs) do
  local e = s.create_entity{name = r.name, position = r.pos, direction = r.dir, force = 'lab'}
  out[#out + 1] = e and e.valid and e.unit_number or false
end
local hub = s.find_entities_filtered{name = 'space-platform-hub'}[1]
local held = 0
if hub then
  local inv = hub.get_inventory(defines.inventory.hub_main)
  held = inv.insert{name = a.found_tile, count = 200}
end
rcon.print(helpers.table_to_json{made = out, hub_given = held,
  paused = s.platform and s.platform.paused, state = s.platform and s.platform.state})
"""

# a rig's state: the entity there, the tile on each hit cell, a tile ghost left there
RIG_READ = r"""
local a = helpers.json_to_table(%s)
local s = game.get_surface(a.surface)
local out = {}
for _, r in ipairs(a.rigs) do
  local here = s.find_entities_filtered{name = r.name, position = r.pos, radius = 0.5}
  local tiles, ghosts = {}, 0
  for _, c in ipairs(r.hit) do
    tiles[#tiles + 1] = s.get_tile(c[1], c[2]).name
    ghosts = ghosts + #s.find_entities_filtered{type = 'tile-ghost', position = {c[1] + 0.5, c[2] + 0.5}, radius = 0.4}
  end
  out[#out + 1] = {stands = #here > 0, tiles = tiles, ghosts = ghosts}
end
rcon.print(helpers.table_to_json(out))
"""

#: game ticks a rig whose foundation went in as ghosts is left for the hub to build them
GHOST_TICKS = 3600


def measure_removal(g, surf, info, progress=print) -> dict:
    """What pasting foundation on a standing thruster's or asteroid collector's empty cells does,
    in the game (Z9). Each entity stands facing north where its rule holds, on its own
    foundation joined to the hub's by a bridge; then foundation is asked on the empty cell next to
    its foundation by the toolkit's own paste Lua (``fk/game/lua/foundation.lua``): as a tile ghost
    the hub builds from what it holds (``FREE`` false, the hub given foundation, ``GHOST_TICKS``
    run), and pasted at once (``FREE`` true, the planner's way). -> {name: {"ghost": state,
    "free": state}}, each state {"stands": the entity is still there, "tiles": the hit cell's tile
    after, "ghosts": tile ghosts left there, "paste": foundation.lua's reply}."""
    from fk.game import link
    found = info["foundation"]
    xs = [int(x) for x, _ in found]
    ys = [int(y) for _, y in found]
    xl, xr, ytop, ybot = min(xs), max(xs), min(ys), max(ys)
    floor, rigs = set(), []
    # thrusters south of the hub, exhaust south; the bridge runs along their bodies' top row
    tf, te = (set(map(tuple, r)) for r in rule_cells(info["rules"]["thruster"],
                                                       tuple(info["sizes"]["thruster"][:2]), 0))
    ty0 = min(y for _, y in tf)
    for k, way in enumerate(("ghost", "free")):
        ox, oy = xl - 6 - 6 * k, ybot + 1 - ty0
        floor |= {(ox + x, oy + y) for x, y in tf}
        top = oy + ty0
        floor |= {(x, top) for x in range(ox, xl + 1)}
        hit = min(((ox + x, oy + y) for x, y in te), key=lambda c: (c[1], c[0]))
        rigs.append({"name": "thruster", "way": way, "origin": (ox, oy), "hit": [list(hit)]})
    # collectors north of the hub, mouth north; a bridge column down to the hub's foundation
    cf, ce = (set(map(tuple, r)) for r in rule_cells(info["rules"]["asteroid-collector"],
                                                       tuple(info["sizes"]["asteroid-collector"][:2]), 0))
    cy1 = max(y for _, y in cf)
    for k, way in enumerate(("ghost", "free")):
        ox = xl + 1 if k == 0 else xr - 1
        oy = ytop - 3 - cy1
        floor |= {(ox + x, oy + y) for x, y in cf}
        floor |= {(ox, y) for y in range(oy + cy1 + 1, ytop)}
        hit = max(((ox + x, oy + y) for x, y in ce if x == 0), key=lambda c: c[1])
        rigs.append({"name": "asteroid-collector", "way": way, "origin": (ox, oy),
                     "hit": [list(hit)]})
    # a control: a ghost on a cell of no rule beside the hub's foundation, which the hub builds
    rigs.append({"name": "space-platform-hub", "way": "control", "origin": None,
                 "hit": [[xr + 1, ytop]]})
    for r in rigs:
        if r["origin"] is None:
            r["pos"] = [float(v) for v in info["hub"]]
            continue
        size = tuple(info["sizes"][r["name"]][:2])
        r["pos"] = list(C.centre_of(tuple(r["origin"]), size, 0))
        r["dir"] = 0
    arg = {"surface": surf, "found_tile": FOUNDATION, "found": sorted(map(list, floor)),
           "rigs": [{"name": r["name"], "pos": r["pos"], "dir": 0} for r in rigs
                    if r["origin"] is not None]}
    made = json.loads(g.lua(RIG % json.dumps(json.dumps(arg))).strip())
    read_arg = json.dumps(json.dumps({"surface": surf, "rigs": [
        {"name": r["name"], "pos": r["pos"], "hit": r["hit"]} for r in rigs]}))
    before = json.loads(g.lua(RIG_READ % read_arg).strip())
    for r in rigs:
        runs = json.dumps([[c[1], c[0], c[0]] for c in r["hit"]])
        code = link.lua_text("foundation", SURFACE=link.q(surf), FORCE=link.q("lab"),
                             FREE="true" if r["way"] == "free" else "false", RUNS=link.q(runs))
        r["paste"] = json.loads(g.lua(code).strip())
    right_after = json.loads(g.lua(RIG_READ % read_arg).strip())
    g.run_to(g.tick() + GHOST_TICKS)
    after = json.loads(g.lua(RIG_READ % read_arg).strip())
    out = {}
    for r, m, b, n, a in zip(rigs, list(made["made"]) + [True], before, right_after, after):
        out.setdefault(r["name"], {})[r["way"]] = {
            "made": bool(m), "stood_before": b["stands"], "hit": r["hit"],
            "paste": r["paste"], "at_once": n, "after_ticks": GHOST_TICKS, "after": a}
        progress(f"{r['name']} by {r['way']}: made {bool(m)}, then stands {n['stands']} "
                 f"tile {n['tiles']} ghosts {n['ghosts']}; after {GHOST_TICKS} ticks stands "
                 f"{a['stands']} tile {a['tiles']} ghosts {a['ghosts']}")
    out["hub_given"] = made["hub_given"]
    out["platform"] = {"paused": made.get("paused"), "state": made.get("state")}
    progress(f"hub given {made['hub_given']} foundation; platform {out['platform']}")
    return out


def rule_cells(rules, size, d, *, foundation_layers=("ground_tile",), empty_layer="empty_space"):
    """A prototype's tile rules as cells relative to the origin cell (0, 0) facing ``d``:
    (foundation cells, empty cells). A tile is in a rule's area when its centre is."""
    cx, cy = C.centre_of((0, 0), size, d)
    found, empty = set(), set()
    q = C.quarters(d)
    reach = 2 + max(max(abs(v) for v in r["area"]) for r in rules)
    span = range(-math.ceil(reach), math.ceil(reach) + 1)
    for r in rules:
        x0, y0, x1, y1 = r["area"]
        need_empty = empty_layer in r["required"]
        for x in span:
            for y in span:
                # the cell's centre relative to the entity's centre, turned back to north
                dx, dy = x + 0.5 - cx, y + 0.5 - cy
                for _ in range(q):
                    dx, dy = dy, -dx
                if x0 <= dx <= x1 and y0 <= dy <= y1:
                    (empty if need_empty else found).add((x, y))
    return found, empty


def measure(g, progress=print) -> dict:
    surf = g.lua(MAKE).strip()
    info = json.loads(g.lua(INFO % (json.dumps(surf), json.dumps(FOUNDATION), json.dumps(EMPTY),
                                    json.dumps(FOUNDATION), json.dumps(EDGE[0]),
                                    json.dumps(EDGE[1]))).strip())
    names = sorted(info["sizes"])
    # surface conditions: open foundation on the platform, open lab tiles on the lab surface,
    # empty space alone on the platform
    tried = {"platform": {}, "lab": {}, "empty": {}}
    where = {"platform": (surf, FOUNDATION, (60, -30, 140, 50), (100, 10)),
             "lab": ("lab", None, None, (-200, 200)),
             "empty": (surf, EMPTY, (160, -30, 240, 50), (200, 10))}
    for key, (sname, tile, box, mid) in where.items():
        for i in range(0, len(names), BATCH):
            part = names[i:i + BATCH]
            tries = []
            for n in part:
                w, h, _ = info["sizes"][n]
                x, y = C.centre_of(mid, (w, h), 0)
                tries.append([n, x, y])
            arg = {"surface": sname, "tile": tile if i == 0 else None, "box": box, "tries": tries}
            tried[key].update(json.loads(g.lua(TRY % json.dumps(json.dumps(arg))).strip()))
        progress(f"{key}: {sum(tried[key].values())} of {len(names)} allowed")
    # edge rules
    edges = {}
    for k, n in enumerate(EDGE):
        w, h, _ = info["sizes"][n]
        rows = {}
        # an entity that does not turn (the thruster) faces north whatever it is told: the
        # game ignores the direction (measured: told 4, 8, 12 it keeps the north rule)
        dirs = DIRS if info["flags"][n]["rotatable"] else (0,)
        for j, d in enumerate(dirs):
            found, empty = rule_cells(info["rules"][n], (w, h), d)
            origin = (-165 + 110 * j, -165 + 330 * k)
            allc = found | empty
            xs = [c[0] for c in allc]
            ys = [c[1] for c in allc]
            win = (origin[0] + min(xs) - 2, origin[1] + min(ys) - 2,
                   origin[0] + max(xs) + 2, origin[1] + max(ys) + 2)
            pos = C.centre_of(origin, (w, h), d)
            arg = {"surface": surf, "name": n, "pos": list(pos), "dir": d,
                   "found_tile": FOUNDATION, "empty_tile": EMPTY,
                   "found": [[origin[0] + x, origin[1] + y] for x, y in sorted(found)],
                   "rule": {f"{origin[0] + x},{origin[1] + y}": True for x, y in empty},
                   "win": list(win)}
            got = json.loads(g.lua(FLIP % json.dumps(json.dumps(arg))).strip())
            disagree = []
            flips = (win[2] - win[0] + 1) * (win[3] - win[1] + 1)
            for margin, r in got.items():
                if not r["base"]:
                    disagree.append({"margin": margin, "base": "refused"})
                refused = {(x - origin[0], y - origin[1]) for x, y in r["refused"]}
                for c in sorted(refused - allc):
                    disagree.append({"margin": margin, "cell": list(c), "flip": "refused, outside the rule"})
                for c in sorted(allc - refused):
                    disagree.append({"margin": margin, "cell": list(c), "flip": "allowed, inside the rule"})
            rows[str(d)] = {"foundation": sorted(map(list, found)), "empty": sorted(map(list, empty)),
                            "flips": 2 * flips, "disagreements": disagree}
            progress(f"{n} facing {d}: {2 * flips} flips, {len(disagree)} disagreements")
        edges[n] = {"size": [w, h], "rotatable": info["flags"][n]["rotatable"],
                    "prototype_rules": info["rules"][n], "directions": rows}
    removal = measure_removal(g, surf, info, progress)
    return {"info": info, "surface": surf, "tried": tried, "edges": edges, "removal": removal,
            "mods": factgame.mods_of(g)}


def outcome(state, control_built=True) -> str:
    """One rig's reading as a word: ``removed`` (the entity is gone), ``pasted`` (the foundation is
    pasted on its rule's cell and it still stands), ``refused`` (the cell stays empty space, the
    entity stands; a ghost waits there unbuilt, while the control ghost was built), or
    ``unmeasured`` (a ghost waits, but so did the control: the hub built nothing)."""
    a = state["after"]
    if not a["stands"]:
        return "removed"
    if all(t == FOUNDATION for t in a["tiles"]):
        return "pasted"
    return "refused" if control_built else "unmeasured"


def over_rule_table(removal) -> dict:
    """``foundation_over_rule`` of ``platform.json``: for the thruster and the asteroid collector,
    what foundation asked on a standing one's empty cell does, by tile ghost (``ghost``) and pasted
    at once (``free``), with the readings."""
    control = removal["space-platform-hub"]["control"]["after"]
    built = all(t == FOUNDATION for t in control["tiles"])
    out = {"control_ghost_built": built, "ticks": GHOST_TICKS}
    for name in EDGE:
        rows = removal[name]
        out[name] = {way: outcome(rows[way], built) for way in ("ghost", "free")}
        out[name]["readings"] = rows
    return out


def _passes(conds, props, defaults) -> bool:
    for prop, lo, hi in conds:
        v = props.get(prop, defaults.get(prop))
        if v is None or v < lo or v > hi:
            return False
    return True


def table(doc) -> dict:
    info, tried = doc["info"], doc["tried"]
    defaults = info["defaults"]
    plat = info["props"]
    nauvis = dict(defaults, **info["planets"].get("nauvis", {}))
    conds = {n: c for n, c in sorted(info["conditions"].items()) if c}
    checks = {}
    for key, props in (("platform", plat), ("lab", nauvis)):
        else_, wrong = [], []
        for n in sorted(info["sizes"]):
            want = _passes(info["conditions"][n], props, defaults)
            got = tried[key].get(n)
            if want and not got:
                else_.append(n)
            elif got and not want:
                wrong.append(n)
        checks[key] = {"refused_else": else_, "allowed_against_conditions": wrong}
    # the starter pack's foundation, relative to the hub's origin cell
    hsize = tuple(info["sizes"]["space-platform-hub"][:2])
    hub = C.origin_of(info["hub"][0], info["hub"][1], hsize, 0)
    starter = sorted([int(x) - hub[0], int(y) - hub[1]] for x, y in info["foundation"])
    mods = doc["mods"]
    ver = mods.get("base")
    return {
        "version": ver,
        "mods": f"{', '.join(sorted(mods))} ({ver})",
        "source": "read from the game over RCON in a private planner game (tools/read_platform.py): "
                  "a space platform made on the lab force with its starter pack; tile prototypes' "
                  "collision layers; surface properties of the platform surface and of each "
                  "planet; every placeable entity's surface_conditions, checked with "
                  "can_place_entity (manual) on open foundation, on the lab surface and on empty "
                  "space; the thruster's and asteroid collector's tile_buildability_rules as "
                  "cells per direction, checked by pasting the predicted tiles and flipping each "
                  "cell of a window round them alone; foundation asked by the paste's Lua (tile ghost, and "
                  "pasted at once) on a standing thruster's and collector's empty cell",
        "tiles": {"foundation": FOUNDATION, "empty": EMPTY, "layers": info["tiles"]},
        "hub": {"name": "space-platform-hub", "size": list(hsize), "starter_foundation": starter},
        "properties": {"space-platform": plat,
                       **{n: dict(defaults, **p) for n, p in sorted(info["planets"].items())}},
        "property_defaults": defaults,
        "conditions": conds,
        "checks": checks,
        "stand_on_empty": sorted(n for n, ok in tried["empty"].items() if ok),
        "edge_rules": doc["edges"],
        "foundation_over_rule": over_rule_table(doc["removal"]),
    }


def main(argv=None):
    ap = factgame.options(argparse.ArgumentParser(description=__doc__.split("\n")[0]))
    o = ap.parse_args(argv)
    with factgame.game(o, "platform") as g:
        doc = table(measure(g))
    p = factgame.write_json(o, FILE, doc)
    for k, c in doc["checks"].items():
        print(f"{k}: refused for another reason {len(c['refused_else'])}, allowed against the "
              f"conditions {c['allowed_against_conditions']}")
    print(f"stand on empty space: {doc['stand_on_empty']}")
    for n, e in doc["edge_rules"].items():
        print(n, {d: len(r["disagreements"]) for d, r in e["directions"].items()})
    for n in EDGE:
        r = doc["foundation_over_rule"][n]
        print(f"foundation on a standing {n}'s empty cell: by ghost {r['ghost']}, pasted at once "
              f"{r['free']}")
    print(f"wrote {p}")


if __name__ == "__main__":
    main()
