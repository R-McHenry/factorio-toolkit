"""fkcore.platform: a space platform's foundation, and what a platform will not lay (4.0.26).

A layout with a ``space-platform-hub`` in it is a platform (the hub is ``Chest<plain, hold,
chest=space-platform-hub>``). A platform builds from its hub, on foundation it lays itself from
tile ghosts, and three things about that are not in a layout's entities:

* **the foundation**: a tile under every entity. The hub's starter pack lays the hub's own tiles
  and one row round them (hub on -4..3, foundation -5..4): that stands before anything is pasted.
* **a collector's mouth**: an asteroid collector takes foundation only under the two rows at its
  back. Its front row and three rows beyond stay empty space.
* **holes and islands**: a platform will not lay a tile that closes an empty tile in, so an
  enclosed empty tile is filled; and it lays only foundation that touches what stands, so
  foundation joined to the hub's by no tile is never laid and its entity stays a ghost for good.

:func:`foundation` works all of it out from the entities alone (no game), so the build's report
says it (the build's ``report_checks`` step) and the sim's paste lays the same tiles (:func:`lay`). Tiles
join by their sides, not their corners. Every position here is a cell; :func:`read` and
:func:`lay` are where the game's positions come in and go out. Pure but for :func:`lay` and
:func:`read`.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field

from . import cells
from .transform import Mismatch

__all__ = ["HUB", "TILE", "Foundation", "is_platform", "foundation", "lay", "read", "Row"]

HUB = "space-platform-hub"
TILE = "space-platform-foundation"
COLLECTOR = "asteroid-collector"
#: the starter pack's foundation: the hub's tiles and this many rows round them
PACK = 1
#: rows beyond a collector's front row that stay empty
BEYOND = 3
_STEP = {0: (0, -1), 4: (1, 0), 8: (0, 1), 12: (-1, 0)}
_SIDES = ((1, 0), (-1, 0), (0, 1), (0, -1))


@dataclass
class Row:
    """An entity as :func:`foundation` reads one: its origin cell and direction."""
    key: str
    name: str
    x: int
    y: int
    dir: int = 0
    attrs: dict = field(default_factory=dict)


@dataclass
class Foundation:
    hub: tuple                          # the hub's origin cell
    tiles: set                          # every foundation tile the layout stands on, fills too
    standing: set                       # what stands before the paste (the hub's pack, or as read)
    under: dict                         # {tile: the entity on it}
    fills: list                         # enclosed empty tiles, filled
    mouth: dict                         # {tile kept empty: its collector}
    islands: list                       # [(key, name, x, y, tiles, gap, nearest joined tile)]
    problems: list                      # [(code, where, msg)]

    @property
    def new(self):
        """The tiles to lay: wanted and not standing."""
        return self.tiles - self.standing

    def summary(self):
        bits = [f"{len(self.standing & self.tiles)} stand",
                f"{len(self.new)} to lay"]
        line = f"foundation {len(self.tiles)} tiles: " + ", ".join(bits)
        if self.fills:
            line += (f"; {len(self.fills)} enclosed empty tile{'s' if len(self.fills) != 1 else ''}"
                     " filled (a platform lays no tile that closes a hole in): "
                     + " ".join(f"{x},{y}" for x, y in self.fills[:8])
                     + (" ..." if len(self.fills) > 8 else ""))
        if self.mouth:
            n = len(set(self.mouth.values()))
            line += (f"; {len(self.mouth)} tiles kept empty before {n} collector"
                     f"{'s' if n != 1 else ''}")
        return line


def _attrs(e):
    return (e.get("attrs") if isinstance(e, dict) else getattr(e, "attrs", None)) or {}


def _row(e, cat, node):
    """A layout entity (read as ``node``'s), or a paste's codec row (its game position, the
    game's side: its origin cell through ``cat.origin_of``) -> a :class:`Row`."""
    if isinstance(e, Row):
        return e
    if isinstance(e, dict):
        d = int(e.get("direction") or e.get("dir") or 0)
        x, y = cat.origin_of(e["name"], float(e["x"]), float(e["y"]), d)
        return Row(str(e.get("src") or e.get("key") or e["name"]), e["name"], x, y, d, _attrs(e))
    x, y = e.xy(node)
    return Row(str(e.key), e.name, x, y, int(e.d(node) or 0), _attrs(e))


def _node_of(entities, node):
    """The node a list of layout entities is read in: ``node``, or the one they all stand in."""
    if node is not None:
        return node
    nodes = {id(e.node): e.node for e in entities if not isinstance(e, (dict, Row))}
    if len(nodes) > 1:
        raise Mismatch("platform.foundation: entities of several layouts; name the node to read "
                       "them in")
    return next(iter(nodes.values()), None)


def is_platform(entities):
    """A layout with a platform hub in it is a platform."""
    return any((e["name"] if isinstance(e, dict) else e.name) == HUB for e in entities)


def foundation(entities, cat, standing=None, node=None):
    """The foundation ``entities`` (a layout's, read as ``node``'s, default the one they stand
    in; or a paste's codec rows) need, or None when there is no hub among them. ``standing``:
    the foundation cells that stand already (read from the game by a paste); without it, what
    the hub's starter pack lays. Entities never built (``dnp``) and names the catalog does not
    hold are left out."""
    entities = list(entities)
    node = _node_of(entities, node)
    rows = [_row(e, cat, node) for e in entities
            if cat.has_entity(e["name"] if isinstance(e, dict) else e.name)]
    rows = [r for r in rows if not r.attrs.get("dnp")]
    hubs = [r for r in rows if r.name == HUB]
    if not hubs:
        return None
    hub = hubs[0]
    hx0, hy0, hx1, hy1 = cat.box(hub.name, (hub.x, hub.y), hub.dir)
    pack = {(x, y) for x in range(hx0 - PACK, hx1 + PACK + 1)
            for y in range(hy0 - PACK, hy1 + PACK + 1)}
    standing = set(pack if standing is None else standing)
    under, mouth, own = {}, {}, {}
    for r in rows:
        tiles = set(cat.cells(r.name, (r.x, r.y), r.dir))
        if cat.kind(r.name) == COLLECTOR:
            sx, sy = _STEP.get(r.dir % 16, (0, -1))
            x0, y0, x1, y1 = cat.box(r.name, (r.x, r.y), r.dir)
            if sx:
                front = x1 if sx > 0 else x0
                keep = {(front + sx * k, y) for k in range(BEYOND + 1) for y in range(y0, y1 + 1)}
            else:
                front = y1 if sy > 0 else y0
                keep = {(x, front + sy * k) for k in range(BEYOND + 1) for x in range(x0, x1 + 1)}
            for t in keep:
                mouth.setdefault(t, r.key)
            tiles -= keep
        own[r.key] = (r, tiles)
        for t in tiles:
            under.setdefault(t, r.key)
    want = standing | set(under)
    problems = []
    # a mouth tile with foundation on it: under another entity, or under what stands
    covered = {}
    for t in sorted(set(mouth) & want):
        covered.setdefault(mouth[t], []).append(t)
    for key, ts in covered.items():
        r = own[key][0]
        by = sorted({under[t] if t in under else "foundation that stands" for t in ts})
        problems.append(("platform-mouth", key,
                         f"{r.name} at {r.x},{r.y}: {len(ts)} of the tiles before it that "
                         f"must stay empty space (its front row and {BEYOND} beyond) hold "
                         f"{', '.join(by)} (first {ts[0][0]},{ts[0][1]}); it collects nothing "
                         "through foundation"))
    # holes: the empty tiles reached from outside the box are open; the rest are closed in
    every = want | set(mouth)
    bx0, by0 = min(x for x, _ in every) - 1, min(y for _, y in every) - 1
    bx1, by1 = max(x for x, _ in every) + 1, max(y for _, y in every) + 1
    seen, todo = {(bx0, by0)}, [(bx0, by0)]
    while todo:
        cx, cy = todo.pop()
        for dx, dy in _SIDES:
            t = (cx + dx, cy + dy)
            if bx0 <= t[0] <= bx1 and by0 <= t[1] <= by1 and t not in seen and t not in want:
                seen.add(t)
                todo.append(t)
    fills, shut = [], {}
    for y in range(by0, by1 + 1):
        for x in range(bx0, bx1 + 1):
            t = (x, y)
            if t in want or t in seen:
                continue
            if t in mouth:
                shut.setdefault(mouth[t], []).append(t)
            else:
                fills.append(t)
    for key, ts in shut.items():
        r = own[key][0]
        problems.append(("platform-mouth", key,
                         f"{r.name} at {r.x},{r.y}: {len(ts)} of the tiles before it that "
                         f"must stay empty are closed in by foundation (first {ts[0][0]},"
                         f"{ts[0][1]}): no asteroid reaches it, and the platform lays no tile "
                         "that closes a hole in"))
    want |= set(fills)
    # islands: foundation joined to what stands by no tile is never laid
    seeds = (standing & want) or (pack & want)
    joined, todo = set(seeds), list(seeds)
    while todo:
        cx, cy = todo.pop()
        for dx, dy in _SIDES:
            t = (cx + dx, cy + dy)
            if t in want and t not in joined:
                joined.add(t)
                todo.append(t)
    islands = []
    for key in sorted(own):
        r, tiles = own[key]
        if not tiles or tiles & joined:
            continue
        gap, near = min(((abs(a[0] - b[0]) + abs(a[1] - b[1]) - 1, b)
                         for a in tiles for b in joined), key=lambda q: (q[0], q[1][1], q[1][0]))
        islands.append((key, r.name, r.x, r.y, sorted(tiles), gap, near))
        problems.append(("platform-island", key,
                         f"{r.name} at {r.x},{r.y}: its foundation ({len(tiles)} tile"
                         f"{'s' if len(tiles) != 1 else ''}) touches nothing joined to the hub's "
                         f"({gap} empty tile{'s' if gap != 1 else ''} from {near[0]},{near[1]}, "
                         "the nearest that is). A platform lays only foundation that touches "
                         "what stands: these tiles and the entity stay ghosts"))
    return Foundation((hub.x, hub.y), want, standing, under, sorted(fills, key=lambda t: (t[1], t[0])),
                      mouth, islands, problems)


# -- the game ---------------------------------------------------------------------------------------
def _q(text):
    return json.dumps(str(text))


def lua_read(surface, area):
    """A surface's platform, hub and foundation tiles inside ``area`` (a box: its first and last
    cells). Reads only. Replies JSON in the game's positions: {platform: name or false, hub:
    [x, y, direction], tiles: [[x, y] ...]}; {none: true} for no surface."""
    from .link import game_area
    x0, y0, x1, y1 = game_area(area)
    return f"""
local s = game.get_surface({_q(surface)})
if not s then rcon.print('{{"none":true}}') return end
local p = s.platform
local out = {{platform = p and p.name or false, tiles = {{}}}}
if p and p.hub and p.hub.valid then out.hub = {{p.hub.position.x, p.hub.position.y, p.hub.direction}} end
for _, t in pairs(s.find_tiles_filtered{{area = {{{{{x0}, {y0}}}, {{{x1}, {y1}}}}}, name = {_q(TILE)}}}) do
  out.tiles[#out.tiles + 1] = {{t.position.x, t.position.y}}
end
rcon.print(helpers.table_to_json(out))
"""


def lua_lay(surface, force, tiles):
    """Tile ghosts of foundation on the cells ``tiles`` that have neither the tile nor its ghost
    (each sent as its tile and the game position of its centre, ``cells.centre_of``). Replies
    ``laid open``: ghosts made now, and the surface's tile ghosts in all."""
    flat = ",".join("{{{},{},{},{}}}".format(x, y, *cells.centre_of((x, y))) for x, y in tiles)
    return f"""
local s = game.get_surface({_q(surface)})
local laid = 0
for _, t in pairs({{{flat}}}) do
  local at = {{t[3], t[4]}}
  if s.get_tile(t[1], t[2]).name ~= {_q(TILE)}
     and #s.find_entities_filtered{{type = 'tile-ghost', position = at}} == 0 then
    if s.create_entity{{name = 'tile-ghost', inner_name = {_q(TILE)}, position = at,
                       force = {_q(force)}}} then laid = laid + 1 end
  end
end
rcon.print(laid .. ' ' .. s.count_entities_filtered{{type = 'tile-ghost'}})
"""


def read(r, surface, area, cat=None):
    """-> {platform, hub, tiles} of ``surface`` as the game has it, or None (no such surface):
    ``tiles`` the foundation's cells, ``hub`` the hub's origin cell (``cat`` None takes the
    default catalog). ``area`` is a box, its first and last cells."""
    got = json.loads(r.lua(lua_read(surface, area)).strip() or '{"none":true}')
    if got.get("none"):
        return None
    tiles = got.get("tiles")
    got["tiles"] = {cells.cell_of(t[0], t[1]) for t in (tiles if isinstance(tiles, list) else ())}
    hub = got.get("hub")
    if isinstance(hub, list) and len(hub) >= 2:
        from .codec import default_catalog
        cat = default_catalog(cat)
        got["hub"] = cat.origin_of(HUB, hub[0], hub[1], hub[2] if len(hub) > 2 else None)
    return got


def lay(r, surface, force, f, batch=400):
    """The foundation's new tiles as tile ghosts (the platform lays them from its hub).
    -> (ghosts made, the surface's open tile ghosts)."""
    tiles = sorted(f.new, key=lambda t: (t[1], t[0]))
    laid, left = 0, 0
    for i in range(0, max(len(tiles), 1), batch):
        got = r.lua(lua_lay(surface, force, tiles[i:i + batch])).split()
        if len(got) < 2 or not got[0].isdigit():
            raise RuntimeError(f"foundation not laid on {surface}: {' '.join(got)[:200]}")
        laid += int(got[0])
        left = int(got[1])
    return laid, left
