"""Read from the game what a cliff refuses to each kind of entity a player builds, and whether
an underground's span may pass under it, into ``fk/facts/data/cliff_blocks.json`` (Z1, Z4).

    python tools/read_cliff_blocks.py [--factorio PATH] [--keep] [--only-cliff] [--attach FOLDER]

Starts a private planner game (``fk.planner.game``) under ``.game/cliffblocks-*``; handlers only
in the planner's scenario, none registered here; one RCON call per (cliff prototype, entity
kind), each well under five seconds.

**What a cliff refuses.** For each entity kind and each of its directions (one where its box is
square and symmetric, else four), each cliff orientation in turn is made on the ``lab`` surface;
every origin cell round it (the north-west cell of the entity's footprint, G7) is tried with
``surface.can_place_entity{..., build_check_type = defines.build_check_type.manual}``, the check
a player's hand gets (the default check is ``ghost_revive``; ``script`` refuses nothing, and
``create_entity`` builds anything anywhere: measured in the same pass and kept in the file). The
cliff is destroyed and the refused cells tried again: a cell refused for another reason (a drill
with no ore) is never counted. Drills are tried on ore pasted under the whole floor. Kept relative
to the cell the cliff's position falls in (``floor`` of each coordinate).

**Underground spans.** For each underground belt tier and pipe-to-ground, for each cliff
orientation, along every row and column that crosses the cells the cliff refuses that end: the
nearest cell free for the end on each side, an input end and an output end tried there with the
manual check and built, and whether the game pairs them (``neighbours``). Pairs at a distance
past the tier's reach are tried as well and must not pair.

The game is stopped by pid and its folder removed afterwards (unless ``--keep``).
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

OUT = os.path.join(ROOT, "fk", "facts", "data", "cliff_blocks.json")

ORIENTATIONS = ("west-to-east", "north-to-south", "east-to-west", "south-to-north",
                "west-to-north", "north-to-east", "east-to-south", "south-to-west",
                "west-to-south", "north-to-west", "east-to-north", "south-to-east",
                "west-to-none", "none-to-east", "east-to-none", "none-to-west",
                "north-to-none", "none-to-south", "south-to-none", "none-to-north")

#: the kinds tried: one or more of each footprint and collision box a player builds
KINDS = ("transport-belt", "underground-belt", "splitter", "pipe", "pipe-to-ground", "pump",
         "small-electric-pole", "medium-electric-pole", "big-electric-pole", "substation",
         "inserter", "long-handed-inserter", "wooden-chest", "iron-chest", "steel-chest",
         "constant-combinator", "arithmetic-combinator", "small-lamp", "stone-wall",
         "stone-furnace", "steel-furnace", "electric-furnace", "assembling-machine-1",
         "assembling-machine-2", "assembling-machine-3", "chemical-plant", "centrifuge",
         "oil-refinery", "burner-mining-drill", "electric-mining-drill", "storage-tank",
         "beacon", "radar", "lab", "roboport", "boiler", "steam-engine", "solar-panel",
         "accumulator", "straight-rail")

UNDERGROUNDS = ("underground-belt", "fast-underground-belt", "express-underground-belt",
                "turbo-underground-belt", "pipe-to-ground")

PREP = r"""
local s = game.get_surface('lab')
s.request_to_generate_chunks({48, 40}, 4)
s.request_to_generate_chunks({200, 200}, 1)
s.force_generate_chunk_requests()
for _, e in pairs(s.find_entities{{-40, -40}, {140, 120}}) do if e.valid and e.type ~= 'character' then e.destroy() end end
local n = 0
for x = -24, 120 do for y = -24, 100 do
  if s.create_entity{name = 'iron-ore', position = {x + 0.5, y + 0.5}, amount = 100000} then n = n + 1 end
end end
rcon.print(n)
"""

#: what each kind is: size, box, mask, the directions tried, and what create_entity and each
#: check say about it on a cell a cliff occupies (``%s``: the kind's name)
INFO = r"""
local s, f = game.get_surface('lab'), game.forces['lab']
local n = %s
local p = prototypes.entity[n]
if not p then rcon.print('none') return end
local b = p.collision_box
local m = {}
for k in pairs(p.collision_mask.layers) do m[#m + 1] = k end
table.sort(m)
local sym = (b.left_top.x == -b.right_bottom.x and b.left_top.y == -b.right_bottom.y)
local dirs = (sym and p.tile_width == p.tile_height) and {0} or {0, 4, 8, 12}
-- a cell the west-to-east cliff at the far corner occupies, for the checks
local cl = s.create_entity{name = 'cliff', position = {200, 200}, cliff_orientation = 'west-to-east'}
local w, h = p.tile_width, p.tile_height
local res = {}
local found
for y = 194, 206 do for x = 194, 206 do
  if not found and not s.can_place_entity{name = 'wooden-chest', position = {x + .5, y + .5}, force = f,
      build_check_type = defines.build_check_type.manual} then found = {x, y} end
end end
local pos = {found[1] + w / 2, found[2] + h / 2}
for _, bt in ipairs({'script', 'manual', 'manual_ghost', 'script_ghost', 'blueprint_ghost', 'ghost_revive'}) do
  local spec = {name = n, position = pos, force = f, build_check_type = defines.build_check_type[bt]}
  if bt:find('ghost') and bt ~= 'ghost_revive' then
    spec = {name = 'entity-ghost', inner_name = n, position = pos, force = f, build_check_type = defines.build_check_type[bt]}
  end
  local ok, v = pcall(s.can_place_entity, spec)
  res[bt] = ok and v or false
end
local okd, vd = pcall(s.can_place_entity, {name = n, position = pos, force = f})
res.default = okd and vd or false
local ok, e = pcall(s.create_entity, {name = n, position = pos, force = f, raise_built = false})
res.create_entity = (ok and e ~= nil) and true or false
if ok and e then e.destroy() end
cl.destroy()
rcon.print(helpers.table_to_json{size = {w, h}, box = {b.left_top.x, b.left_top.y, b.right_bottom.x, b.right_bottom.y},
  mask = m, dirs = dirs, type = p.type, on_cliff = res})
"""

#: the origin cells round each orientation of a cliff where a kind is refused with the cliff and
#: allowed without it (``%s``: cliff name, kind name, direction, w, h after the direction)
REFUSED = r"""
local s, f = game.get_surface('lab'), game.forces['lab']
local cname, n, d, w, h = %s, %s, %d, %d, %d
local ors = {%s}
local M = defines.build_check_type.manual
local function ok(x, y)
  return s.can_place_entity{name = n, position = {x + w / 2, y + h / 2}, direction = d, force = f,
    build_check_type = M}
end
local R = 6 + math.max(w, h)
local out = {}
for i, o in ipairs(ors) do
  local e = s.create_entity{name = cname, position = {16 * ((i - 1) %% 5), 16 * math.floor((i - 1) / 5)},
    cliff_orientation = o}
  local cx, cy = math.floor(e.position.x), math.floor(e.position.y)
  local bad = {}
  for y = cy - R, cy + R do for x = cx - R, cx + R do
    if not ok(x, y) then bad[#bad + 1] = {x, y} end
  end end
  e.destroy()
  local kept = {}
  for _, c in ipairs(bad) do if ok(c[1], c[2]) then kept[#kept + 1] = (c[1] - cx) .. ',' .. (c[2] - cy) end end
  out[#out + 1] = o .. ' ' .. table.concat(kept, ';')
end
rcon.print(table.concat(out, '\n'))
"""

#: underground spans across each orientation (``%s``: cliff name, end kind, its reach, the
#: orientations' rows of "orientation axis line from to" with the refused run)
SPANS = r"""
local s, f = game.get_surface('lab'), game.forces['lab']
local cname, n, reach = %s, %s, %d
local rows = %s
local M = defines.build_check_type.manual
local pipe = prototypes.entity[n].type == 'pipe-to-ground'
local out = {}
local function try(x0, y0, x1, y1, d)
  -- ends at cells (x0,y0) (in) and (x1,y1) (out), both facing d
  local a = {name = n, position = {x0 + .5, y0 + .5}, direction = d, force = f, build_check_type = M}
  local b = {name = n, position = {x1 + .5, y1 + .5}, direction = d, force = f, build_check_type = M}
  -- a pipe-to-ground faces its above-ground connection: the first end faces back, the second on
  if pipe then a.direction = (d + 8) %% 16 else a.type = 'input' b.type = 'output' end
  if not (s.can_place_entity(a) and s.can_place_entity(b)) then return 'endrefused' end
  a.build_check_type = nil b.build_check_type = nil
  local ea = s.create_entity(a)
  local eb = s.create_entity(b)
  local paired
  if pipe then
    paired = ea.get_fluid_segment_id(1) == eb.get_fluid_segment_id(1)
  else
    paired = ea.underground_belt_neighbour == eb
  end
  ea.destroy() eb.destroy()
  return paired and 'paired' or 'unpaired'
end
for i, r in ipairs(rows) do
  local e = s.create_entity{name = cname, position = {16 * ((r.k - 1) %% 5), 16 * math.floor((r.k - 1) / 5)},
    cliff_orientation = r.o}
  local cx, cy = math.floor(e.position.x), math.floor(e.position.y)
  local res = {}
  for _, t in ipairs(r.tries) do
    -- t = {a, b}: end cells along the line, relative coordinate on the axis
    local x0, y0, x1, y1, d
    if r.axis == 'x' then x0, y0, x1, y1, d = cx + t[1], cy + r.line, cx + t[2], cy + r.line, 4
    else x0, y0, x1, y1, d = cx + r.line, cy + t[1], cx + r.line, cy + t[2], 8 end
    res[#res + 1] = t[1] .. ':' .. t[2] .. '=' .. try(x0, y0, x1, y1, d)
  end
  e.destroy()
  out[#out + 1] = r.o .. ' ' .. r.axis .. ' ' .. r.line .. ' ' .. table.concat(res, ' ')
end
rcon.print(table.concat(out, '\n'))
"""


#: where the game puts a cliff asked for at a position: each prototype made at positions in
#: steps of 3/8 and 5/8 over 18 tiles, in five orientations; prints per prototype the count made,
#: those at floor(q/4)*4 + (2, 2.5), those left where asked, and an example of any other
GRID = r"""
local s = game.get_surface('lab')
s.request_to_generate_chunks({0, 0}, 1)
s.force_generate_chunk_requests()
local names = {}
for nm, p in pairs(prototypes.entity) do if p.type == 'cliff' then names[#names + 1] = nm end end
table.sort(names)
local out = {}
for _, nm in ipairs(names) do
  local n, grid, asked, other = 0, 0, 0, ''
  for _, o in ipairs({'west-to-east', 'north-to-south', 'west-to-north', 'none-to-east', 'south-to-west'}) do
    for qx = -9, 9, 0.375 do for qy = -9, 9, 0.625 do
      local e = s.create_entity{name = nm, position = {qx, qy}, cliff_orientation = o}
      if e then
        n = n + 1
        local p = e.position
        if p.x == math.floor(qx / 4) * 4 + 2 and p.y == math.floor(qy / 4) * 4 + 2.5 then grid = grid + 1
        elseif p.x == qx and p.y == qy then asked = asked + 1
        elseif other == '' then other = qx .. ',' .. qy .. '->' .. p.x .. ',' .. p.y end
        e.destroy()
      end
    end end
  end
  out[#out + 1] = nm .. ' ' .. n .. ' ' .. grid .. ' ' .. asked .. ' ' .. other
end
rcon.print(table.concat(out, '\n'))
"""


def grid(game) -> dict:
    """{cliff prototype: {"step": [4, 4], "offset": [2, 2.5]} where every cliff made stood at
    floor(q / 4) * 4 + offset, {"step": null} where every one stood where it was asked, else what
    was seen}."""
    out = {}
    for line in game.lua(GRID).strip().splitlines():
        w = line.split()
        name, n, on, asked = w[0], int(w[1]), int(w[2]), int(w[3])
        if n and on == n:
            out[name] = {"step": [4, 4], "offset": [2, 2.5], "made": n}
        elif n and asked + on == n and asked > on:
            out[name] = {"step": None, "made": n, "where_asked": asked}
        else:
            out[name] = {"step": "?", "made": n, "on_grid": on, "where_asked": asked,
                         "example": w[4] if len(w) > 4 else ""}
    return out


def _lua_list(xs):
    return ", ".join(json.dumps(x) for x in xs)


def _dims(info, d):
    w, h = info["size"]
    return (h, w) if d in (4, 12) else (w, h)


def measure(game, *, cliffs=("cliff",), kinds=KINDS, undergrounds=UNDERGROUNDS,
            progress=print) -> dict:
    """Every measurement on a running planner game ``game`` (one with ``lua``)."""
    version = game.lua("rcon.print(script.active_mods['base'])").strip()
    snaps = grid(game)
    progress("grid: " + ", ".join(f"{k} {v['step']}" for k, v in snaps.items()))
    game.lua(PREP)
    infos, refused = {}, {}
    for n in kinds:
        raw = game.lua(INFO % json.dumps(n)).strip()
        if raw == "none":
            progress(f"{n}: no such prototype")
            continue
        infos[n] = json.loads(raw)
    for c in cliffs:
        refused[c] = {}
        for n, info in infos.items():
            rows = {}
            for d in info["dirs"]:
                w, h = _dims(info, d)
                got = game.lua(REFUSED % (json.dumps(c), json.dumps(n), d, w, h,
                                          _lua_list(ORIENTATIONS))).strip()
                rows[str(d)] = {}
                for line in got.splitlines():
                    o, _, cells = line.partition(" ")
                    rows[str(d)][o] = sorted(([int(v) for v in x.split(",")]
                                              for x in cells.split(";") if x),
                                             key=lambda p: (p[1], p[0]))
            refused[c][n] = rows
            progress(f"{c} {n}: " + ", ".join(
                f"d{d} {sum(len(v) for v in r.values())}" for d, r in rows.items()))
    spans = {}
    reaches = {}
    for n in undergrounds:
        r = game.lua(f"local p = prototypes.entity[{json.dumps(n)}] "
                     "rcon.print(p and (p.max_underground_distance or "
                     "(p.max_distance_of_underground or 0)) or 'none')").strip()
        if r == "none":
            continue
        if r in ("0", "nil", ""):
            r = game.lua(f"local p = prototypes.entity[{json.dumps(n)}] local m = 0 "
                         "for _, fb in pairs(p.fluidbox_prototypes) do for _, c in pairs(fb.pipe_connections) do "
                         "if c.max_underground_distance and c.max_underground_distance > m then "
                         "m = c.max_underground_distance end end end rcon.print(m)").strip()
        reaches[n] = int(float(r))
    for c in cliffs:
        spans[c] = {}
        for n, reach in reaches.items():
            base = "underground-belt" if n != "pipe-to-ground" else "pipe-to-ground"
            table_ = refused[c].get(base) or refused[c].get("transport-belt")
            spans[c][n] = _spans(game, c, n, reach, table_)
            ok = sum(1 for o in spans[c][n].values() for t in o if t["got"] == t["want"])
            al = sum(len(o) for o in spans[c][n].values())
            progress(f"{c} span {n} (reach {reach}): {ok}/{al} as expected")
    return {"version": version, "kinds": infos, "refused": refused, "spans": spans,
            "reaches": reaches, "grid": snaps}


def _spans(game, cliff, n, reach, table_):
    """Tries along every row and column through the cells refused to the end kind (its
    direction-east table for rows, south for columns where it has them)."""
    rows, want = [], {}
    for k, o in enumerate(ORIENTATIONS, start=1):
        for axis, d in (("x", "4"), ("y", "8")):
            cells = (table_.get(d) or table_["0"])[o]
            lines = sorted({c[1] if axis == "x" else c[0] for c in cells})
            for line in lines:
                along = sorted(c[0] if axis == "x" else c[1] for c in cells
                               if (c[1] if axis == "x" else c[0]) == line)
                a, b = along[0] - 1, along[-1] + 1
                occupied = set(along)
                tries = [(a, b)]
                # the farthest pair the reach allows round the run, and one past it
                span = b - a                         # distance between the two ends
                if span <= reach:
                    tries.append((a - (reach - span), b))
                tries.append((a - (reach + 1 - span), b) if span <= reach + 1 else (a, b))
                tries = list(dict.fromkeys(tries))
                rows.append({"k": k, "o": o, "axis": axis, "line": line,
                             "tries": [list(t) for t in tries]})
                for t in tries:
                    free = t[0] not in occupied and t[1] not in occupied
                    want[(o, axis, line, tuple(t))] = ("paired" if free and t[1] - t[0] <= reach
                                                       else "unpaired")
    out = {}
    for i in range(0, len(rows), 40):
        part = rows[i:i + 40]
        lua_rows = "{" + ", ".join(
            "{k = %d, o = %s, axis = %s, line = %d, tries = {%s}}" % (
                r["k"], json.dumps(r["o"]), json.dumps(r["axis"]), r["line"],
                ", ".join("{%d, %d}" % tuple(t) for t in r["tries"])) for r in part) + "}"
        got = game.lua(SPANS % (json.dumps(cliff), json.dumps(n), reach, lua_rows)).strip()
        for line in got.splitlines():
            w = line.split()
            if len(w) < 3 or not w[2].lstrip("-").isdigit():
                raise RuntimeError(f"spans {cliff} {n}: the game answered {got[:400]!r}")
            o, axis, ln = w[0], w[1], int(w[2])
            for t in w[3:]:
                ab, _, res = t.partition("=")
                a, b = (int(v) for v in ab.split(":"))
                out.setdefault(o, []).append({"axis": axis, "line": ln, "ends": [a, b],
                                              "distance": b - a, "got": res,
                                              "want": want[(o, axis, ln, (a, b))]})
    return out


def _classes(kinds) -> list:
    """Kinds whose refusals are the same everywhere share one class."""
    classes = []
    for n, rows in kinds.items():
        key = json.dumps(rows, sort_keys=True)
        for cl in classes:
            if cl["_key"] == key:
                cl["kinds"].append(n)
                break
        else:
            classes.append({"_key": key, "kinds": [n], "refused": {
                d: {o: ";".join(f"{x},{y}" for x, y in cells) for o, cells in r.items()}
                for d, r in rows.items()}})
    for cl in classes:
        del cl["_key"]
    return classes


def _span_summary(by) -> dict:
    """One tier's tries over every orientation: lines crossed, tries as expected, the lines it
    cannot cross (orientation, axis, line, occupied run)."""
    lines, crossed, ok, tries, uncrossed = 0, 0, 0, 0, []
    for o, ts in sorted(by.items()):
        first = {}
        for t in ts:
            tries += 1
            ok += t["got"] == t["want"]
            first.setdefault((t["axis"], t["line"]), t)
        for (axis, line), t in sorted(first.items()):
            lines += 1
            if t["got"] == "paired":
                crossed += 1
            else:
                uncrossed.append([o, axis, line, t["distance"] - 1])
    return {"lines": lines, "crossed": crossed, "tries": tries, "as_expected": ok,
            "not_crossed": uncrossed}


def table(doc) -> dict:
    """The facts file: the classes of the cliff ``cliff``; every other cliff prototype measured
    is named under ``same_as`` where its refusals are the same, else given classes of its own."""
    refused = doc["refused"]
    base = "cliff" if "cliff" in refused else sorted(refused)[0]
    classes = {base: _classes(refused[base])}
    same_as = {}
    for c in sorted(refused):
        if c == base:
            continue
        mine = _classes(refused[c])
        if mine == classes[base]:
            same_as[c] = base
        else:
            classes[c] = mine
    return {
        "version": doc["version"],
        "source": "read from the game over RCON in a private planner game "
                  "(tools/read_cliff_blocks.py): each kind tried at every origin cell round each "
                  "cliff orientation with can_place_entity and build_check_type manual (a "
                  "player's hand), kept where refused with the cliff and allowed without it; "
                  "cells relative to the cliff's position cell; directions 0 4 8 12 (north east "
                  "south west); undergrounds paired across every row and column of a cliff",
        "kinds": {n: {k: v for k, v in i.items()} for n, i in doc["kinds"].items()},
        "classes": classes,
        "same_as": same_as,
        "reaches": doc["reaches"],
        "spans": {c: {n: _span_summary(by) for n, by in tiers.items()}
                  for c, tiers in doc["spans"].items()},
        "grid": doc.get("grid"),
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--factorio", default=os.environ.get("FK_FACTORIO"))
    ap.add_argument("--keep", action="store_true", help="keep the game's folder")
    ap.add_argument("--attach", help="a running planner's folder to use instead of starting one")
    ap.add_argument("--only-cliff", action="store_true",
                    help="the nauvis 'cliff' alone (default: every cliff prototype but the crater's)")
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
            folder = tempfile.mkdtemp(prefix="cliffblocks-", dir=game_root())
            g = pgame.start(folder, factorio=o.factorio)
        cliffs = ("cliff",)
        if not o.only_cliff:
            cliffs = tuple(g.lua("local t = {} for n, p in pairs(prototypes.entity) do "
                                 "if p.type == 'cliff' and n ~= 'crater-cliff' then t[#t + 1] = n end end "
                                 "table.sort(t) rcon.print(table.concat(t, ' '))").split())
        doc = table(measure(g, cliffs=cliffs))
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
    print(f"wrote {o.out}")


if __name__ == "__main__":
    main()
