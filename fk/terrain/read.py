"""A game's map -> a terrain file (Z2).

An area in, a terrain file out. A cliff is the cells it occupies, which lie round its position
by orientation (Z1, G1): the game's own measure of each cliff prototype in each orientation
(``fk.facts.cliffs``), clipped to the box. The call changes nothing in the game and generates no chunk:
the Lua asks ``is_chunk_generated`` first and reads nothing of a chunk that is not, and the
cells of such chunks are listed as ``ungenerated`` (Z1). The read goes one chunk at a time, one
kind of thing at a time, and a reply that would be too long for the link is taken in slices.

The Lua answers in game positions; every position is turned into a cell here, through
``fk.geom.boundary`` (G7). A game that runs beside the toolkit has the same ground read straight
from its memory (X23, ``fk.terrain.memory``). Nothing here draws a conclusion from the ground (Z4): which tiles
block is the game's own collision mask, the rest is what the game lists.
"""
from __future__ import annotations

import dataclasses
import json
import math

from ..facts import cliffs as _cliffs
from ..game import memory
from ..geom import boundary
from ..report import Broken, Misuse
from .file import Terrain
from .memory import ground

__all__ = ["read_terrain", "read_with_ground", "lua_read", "KINDS", "REFERENCE", "CHUNK", "SLICE"]

#: tiles per chunk side
CHUNK = 32
#: bytes of items one reply may hold (the link's one-packet answer is about 4 KB)
SLICE = 3000
#: Entities whose collision masks decide which tiles block: what factories are built of.
REFERENCE = ("assembling-machine-1", "transport-belt", "underground-belt", "splitter",
             "fast-inserter", "medium-electric-pole", "electric-mining-drill", "stone-furnace")
#: the kinds of thing read, in the order they are read
KINDS = ("blocked", "resource", "cliff", "tree", "rock", "nest")


def _q(s) -> str:
    return json.dumps(str(s))


#: Lua: ``names``, the tiles that block what factories are built of
BLOCKING = f"""local ref, names = {{}}, {{}}
  for _, n in pairs({{{", ".join(_q(n) for n in REFERENCE)}}}) do
    local p = prototypes.entity[n]
    if p then for l in pairs(p.collision_mask.layers) do ref[l] = true end end
  end
  for name, tp in pairs(prototypes.tile) do
    for l in pairs(tp.collision_mask.layers) do if ref[l] then names[#names + 1] = name break end end
  end"""


def lua_read(surface: str, box, kind: str = "blocked", start: int = 0) -> str:
    """The Lua that reads one ``kind`` of thing in ``box`` (cells, first and last, inside one
    chunk), from item ``start`` on. It prints ``ungenerated`` and nothing else for a chunk that
    is not generated; otherwise ``ok``, then items one per line, then ``next <n>`` (more items,
    from n) or ``done``. It generates nothing and changes nothing."""
    if kind not in KINDS:
        raise Misuse(f"terrain kind {kind!r}: one of {', '.join(KINDS)}")
    x0, y0, x1, y1 = (int(v) for v in box)
    # the game's area: its far corner is the far edge of the last cell
    reach = _cliffs.reach() + 1
    return f"""
local s = game.get_surface({_q(surface)})
if not s then rcon.print('no surface') return end
local x0, y0, x1, y1 = {x0}, {y0}, {x1 + 1}, {y1 + 1}
if not s.is_chunk_generated({{math.floor(x0 / {CHUNK}), math.floor(y0 / {CHUNK})}}) then
  rcon.print('ungenerated') return
end
local A = {{{{x0, y0}}, {{x1, y1}}}}
local function inside(p) return p.x >= x0 and p.x < x1 and p.y >= y0 and p.y < y1 end
local kind, start, budget = {_q(kind)}, {int(start)}, {SLICE}
local items = {{}}
local function ent(types, extra, fmt)
  local f = {{area = A, type = types}}
  for k, v in pairs(extra or {{}}) do f[k] = v end
  for _, e in pairs(s.find_entities_filtered(f)) do
    if inside(e.position) then items[#items + 1] = fmt(e) end
  end
end
local function pos(e) return string.format('%.4f %.4f', e.position.x, e.position.y) end
if kind == 'blocked' then
  {BLOCKING}
  local found = {{}}
  if #names > 0 then
    for _, t in pairs(s.find_tiles_filtered{{area = A, name = names}}) do
      found[#found + 1] = {{t.name, t.position.x, t.position.y}}
    end
  end
  table.sort(found, function(a, b)
    if a[1] ~= b[1] then return a[1] < b[1] end
    if a[3] ~= b[3] then return a[3] < b[3] end
    return a[2] < b[2] end)
  local run
  for _, f in ipairs(found) do
    if run and run[1] == f[1] and run[3] == f[3] and run[2] + run[4] == f[2] then
      run[4] = run[4] + 1
    else
      run = {{f[1], f[2], f[3], 1}}
      items[#items + 1] = run
    end
  end
  for i, r in ipairs(items) do items[i] = r[1] .. ' ' .. r[2] .. ' ' .. r[3] .. ' ' .. r[4] end
elseif kind == 'resource' then
  ent('resource', nil, function(e) return e.name .. ' ' .. pos(e) .. ' ' .. e.amount end)
elseif kind == 'cliff' then
  -- a cliff occupies cells round its position, by orientation: the area is widened by the reach
  -- of any cliff, and the caller keeps the occupied cells inside the box (the box for a cliff
  -- the facts do not hold)
  local W = {{{{x0 - {reach}, y0 - {reach}}}, {{x1 + {reach}, y1 + {reach}}}}}
  for _, e in pairs(s.find_entities_filtered{{area = W, type = 'cliff'}}) do
    local b = e.bounding_box
    items[#items + 1] = string.format('%s %s %s %.4f %.4f %.4f %.4f', e.name, e.cliff_orientation,
      pos(e), b.left_top.x, b.left_top.y, b.right_bottom.x, b.right_bottom.y)
  end
elseif kind == 'tree' then
  ent('tree', nil, pos)
elseif kind == 'rock' then
  -- a rock covers cells round its position: each rock whose box reaches the area, with its box
  for _, e in pairs(s.find_entities_filtered{{{{area = A, type = 'simple-entity'}}}}) do
    local b = e.bounding_box
    items[#items + 1] = string.format('%s %s %.4f %.4f %.4f %.4f', e.name, pos(e),
      b.left_top.x, b.left_top.y, b.right_bottom.x, b.right_bottom.y)
  end
elseif kind == 'nest' then
  ent({{'unit-spawner', 'turret'}}, {{force = 'enemy'}}, function(e) return e.name .. ' ' .. pos(e) end)
end
table.sort(items)
local out, used, i = {{'ok'}}, 0, start + 1
while i <= #items and used + #items[i] + 1 <= budget do
  out[#out + 1] = items[i]
  used = used + #items[i] + 1
  i = i + 1
end
if i <= #items and i == start + 1 then out[#out + 1] = items[i] i = i + 1 end
out[#out + 1] = (i <= #items) and ('next ' .. (i - 1)) or 'done'
rcon.print(table.concat(out, '\\n'))
"""


def _ask(game, surface, box, kind) -> list | None:
    """All items of one kind in one chunk-sized box, taken in slices; None for a chunk that
    is not generated."""
    items, start = [], 0
    while True:
        reply = game.lua(lua_read(surface, box, kind, start)).strip()
        lines = reply.splitlines()
        if lines and lines[0] == "ungenerated":
            return None
        if not lines or lines[0] != "ok" or lines[-1] != "done" and not lines[-1].startswith("next "):
            raise Broken(f"terrain read of {box} ({kind}) failed: {reply[:200]!r}")
        items += lines[1:-1]
        if lines[-1] == "done":
            return items
        start = int(lines[-1].split()[1])


def _box(area) -> tuple:
    if isinstance(area, str):
        area = area.split(",")
    try:
        x0, y0, x1, y1 = (int(v) for v in area)
    except (TypeError, ValueError):
        raise Misuse(f"area {area!r}: a box x0,y0,x1,y1 of whole cells") from None
    if x1 < x0 or y1 < y0:
        raise Misuse(f"area {area!r}: the box runs from its first cell to its last")
    return x0, y0, x1, y1


def _inside(cell, box) -> bool:
    return box[0] <= cell[0] <= box[2] and box[1] <= cell[1] <= box[3]


def _cliff_cells(w) -> frozenset:
    """One cliff line, ``name orientation x y left top right bottom`` -> the cells it occupies:
    the game's measured cells for its prototype and orientation (``fk.facts.cliffs``), else the
    cells its box overlaps. A line of a position alone is its position's cell."""
    if len(w) == 2:
        return frozenset({boundary.cell_of(float(w[0]), float(w[1]))})
    at = boundary.cell_of(float(w[2]), float(w[3]))
    got = _cliffs.cells(w[0], w[1], at, (float(w[2]), float(w[3])))
    if got is not None:
        return got
    left, top, right, bottom = (float(v) for v in w[4:8])
    return frozenset((x, y) for y in range(math.floor(top), math.ceil(bottom))
                     for x in range(math.floor(left), math.ceil(right)))


def _rock_cells(w) -> frozenset:
    """One rock line, ``name x y left top right bottom`` -> the cells its box overlaps (Z1); a
    line with no box is its position's cell."""
    if len(w) < 7:
        return frozenset({boundary.cell_of(float(w[1]), float(w[2]))})
    left, top, right, bottom = (float(v) for v in w[3:7])
    return frozenset((x, y) for y in range(math.floor(top), math.ceil(bottom))
                     for x in range(math.floor(left), math.ceil(right)))


def read_terrain(game, area, surface: str | None = None) -> Terrain:
    """Read the ground of ``area`` (a box of cells or ``X0,Y0,X1,Y1``, first and last cell) from
    a game (a ``fk.game.Game``; the call uses ``game.lua``). Returns a ``Terrain``. The surface
    is the game's own when not given."""
    # TEST: Z2 the game's state and its generated chunks are the same before and after
    # TEST: Z1 a chunk not generated has all its cells in the result's ungenerated
    surface = surface or getattr(game, "surface", None) or "nauvis"
    ax0, ay0, ax1, ay1 = box = _box(area)
    cells = (ax1 - ax0 + 1) * (ay1 - ay0 + 1)
    mem = memory.of(game)
    if mem is not None:
        try:
            with mem.look():
                t = ground(mem, game, box, surface)
            return t if len(t.ungenerated) >= cells else \
                dataclasses.replace(t, properties=_properties(game, surface))
        except memory.Unreadable as exc:
            memory.failed(mem, exc)
    blocked, resources, rocks, nests = {}, {}, {}, {}
    cliffs, trees, ungen = set(), set(), set()
    for cy in range(ay0 // CHUNK, ay1 // CHUNK + 1):
        for cx in range(ax0 // CHUNK, ax1 // CHUNK + 1):
            sub = (max(ax0, cx * CHUNK), max(ay0, cy * CHUNK),
                   min(ax1, cx * CHUNK + CHUNK - 1), min(ay1, cy * CHUNK + CHUNK - 1))
            got = _ask(game, surface, sub, KINDS[0])
            if got is None:
                ungen.update((x, y) for y in range(sub[1], sub[3] + 1)
                             for x in range(sub[0], sub[2] + 1))
                continue
            for line in got:
                name, gx, gy, n = line.split()
                x, y = boundary.cell_of(float(gx), float(gy))
                blocked.setdefault(name, set()).update((x + i, y) for i in range(int(n)))
            for kind in KINDS[1:]:
                for line in _ask(game, surface, sub, kind) or ():
                    w = line.split()
                    if kind == "resource":
                        cell = boundary.cell_of(float(w[1]), float(w[2]))
                        resources.setdefault(w[0], {})[cell] = int(w[3])
                    elif kind == "cliff":
                        cliffs.update(c for c in _cliff_cells(w) if _inside(c, sub))
                    elif kind == "tree":
                        trees.add(boundary.cell_of(float(w[0]), float(w[1])))
                    elif kind == "rock":
                        on = {c for c in _rock_cells(w) if _inside(c, sub)}
                        rocks.setdefault(w[0], set()).update(on)
                    else:
                        cell = boundary.cell_of(float(w[1]), float(w[2]))
                        nests.setdefault(w[0], set()).add(cell)
    return Terrain(surface, box, blocked, resources, frozenset(cliffs), frozenset(trees),
                   rocks, nests, frozenset(ungen),
                   # nothing more is asked of a game where no chunk of the box is generated (Z2)
                   _properties(game, surface) if len(ungen) < cells else {})


def read_with_ground(game, area, box_of, **parts) -> tuple:
    """``(reading, terrain)`` of an area, both of one moment and in one pass where the game is
    read from its memory (X23). ``box_of(reading)`` is the box of the ground; ``parts`` are the
    ones ``fk.game.read.read`` takes."""
    from ..game.read import read

    def both():
        got = read(game, area, **parts)
        return got, read_terrain(game, box_of(got))
    mem = memory.of(game)
    if mem is not None:
        try:
            with mem.look():
                return both()
        except memory.Unreadable as exc:
            memory.failed(mem, exc)
    return both()


def _properties(game, surface) -> dict:
    """The surface's properties (Z7): what an entity's surface conditions are judged on. A game
    that does not answer the question (a stand-in, a game without the property prototypes)
    gives none: the file then states no properties and nothing is judged on them."""
    try:
        reply = game.lua(
            f"local s = game.get_surface({_q(surface)}) local t = {{}} "
            "if s then for n in pairs(prototypes.surface_property) do t[n] = s.get_property(n) end end "
            "rcon.print(helpers.table_to_json(t))").strip()
        got = json.loads(reply)
        return {str(k): float(v) for k, v in got.items()} if isinstance(got, dict) else {}
    except Exception:       # noqa: BLE001 - properties are optional data, the rest stands
        return {}
