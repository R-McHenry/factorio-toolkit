"""fkcore.terrain: the bare world of a surface: ore, water, cliffs (CORE-V1.md §6.2 role 1, §9).

The terrain is what layout designs against (§8: layout never reads the live world). It is read
once from the game (:func:`read`, ``python -m fkcore read-terrain``), written into the game
codebase as ``<name>.terrain.json``, and loaded by the flow's ``read_terrain`` step::

    {"fk_terrain": 2, "surface": "nauvis", "area": [x0, y0, x1, y1], "tick": 146760,
     "resources": {name: [[x, y, amount], ...]},       one row per resource tile
     "patches":   {name: [{"n", "tiles", "amount", "box"}, ...]},
     "water":     [[x, y], ...],
     "other":     [[x, y], ...],
     "cliffs":    [{"name", "x", "y", "orientation", "box", "box_orientation"}, ...],
     "removable": {"trees": n, "rocks": n, "names": {name: n}},
     "removable_at": {name: [[x, y], ...]},
     "enemies":   {name: n},
     "enemies_at": {name: [[x, y], ...]},             nests and worms at the game's positions
     "tiles":     {tile name: n},                       the blocking tiles, by name
     "ungenerated": [[cx, cy], ...],                    chunks of the area not generated
     "entities":  {"tick": n, "area": [...], "count": n, "names": {name: n},
                   "tiles": [[x, y], ...]},             3.1: standing entities read as obstacles
     "blocked":   [[x, y], ...]}                        water + other + cliff (+ entity) tiles

Every ``area`` and ``box`` is a box of cells, its first and last (SPEC G3); a tile is its cell.
A cliff's ``x``, ``y`` and ``box``, and a removable's ``at``, are the game's positions as read.
An ``fk_terrain 1`` file holds its areas and boxes with the last column and row left out and
is refused: the terrain is read again.

**Entities as obstacles** (3.1, Rory 2026-11-08: the world never feeds a step unless the agent
asks): ``read-terrain --entities`` reads what stands in the area (``link.snapshot``) and puts the
tiles of every built entity the design does not own into ``entities`` (:func:`obstacles`), so
routes, poles and roboports go round them. Owned is: on a tile of the composed design (the diff
judges those), or in the toolkit's own record (``fkcore.own``: what it pasted and will take up).
Ghosts, trees, rocks, cliffs, units and the rest the snapshot skips are not entities here.
``entities.tick`` and ``entities.area`` say when and where they were read; a file without the
key has none. A read without ``--entities`` leaves what the file holds.

**What blocks** is the game's own rule, read from the collision masks: a tile blocks when its
prototype's mask shares a layer with what layouts build (the union of the masks of
:data:`REFERENCE`). It is ``water`` when its mask has the ``water_tile`` layer (water, deepwater,
their green, shallow and mud variants), else ``other`` (out-of-map and the like). A cliff blocks
every tile its collision box reaches more than :data:`CLIFF_INSET` into (no entity a layout
builds comes nearer its tiles' edges: a belt's box is 0.4 from its centre), so the corner a
diagonal cliff only grazes stays free; a diagonal cliff's box is turned by its
``box_orientation`` (an eighth of a turn) about its centre. **Trees and rocks are not obstacles**:
a superforced paste marks them for deconstruction (build on bare ground and steamroll what
stands there), so they are counted as removable and listed apart. Enemy structures are counted.

**Patches** are the 8-connected components of one resource's tiles, numbered by size (``#1`` is
the largest), each with its tile count, total amount and bounding box: the names a surface file's
``place ... patch iron-ore#2`` uses.

**The read** goes in blocks of :data:`BLOCK` x :data:`BLOCK` tiles, one RCON command each (the
link's 5 s timeout), every block written by ``helpers.write_file`` into script-output and read back
from disk, like ``link.snapshot``. It only reads: a chunk that is not generated is listed as
unknown ground, never generated.

**Frames.** A factory is laid out in its own frame and placed by its plot (``fkcore.compose``):
:func:`to_frame` / :func:`from_frame` map tiles between the surface and a factory frame (the
plot offset and rotation; the inverse of the plot's placement, ``compose.plot_transform``), and :func:`frame_ground` is the
terrain as one plot sees it. A rotated plot's frame depends on the factory's size, so the caller
passes the size of the moment. Pure, stdlib only, except :func:`read` (the game link).
"""
from __future__ import annotations

import json
import math
import os
from dataclasses import dataclass, field
from functools import cached_property

from . import cells
from . import pack as _pack

__all__ = ["BLOCK", "REFERENCE", "Cliff", "Patch", "Terrain", "FrameGround", "lua_block", "read",
           "merge", "cliff_tiles", "patches", "from_dict", "load", "save", "to_frame",
           "from_frame", "frame_size", "frame_blocked", "frame_ground", "summary",
           "fmt_amount", "NOT_OBSTACLES", "obstacles", "owned_tiles", "read_entities",
           "with_entities", "roboports", "grid"]

#: entity types a ``--entities`` read never takes as obstacles: the terrain has cliffs, a paste
#: steamrolls trees and rocks, and the rest stands nowhere for long
NOT_OBSTACLES = frozenset({"tree", "simple-entity", "cliff", "unit", "entity-ghost", "tile-ghost",
                           "resource", "fish", "character", "corpse", "character-corpse",
                           "item-entity", "item-request-proxy", "construction-robot",
                           "logistic-robot", "combat-robot", "highlight-box", "speech-bubble",
                           "explosion", "smoke-with-trigger", "particle-source", "projectile",
                           "beam", "stream", "sticker", "fire", "deconstructible-tile-proxy",
                           "spider-leg", "rocket-silo-rocket", "rocket-silo-rocket-shadow",
                           "car", "spider-vehicle", "locomotive", "cargo-wagon", "fluid-wagon",
                           "artillery-wagon"})

#: Tiles per side of one read block (one RCON command each).
BLOCK = 128
#: A cliff blocks a tile when its box reaches more than this far inside the tile's edges.
CLIFF_INSET = 0.1
#: Entities whose collision masks decide which tiles block: what layouts build.
REFERENCE = ("assembling-machine-1", "transport-belt", "underground-belt", "splitter",
             "fast-inserter", "medium-electric-pole", "electric-mining-drill", "stone-furnace")
_EPS = 1e-6
_N8 = ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1))


@dataclass
class Cliff:
    name: str
    x: float
    y: float
    orientation: str                 # the game's cliff_orientation ("west-to-east", ...)
    box: tuple                       # collision box (left, top, right, bottom), unturned
    box_orientation: float = 0.0     # the box's turn about its centre, a fraction of a full turn

    def tiles(self):
        return cliff_tiles(self.box, self.box_orientation)


@dataclass
class Patch:
    resource: str
    n: int
    tiles: frozenset
    amount: int
    box: tuple                       # (x0, y0, x1, y1): its first and last cells

    @property
    def name(self):
        return f"{self.resource}#{self.n}"

    @property
    def size(self):
        return cells.box_size(self.box)


@dataclass
class Terrain:
    surface: str
    area: tuple                                       # the box read: first and last cells
    tick: int | None = None
    resources: dict = field(default_factory=dict)     # name -> {(x, y): amount}
    water: frozenset = frozenset()
    other: frozenset = frozenset()
    cliffs: list = field(default_factory=list)        # [Cliff]
    removable: dict = field(default_factory=dict)     # name -> {"type": tree|rock, "at": [(x, y)]}
    enemies: dict = field(default_factory=dict)       # name -> count
    tiles: dict = field(default_factory=dict)         # blocking tile name -> count
    ungenerated: list = field(default_factory=list)   # [(cx, cy)]
    entities: frozenset = frozenset()                 # 3.1: tiles of standing entities not owned
    entities_read: dict | None = None                 # {"tick", "area", "count", "names"}, or None
    enemies_at: dict = field(default_factory=dict)    # nests and worms: name -> [(x, y)] as read
    #: False (the surface file's ``cliffs ignore``): cliff tiles are not in ``blocked``, so
    #: routes, rows and poles go over them; ``cliff_tiles`` still says where they are
    cliffs_block: bool = True

    @cached_property
    def cliff_tiles(self):
        out = set()
        for c in self.cliffs:
            out |= {t for t in c.tiles() if cells.in_box(self.area, t)}  # scan: a cliff's cells
        return frozenset(out)

    @cached_property
    def blocked(self):
        # a pack with landfill (Sea Block): water is ground that costs landfill (fkcore.pack)
        water = frozenset() if _pack.landfill() else self.water
        cliffs = self.cliff_tiles if self.cliffs_block else frozenset()
        return frozenset(water | self.other | cliffs | self.entities)

    @cached_property
    def patches(self):
        return patches(self.resources)

    def removable_count(self, kind):
        return sum(len(r["at"]) for r in self.removable.values() if r["type"] == kind)

    def to_dict(self):
        pats = {name: [{"n": p.n, "tiles": len(p.tiles), "amount": p.amount, "box": list(p.box)}
                       for p in ps] for name, ps in sorted(self.patches.items())}
        return {
            "fk_terrain": 2, "surface": self.surface, "area": list(self.area), "tick": self.tick,
            "resources": {name: [[x, y, a] for (x, y), a in sorted(tiles.items(),
                                                                   key=lambda r: (r[0][1], r[0][0]))]
                          for name, tiles in sorted(self.resources.items())},
            "patches": pats,
            "water": _rows(self.water), "other": _rows(self.other),
            "cliffs": [{"name": c.name, "x": c.x, "y": c.y, "orientation": c.orientation,
                        "box": list(c.box), "box_orientation": c.box_orientation}
                       for c in sorted(self.cliffs, key=lambda c: (c.y, c.x, c.name))],
            "removable": {"trees": self.removable_count("tree"),
                          "rocks": self.removable_count("rock"),
                          "names": {n: len(r["at"]) for n, r in sorted(self.removable.items())}},
            "removable_at": {n: {"type": r["type"], "at": [list(p) for p in sorted(r["at"])]}
                             for n, r in sorted(self.removable.items())},
            "enemies": dict(sorted(self.enemies.items())),
            "enemies_at": {n: [list(p) for p in sorted(at)] for n, at in sorted(self.enemies_at.items())},
            "tiles": dict(sorted(self.tiles.items())),
            "ungenerated": [list(c) for c in sorted(self.ungenerated)],
            "entities": None if self.entities_read is None else dict(
                self.entities_read, tiles=_rows(self.entities)),
            "blocked": _rows(self.blocked),
        }


def _rows(tiles):
    return [[x, y] for x, y in sorted(tiles, key=lambda t: (t[1], t[0]))]


# -- the read (game link) -------------------------------------------------------------------------
def _q(s):
    return json.dumps(str(s))


def lua_block(surface, area, tag):
    """Lua reading one block of ``area`` (a box of cells) into script-output ``fk5/<tag>.json``;
    prints ``ok``. The block's ``area`` comes back as that box."""
    ax0, ay0, ax1, ay1 = (int(v) for v in area)
    # the game's area: its far corner is the far edge of the last cell
    x0, y0, x1, y1 = ax0, ay0, ax1 + 1, ay1 + 1
    refs = ", ".join(_q(n) for n in REFERENCE)
    return f"""
local s = game.get_surface({_q(surface)})
if not s then rcon.print('no surface') return end
local x0, y0, x1, y1 = {x0}, {y0}, {x1}, {y1}
local ref = {{}}
for _, n in pairs({{{refs}}}) do
  local p = prototypes.entity[n]
  if p then for l in pairs(p.collision_mask.layers) do ref[l] = true end end
end
local block, water = {{}}, {{}}
for name, tp in pairs(prototypes.tile) do
  local layers = tp.collision_mask.layers
  for l in pairs(layers) do if ref[l] then block[#block + 1] = name break end end
  if layers.water_tile then water[name] = true end
end
local out = {{tick = game.tick, area = {{{ax0}, {ay0}, {ax1}, {ay1}}}, water = {{}}, other = {{}}, tiles = {{}},
  resources = {{}}, removable = {{}}, cliffs = {{}}, enemies = {{}}, enemies_at = {{}}, ungenerated = {{}}}}
for cx = math.floor(x0 / 32), math.floor((x1 - 1) / 32) do
  for cy = math.floor(y0 / 32), math.floor((y1 - 1) / 32) do
    if not s.is_chunk_generated({{cx, cy}}) then out.ungenerated[#out.ungenerated + 1] = {{cx, cy}} end
  end
end
local A = {{{{x0, y0}}, {{x1, y1}}}}
local function inside(p) return p.x >= x0 and p.x < x1 and p.y >= y0 and p.y < y1 end
if #block > 0 then
  for _, t in pairs(s.find_tiles_filtered{{area = A, name = block}}) do
    local p = t.position
    local rows = water[t.name] and out.water or out.other
    rows[#rows + 1] = {{p.x, p.y}}
    out.tiles[t.name] = (out.tiles[t.name] or 0) + 1
  end
end
for _, e in pairs(s.find_entities_filtered{{area = A, type = 'resource'}}) do
  local p = e.position
  if inside(p) then
    local r = out.resources[e.name] or {{}}
    out.resources[e.name] = r
    r[#r + 1] = {{math.floor(p.x), math.floor(p.y), e.amount}}
  end
end
for _, e in pairs(s.find_entities_filtered{{area = A, type = {{'tree', 'simple-entity'}}}}) do
  local p = e.position
  if inside(p) then
    local r = out.removable[e.name] or {{type = e.type == 'tree' and 'tree' or 'rock', at = {{}}}}
    out.removable[e.name] = r
    r.at[#r.at + 1] = {{p.x, p.y}}
  end
end
for _, e in pairs(s.find_entities_filtered{{area = A, force = 'enemy', type = {{'unit-spawner', 'turret'}}}}) do
  local p = e.position
  if inside(p) then
    out.enemies[e.name] = (out.enemies[e.name] or 0) + 1
    local r = out.enemies_at[e.name] or {{}}
    out.enemies_at[e.name] = r
    r[#r + 1] = {{p.x, p.y}}
  end
end
for _, e in pairs(s.find_entities_filtered{{area = A, type = 'cliff'}}) do
  local bb = e.bounding_box
  out.cliffs[#out.cliffs + 1] = {{name = e.name, x = e.position.x, y = e.position.y,
    orientation = e.cliff_orientation, box = {{bb.left_top.x, bb.left_top.y, bb.right_bottom.x,
    bb.right_bottom.y}}, box_orientation = bb.orientation or 0}}
end
helpers.write_file('fk5/{tag}.json', helpers.table_to_json(out), false)
rcon.print('ok ' .. #out.water .. ' ' .. #out.cliffs)
"""


def read(rcon, surface, area, tag="terrain", block=BLOCK, out_dir=None) -> dict:
    """Read ``area`` (a box of cells) of ``surface`` block by block; -> the terrain file's dict
    (see the module docstring). Only reads; one RCON command per block."""
    from . import link
    x0, y0, x1, y1 = (int(v) for v in area)
    parts = []
    for by in range(y0, y1 + 1, block):
        for bx in range(x0, x1 + 1, block):
            sub = (bx, by, min(bx + block - 1, x1), min(by + block - 1, y1))
            name = f"{tag}-{os.getpid()}-{len(parts)}"
            reply = rcon.lua(lua_block(surface, sub, name)).strip()
            if not reply.startswith("ok"):
                raise link.LinkError(f"terrain read of {sub} failed: {reply[:200]}")
            if out_dir:
                path = os.path.join(out_dir, "fk5", f"{name}.json")
                with open(path, encoding="utf-8") as fh:
                    parts.append(json.load(fh))
                os.remove(path)
            else:
                # 3.3: OUT_DIR, or the gateway's answer file for a Relay
                parts.append(link.read_answer(rcon, f"fk5/{name}.json", "terrain read",
                                              keep=False, wait=30.0))
    return merge(surface, (x0, y0, x1, y1), parts).to_dict()


def _table(v):
    """A Lua table from table_to_json: an empty one may come back as [] or {}."""
    return v if isinstance(v, dict) else {}


def merge(surface, area, parts) -> "Terrain":
    """The blocks of a read (each one block's dict) -> one Terrain. Cliffs seen by two blocks
    are kept once."""
    resources, removable, enemies, tiles, enemies_at = {}, {}, {}, {}, {}
    water, other, cliffs, ungen, ticks = set(), set(), {}, set(), []
    for p in parts:
        ticks.append(p.get("tick"))
        water |= {(int(x), int(y)) for x, y in p.get("water") or ()}
        other |= {(int(x), int(y)) for x, y in p.get("other") or ()}
        for name, rows in _table(p.get("resources")).items():
            mine = resources.setdefault(name, {})
            for x, y, a in rows:
                mine[(int(x), int(y))] = int(a)
        for name, r in _table(p.get("removable")).items():
            mine = removable.setdefault(name, {"type": r["type"], "at": []})
            mine["at"] += [(float(x), float(y)) for x, y in r.get("at") or ()]
        for name, n in _table(p.get("enemies")).items():
            enemies[name] = enemies.get(name, 0) + int(n)
        for name, at in _table(p.get("enemies_at")).items():
            enemies_at.setdefault(name, []).extend((float(x), float(y)) for x, y in at)
        for name, n in _table(p.get("tiles")).items():
            tiles[name] = tiles.get(name, 0) + int(n)
        for c in p.get("cliffs") or ():
            key = (c["name"], float(c["x"]), float(c["y"]))
            cliffs[key] = Cliff(c["name"], float(c["x"]), float(c["y"]), c["orientation"],
                                tuple(float(v) for v in c["box"]),
                                float(c.get("box_orientation") or 0.0))
        ungen |= {(int(cx), int(cy)) for cx, cy in p.get("ungenerated") or ()}
    tick = max((t for t in ticks if t is not None), default=None)
    return Terrain(surface, tuple(int(v) for v in area), tick, resources, frozenset(water),
                   frozenset(other), [cliffs[k] for k in sorted(cliffs)], removable, enemies,
                   tiles, sorted(ungen), enemies_at=enemies_at)


def combine(old: "Terrain", new: "Terrain") -> "Terrain":
    """A read of ``new.area`` merged into what ``old`` holds (2.1.3: ``read-terrain --area`` had
    replaced the whole file with the one area, and a run lost its base's terrain). Inside the new
    area the new read wins, tile by tile; outside it the old file stays. The area is the box round
    both. Counts (enemies, blocking tiles by name) add up when the two areas don't meet, and take
    the larger of the two where they do."""
    nx0, ny0, nx1, ny1 = new.area

    def outside(x, y):
        return not cells.in_box(new.area, (x, y))

    resources = {}
    for name, tiles in old.resources.items():
        kept = {t: a for t, a in tiles.items() if outside(*t)}
        if kept:
            resources[name] = kept
    for name, tiles in new.resources.items():
        resources.setdefault(name, {}).update(tiles)
    water = frozenset({t for t in old.water if outside(*t)} | set(new.water))
    other = frozenset({t for t in old.other if outside(*t)} | set(new.other))
    # a cliff and a removable stand at the game's positions: the cell under each
    cliffs = {(c.name, c.x, c.y): c for c in old.cliffs if outside(*cells.cell_of(c.x, c.y))}
    cliffs.update({(c.name, c.x, c.y): c for c in new.cliffs})
    removable = {}
    for src, keep in ((old.removable, True), (new.removable, False)):
        for name, r in src.items():
            at = [p for p in r["at"] if not keep or outside(*cells.cell_of(p[0], p[1]))]
            if at:
                removable.setdefault(name, {"type": r["type"], "at": []})["at"] += at
    enemies_at = {}
    for src, keep in ((old.enemies_at, True), (new.enemies_at, False)):
        for name, ps in src.items():
            at = [p for p in ps if not keep or outside(*cells.cell_of(p[0], p[1]))]
            if at:
                enemies_at.setdefault(name, []).extend(at)
    ox0, oy0, ox1, oy1 = old.area
    meet = ox0 <= nx1 and nx0 <= ox1 and oy0 <= ny1 and ny0 <= oy1

    def counts(a, b):
        out = dict(a)
        for k, v in b.items():
            out[k] = max(out.get(k, 0), v) if meet else out.get(k, 0) + v
        return out

    ungen = {c for c in old.ungenerated if outside(c[0] * 32, c[1] * 32)} | set(new.ungenerated)
    area = (min(ox0, nx0), min(oy0, ny0), max(ox1, nx1), max(oy1, ny1))
    # 3.1: a read with --entities replaces the old entity tiles inside its area; one without
    # says nothing about them and leaves the old ones (stale is said by the tick)
    ents, ents_read = old.entities, old.entities_read
    if new.entities_read is not None:
        kept = {t for t in old.entities if outside(*t)}
        ents = frozenset(kept | set(new.entities))
        ents_read = dict(new.entities_read)
        # 4.0.33: the standing pipes' join tiles likewise: the old read's outside the new area
        # stay (an old read from before 4.0.33 recorded none: its area has none until read again)
        had = old.entities_read or {}
        if isinstance(ents_read.get("fluid"), list):
            for key in ("fluid", "ptg"):
                rows = [list(r) for r in had.get(key) or () if outside(r[0], r[1])]
                ents_read[key] = rows + [list(r) for r in ents_read.get(key) or ()]
        if kept and old.entities_read is not None:
            # the record is the new read's; its area grows to what the kept tiles came from, and
            # the count adds the old read's (an estimate: some of the old stood in the new area)
            ents_read["area"] = list(area)
            ents_read["count"] = (new.entities_read.get("count", 0)
                                  + old.entities_read.get("count", 0))
    return Terrain(new.surface, area, new.tick if new.tick is not None else old.tick, resources,
                   water, other, [cliffs[k] for k in sorted(cliffs)], removable,
                   counts(old.enemies, new.enemies), counts(old.tiles, new.tiles),
                   sorted(tuple(c) for c in ungen), ents, ents_read, enemies_at=enemies_at)


# -- entities as obstacles (3.1) ------------------------------------------------------------------
def owned_tiles(composed, own_rows=(), cat=None):
    """The tiles the design accounts for: every tile of the composed surface's entities
    (``compose.Surface``, its ``tiles`` index) plus those of the toolkit's own record rows
    (``own.Row``, at their origin cells: what it pasted, which the next apply takes up where
    the design dropped it)."""
    out = set(composed.tiles) if composed is not None else set()
    for row in own_rows:
        if cat is not None and cat.has_entity(row.name):
            out |= cat.cells(row.name, (row.x, row.y), row.dir)
        else:
            out.add((row.x, row.y))
    return out


def obstacles(things, owned, area=None):
    """(tiles, names) of the built entities among ``things`` (snapshot rows: ``n``, ``t``, ``g``,
    ``box``) that are not :data:`NOT_OBSTACLES` and stand on no ``owned`` tile: their box tiles
    inside ``area`` (a box of cells), and {name: count}."""
    from .scene import box_tiles
    tiles, names = set(), {}
    for row in things or ():
        if row.get("g") or row.get("t") in NOT_OBSTACLES or not row.get("box"):
            continue
        mine = {tuple(t) for t in box_tiles(row["box"])}
        if not mine or mine & owned:
            continue
        if area is not None:
            mine = {t for t in mine if cells.in_box(area, t)}
            if not mine:
                continue
        tiles |= mine
        names[row["n"]] = names.get(row["n"], 0) + 1
    return frozenset(tiles), names


def fluid_joins(things, owned, cat, area=None):
    """4.0.33 (the swarm's oil join: heavy pipes full of water and gas): what the standing fluid
    entities among ``things`` (the rows :func:`obstacles` takes) offer a new pipe. -> (joins,
    pipe-to-ground ends): ``[[x, y, fx, fy]]``, every tile (x, y) where a pipe would join one of
    them (a pipe's four neighbours, a pipe-to-ground's open side, a machine's connection tiles)
    and the tile (fx, fy) of it that the pipe would join; and ``[[x, y, direction]]``, each
    standing pipe-to-ground (its open side). The fluid router keeps its pipes off the first and
    its pairs clear of the second (``fluid_route._World``)."""
    from .scene import box_tiles
    joins, ptg = set(), set()
    for row in things or ():
        if row.get("g") or row.get("t") in NOT_OBSTACLES or not row.get("box"):
            continue
        name = row.get("n")
        if not cat.has_entity(name) or not cat.has_fluid_boxes(name):
            continue
        mine = {tuple(t) for t in box_tiles(row["box"])}
        if not mine or mine & owned:
            continue
        if area is not None:
            if not any(cells.in_box(area, t) for t in mine):
                continue
        d = int(row.get("d") or 0)
        # a snapshot row holds the game's position: its origin cell is the game boundary's
        try:
            cell = cat.origin_of(name, float(row["x"]), float(row["y"]), d)
        except ValueError:
            continue
        for b in cat.fluid_boxes(name, cell, d, row.get("rc")):
            joins |= {tuple(c.target) + tuple(c.tile) for c in b.conns if c.type == "normal"}
        if cat.kind(name) == "pipe-to-ground":
            ptg.add((cell[0], cell[1], d % 16))
    return ([list(j) for j in sorted(joins, key=lambda j: (j[1], j[0], j[3], j[2]))],
            [list(p) for p in sorted(ptg, key=lambda p: (p[1], p[0], p[2]))])


def frame_fluid(t, plot, size=None, margin=8):
    """The standing fluid entities' join tiles and pipe-to-ground ends (:func:`fluid_joins`, the
    last ``read-terrain --entities``) in and ``margin`` around ``plot``, in the factory frame of
    ``size``: (((tile, the standing tile it joins), ...), ((tile, direction), ...)); None when the file's entity read
    recorded none (a read before 4.0.33, or no read)."""
    er = t.entities_read if t is not None else None
    if not er or not isinstance(er.get("fluid"), list):
        return None
    size = size or frame_size(plot)
    box = _grown(plot.box(), margin)

    def near(x, y):
        return cells.in_box(box, (x, y))
    joins = tuple((to_frame((int(x), int(y)), plot, size), to_frame((int(fx), int(fy)), plot, size))
                  for x, y, fx, fy in er["fluid"] if near(x, y))
    ends = tuple((to_frame((int(x), int(y)), plot, size), (int(d) - 4 * (plot.rot % 4)) % 16)
                 for x, y, d in er.get("ptg") or () if near(x, y))
    return joins, ends


def read_entities(rcon, surface, area, owned, tag="terrain-entities", force="player",
                  grid_at=None, cat=None):
    """One snapshot of ``area`` (``link.snapshot``) -> (tiles, {"tick", "area", "count",
    "names", "roboports"}): the obstacles there, and every roboport of ``force`` on the surface
    ([name, x, y, logistic radius, construction radius, powered], ``robots.lua_standing``), so
    the build judges robot reach without the game (Rory 2026-11-11: "why wouldn't they just know
    where all the roboports are?"). Only reads.

    3.5 (PLAN-POWER P1, Rory 11-11: "we could indicate power network id from the pole, and then
    look at that grid as the global power stat"): ``grid_at``, the surface file's ``power grid
    X,Y``. The pole there names the grid; its network's poles and stats go in ``"grid"``
    (``power.read_grid``), or why none was found."""
    from . import link, robots
    cap = link.snapshot(rcon, surface, area, tag, keep=False)
    tiles, names = obstacles(cap.get("things"), owned, area)
    ptag = f"{tag}-roboports"
    try:
        got = link.read_output(rcon, robots.lua_standing(surface, force, ptag), ptag,
                               "roboports", keep=False)
        ports = [list(p[:6]) for p in (got if isinstance(got, list) else []) if len(p) >= 6]
    except (link.LinkError, OSError, ValueError):
        ports = None
    out = {"tick": cap.get("tick"), "area": [int(v) for v in area],     # a box of cells
           "count": sum(names.values()), "names": dict(sorted(names.items()))}
    if cat is not None:
        out["fluid"], out["ptg"] = fluid_joins(cap.get("things"), owned, cat, area)
    if ports is not None:
        out["roboports"] = ports
    if grid_at is not None:
        from . import power
        out["grid"] = power.read_grid(rcon, surface, force, grid_at, f"{tag}-grid")
    return tiles, out


def roboports(t):
    """The roboports the last ``read-terrain --entities`` found standing ([[name, x, y, lr, cr,
    powered]], the whole surface), or None when the file has no such read."""
    er = t.entities_read if t is not None else None
    if not er or not isinstance(er.get("roboports"), list):
        return None
    return er["roboports"]


def grid(t):
    """The world's grid the last ``read-terrain --entities`` recorded (3.5, P1): {"at", "id",
    "pole", "poles" [[name, x, y]], "stats"}; None when the file has no such read, or the read
    found no network there (its ``why`` is in the summary)."""
    er = t.entities_read if t is not None else None
    g = er.get("grid") if er else None
    if not isinstance(g, dict) or g.get("id") is None or not isinstance(g.get("poles"), list):
        return None
    return g


def with_entities(t, tiles, read):
    """``t`` with the entity tiles and their read record set (a new Terrain)."""
    return Terrain(t.surface, t.area, t.tick, t.resources, t.water, t.other, list(t.cliffs),
                   t.removable, t.enemies, t.tiles, list(t.ungenerated), frozenset(tiles),
                   dict(read))


# -- geometry -------------------------------------------------------------------------------------
def cliff_tiles(box, orientation=0.0, inset=CLIFF_INSET):
    """The game boundary for a cliff: the cells its (possibly turned) collision box, in the
    game's positions, overlaps, each tile taken ``inset`` inside
    its edges (0: any overlap with positive area).

    ``box`` is (left, top, right, bottom) before the turn; ``orientation`` turns it clockwise
    about its centre by that fraction of a full turn (the game's BoundingBox orientation)."""
    left, top, right, bottom = (float(v) for v in box)
    cx, cy = (left + right) / 2, (top + bottom) / 2  # scan: the game's box, real
    hx, hy = (right - left) / 2, (bottom - top) / 2  # scan: the game's box, real
    a = float(orientation) * 2 * math.pi
    ux, uy = math.cos(a), math.sin(a)                 # the box's own x axis, turned clockwise
    vx, vy = -uy, ux                                  # its y axis
    ex = hx * abs(ux) + hy * abs(vx)                  # half extents of the turned box on x and y
    ey = hx * abs(uy) + hy * abs(vy)
    out = set()
    for j in range(math.floor(cy - ey), math.ceil(cy + ey)):  # scan: the game's box -> cells
        for i in range(math.floor(cx - ex), math.ceil(cx + ex)):  # scan: the game's box -> cells
            if _overlaps(i, j, 0.5 - inset, (cx, cy, hx, hy), (ux, uy, vx, vy), (ex, ey)):  # scan: half
                out.add((i, j))
    return out


def _overlaps(i, j, s, box, axes, ext):
    """Separating axes: the square of half-size ``s`` centred in tile (i, j) and the turned box
    overlap with positive area."""
    cx, cy, hx, hy = box
    ux, uy, vx, vy = axes
    sx, sy = i + 0.5, j + 0.5  # scan: a cell's centre against the game's box
    if abs(sx - cx) >= ext[0] + s - _EPS or abs(sy - cy) >= ext[1] + s - _EPS:
        return False
    for ax, ay, h in ((ux, uy, hx), (vx, vy, hy)):
        d = abs((sx - cx) * ax + (sy - cy) * ay)
        if d >= h + s * (abs(ax) + abs(ay)) - _EPS:
            return False
    return True


def patches(resources) -> dict:
    """{resource: [Patch]}: 8-connected components of each resource's tiles, largest first
    (ties: more ore, then north-west first), numbered from 1."""
    out = {}
    for name, tiles in sorted(resources.items()):
        left, comps = set(tiles), []
        while left:
            start = min(left, key=lambda t: (t[1], t[0]))
            left.discard(start)
            comp, todo = {start}, [start]
            while todo:
                x, y = todo.pop()
                for dx, dy in _N8:
                    t = (x + dx, y + dy)
                    if t in left:
                        left.discard(t)
                        comp.add(t)
                        todo.append(t)
            comps.append(comp)
        comps.sort(key=lambda c: (-len(c), -sum(tiles[t] for t in c),
                                  min((t[1], t[0]) for t in c)))
        out[name] = [Patch(name, k + 1, frozenset(c), sum(tiles[t] for t in c),
                           (min(t[0] for t in c), min(t[1] for t in c),
                            max(t[0] for t in c), max(t[1] for t in c)))
                     for k, c in enumerate(comps)]
    return out


# -- the file -------------------------------------------------------------------------------------
def from_dict(d) -> Terrain:
    """A terrain file's dict -> Terrain. Anything but ``fk_terrain 2`` is a ValueError."""
    if d.get("fk_terrain") != 2:
        raise ValueError(f"a terrain file is fk_terrain 2 (boxes of cells), got "
                         f"{d.get('fk_terrain')!r}: read the terrain again")
    resources = {name: {(int(x), int(y)): int(a) for x, y, a in rows}
                 for name, rows in _table(d.get("resources")).items()}
    removable = {}
    for name, r in _table(d.get("removable_at")).items():
        removable[name] = {"type": r["type"], "at": [(float(x), float(y)) for x, y in r["at"]]}
    cliffs = [Cliff(c["name"], float(c["x"]), float(c["y"]), c["orientation"],
                    tuple(float(v) for v in c["box"]), float(c.get("box_orientation") or 0.0))
              for c in d.get("cliffs") or ()]
    ents = d.get("entities")
    ents_tiles, ents_read = frozenset(), None
    if isinstance(ents, dict):
        ents_tiles = frozenset((int(x), int(y)) for x, y in ents.get("tiles") or ())
        ents_read = {k: v for k, v in ents.items() if k != "tiles"}
    area = tuple(int(v) for v in d["area"])
    return Terrain(d["surface"], area, d.get("tick"), resources,
                   frozenset((int(x), int(y)) for x, y in d.get("water") or ()),
                   frozenset((int(x), int(y)) for x, y in d.get("other") or ()), cliffs,
                   removable, dict(_table(d.get("enemies"))), dict(_table(d.get("tiles"))),
                   [tuple(c) for c in d.get("ungenerated") or ()], ents_tiles, ents_read,
                   enemies_at={n: [(float(x), float(y)) for x, y in at]
                               for n, at in _table(d.get("enemies_at")).items()})


def load(path) -> Terrain:
    with open(path, encoding="utf-8") as fh:
        return from_dict(json.load(fh))


def dumps(d) -> str:
    """The file text: one top-level key per line, each value compact (diffable, not huge)."""
    lines = [f" {json.dumps(k)}: {json.dumps(v, separators=(',', ':'))}" for k, v in d.items()]
    return "{\n" + ",\n".join(lines) + "\n}\n"


def save(t, path):
    """Write a Terrain (or the dict :func:`read` returns) as ``<name>.terrain.json``."""
    d = t.to_dict() if isinstance(t, Terrain) else from_dict(t).to_dict()
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(dumps(d))


# -- frames ---------------------------------------------------------------------------------------
def frame_size(plot):
    """The plot's extent in its factory's frame (a quarter-turned plot swaps W and H)."""
    return (plot.w, plot.h) if plot.rot % 2 == 0 else (plot.h, plot.w)


def from_frame(tile, plot, size):
    """A factory-frame cell -> the surface cell it lands on (``compose.plot_transform``: the
    plot's own placement, or for a frame of another ``size`` its turn with its first cell on
    the plot's)."""
    from .compose import plot_transform
    return plot_transform(plot, size).cell(tile[0], tile[1])


def to_frame(tile, plot, size):
    """A surface cell -> the factory-frame cell on it (the inverse of :func:`from_frame`)."""
    from .compose import plot_transform
    return plot_transform(plot, size).inverse().cell(tile[0], tile[1])


@dataclass
class FrameGround:
    """A terrain as one plot sees it, in the factory frame."""
    blocked: frozenset                  # tiles no entity may use
    ore: dict                           # resource -> {tile: amount}
    box: tuple                          # the plot in the frame: (0, 0, W - 1, H - 1)
    patch: str | None = None            # the plot's patch (``iron-ore#2``): ore is that patch only
    water: int = 0                      # blocked tiles inside the plot, by kind (for reports)
    cliff: int = 0
    other: int = 0
    entities: int = 0                   # 3.1: standing entities' tiles (read-terrain --entities)


def _grown(box, margin):
    return box[0] - margin, box[1] - margin, box[2] + margin, box[3] + margin


def frame_blocked(t: Terrain, plot, size=None, margin=8) -> frozenset:
    """The terrain's blocked tiles inside ``plot`` plus ``margin`` tiles around it (where a
    route may stray), in the factory frame of ``size`` (default: the plot's own extent)."""
    size = size or frame_size(plot)
    box = _grown(plot.box(), margin)
    return frozenset(to_frame(b, plot, size) for b in t.blocked if cells.in_box(box, b))


def frame_ground(t: Terrain, plot, size=None, margin=8, patch=None) -> FrameGround:
    """The terrain as ``plot`` sees it, in the factory frame of ``size`` (default: the plot's own
    extent): blocked tiles (:func:`frame_blocked`) and the ore inside the plot. ``patch``
    (``iron-ore#2``) keeps only that patch's ore of its resource."""
    size = size or frame_size(plot)

    def inside(tile):
        return cells.in_box(plot.box(), tile)

    blocked = frame_blocked(t, plot, size, margin)
    keep = None
    if patch and "#" in patch:
        res, n = patch.split("#", 1)
        found = [p for p in t.patches.get(res, ()) if str(p.n) == n]
        keep = (res, found[0].tiles if found else frozenset())
    ore = {}
    for res, tiles in t.resources.items():
        mine = {to_frame(k, plot, size): a for k, a in tiles.items() if inside(k)
                and (keep is None or keep[0] != res or k in keep[1])}
        if mine:
            ore[res] = mine
    fw, fh = frame_size(plot)
    return FrameGround(blocked, ore, (0, 0, fw - 1, fh - 1), patch,
                       sum(1 for b in t.water if inside(b)),
                       sum(1 for b in t.cliff_tiles if inside(b)),
                       sum(1 for b in t.other if inside(b)),
                       sum(1 for b in t.entities if inside(b)))


# -- report ---------------------------------------------------------------------------------------
def _fmt(v):
    v = float(v)
    return str(int(v)) if v.is_integer() else repr(v)


def fmt_amount(a):
    a = float(a)
    if a >= 1e6:
        return f"{a / 1e6:.2f}M"
    if a >= 1e3:
        return f"{a / 1e3:.1f}k"
    return f"{int(a)}"


def _box_text(box):
    return f"{box[0]},{box[1]}..{box[2]},{box[3]}"


def summary(t: Terrain, name="map", show=3) -> list:
    """Report lines: the area, blocked ground, resources and patches, removable, enemies."""
    w, h = cells.box_size(t.area)
    lines = [f"terrain {name}: {t.surface} area {cells.area_text(t.area)} ({w}x{h}) at tick "
             f"{t.tick}; {len(t.ungenerated)} chunk{'s' if len(t.ungenerated) != 1 else ''} not "
             "generated (unknown ground)",
             f"  blocked {len(t.blocked)} tiles: water {len(t.water)}, cliffs {len(t.cliffs)} "
             f"({len(t.cliff_tiles)} tiles{'' if t.cliffs_block else ', ignored'}), "
             f"other {len(t.other)}"
             + (" (" + ", ".join(f"{k} {v}" for k, v in sorted(t.tiles.items())) + ")"
                if t.tiles else "")]
    for res, ps in sorted(t.patches.items()):
        total = sum(p.amount for p in ps)
        tiles = sum(len(p.tiles) for p in ps)
        head = (f"  {res}: {tiles} tiles, {fmt_amount(total)}, {len(ps)} "
                f"patch{'es' if len(ps) != 1 else ''}")
        parts = [f"#{p.n} {len(p.tiles)} tiles {fmt_amount(p.amount)} at {_box_text(p.box)}"
                 for p in ps[:show]]
        lines.append(head + ("; " + "; ".join(parts) if parts else "")
                     + (f"; ... {len(ps) - show} more" if len(ps) > show else ""))
    lines.append(f"  removable, not obstacles (a paste marks them for deconstruction): "
                 f"{t.removable_count('tree')} trees, {t.removable_count('rock')} rocks")
    if t.entities_read is not None:
        er = t.entities_read
        names = ", ".join(f"{n} {k}" for k, n in sorted(er.get("names", {}).items(),
                                                       key=lambda kv: (-kv[1], kv[0]))[:show])
        lines.append(f"  entities as obstacles (read-terrain --entities at tick {er.get('tick')}, "
                     f"area {cells.area_text(er.get('area', t.area))}): "
                     f"{er.get('count', 0)} standing entities the design does not own, "
                     f"{len(t.entities)} tiles" + (f" ({names})" if names else ""))
        if isinstance(er.get("fluid"), list):
            lines.append(f"  standing pipes: a new pipe would join one on {len(er['fluid'])} tiles "
                         f"({len(er.get('ptg') or ())} pipe-to-ground ends): the router lays no "
                         "pipe there")
        elif t.entities:
            lines.append("  standing pipes: not recorded (a read from before 4.0.33): a routed "
                         "pipe may be laid touching one and join it; read-terrain --entities "
                         "records them")
        if isinstance(er.get("roboports"), list):
            ports = er["roboports"]
            on = sum(1 for p in ports if len(p) >= 6 and p[5])
            lines.append(f"  roboports (the whole surface, same read): {len(ports)} stand, {on} "
                         "with power: floorplan judges robot reach against them")
        g = er.get("grid")
        if isinstance(g, dict):
            at = ",".join(_fmt(v) for v in g.get("at") or ())
            if grid(t) is not None:
                from . import power
                lines.append(f"  power grid (the pole at {at}, same read): "
                             f"{power.grid_text(g)}: cover power bridges to its poles")
            else:
                lines.append(f"  power grid (the pole at {at}, same read): none recorded, "
                             f"{g.get('why') or 'no network'}")
    if t.enemies:
        lines.append("  enemies: " + ", ".join(f"{n} {k}" for k, n in sorted(t.enemies.items())))
    return lines
