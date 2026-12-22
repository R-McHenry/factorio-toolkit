"""An area of a game out of its memory (X23): what stands on it and what that holds.

One pass over the area's chunks gives every entity there is (``entities``): the force's own,
trees, ore, cliffs, rocks, nests. ``pieces`` takes the force's from it, as the Lua of the one
read lists them (``lua/read.lua``, X1), and ``contents`` what they hold; ``fk.terrain.memory``
takes the ground from the same pass. Two asked at one moment share it.

Reads go a level at a time: all chunks, all entities on them, then what each of them points to,
so that thousands of small places come in a few copies (``_Process.gather``).
"""
from __future__ import annotations

import json
import struct
from bisect import bisect_left
from collections import namedtuple

from .memory import Unreadable
from .reading import GHOST, ORDERED_OUT, STANDING

__all__ = ["Piece", "pieces", "contents", "entities", "types", "SKIP", "KEPT"]

#: one of the force's entities: its name and type (a ghost's are what it is a ghost of), the
#: game's position of it, its direction and state, its unit number, and where it and its class are
Piece = namedtuple("Piece", "name type x y d state unit at table")

#: types a reading passes over, as ``lua/read.lua`` lists them
SKIP = frozenset("""resource fish character corpse character-corpse item-entity item-request-proxy
construction-robot logistic-robot combat-robot highlight-box speech-bubble explosion
smoke-with-trigger particle-source projectile beam stream sticker fire deconstructible-tile-proxy
tile-ghost tree cliff""".split())


def types(m, game) -> dict:
    """{entity name: type} of the game's prototypes, the same for as long as it runs."""
    if "types" not in m.fixed:
        m.fixed["types"] = json.loads(game.lua(
            "local t = {} for n, p in pairs(prototypes.entity) do t[n] = p.type end "
            "rcon.print(helpers.table_to_json(t))"))
    return m.fixed["types"]


def _chunks(m, surface: int, box) -> list:
    """``(cx, cy, address)`` of the chunks under a box of tiles; None: all there are."""
    p, at = m.p, m.at

    def row(a):
        low, high, data = (p.i32(a + at["ChunkRow.lowIndex"]), p.i32(a + at["ChunkRow.highIndex"]),
                           p.u64(a + at["ChunkRow.data"]))
        return low, high if data else low, data

    def part(low, high, first, last):
        return range(low, high) if box is None else range(max(low, first >> 5),
                                                           min(high, (last >> 5) + 1))
    left, right, columns = row(surface + at["Surface.@InfiniteRectangle<Chunk *>"])
    out = []
    for cx in part(left, right, *((box[0], box[2]) if box else (0, 0))):
        low, high, data = row(columns + (cx - left) * at["sizeof ChunkRow"])
        ys = part(low, high, *((box[1], box[3]) if box else (0, 0)))
        if len(ys):
            for cy, a in zip(ys, struct.unpack(f"<{len(ys)}Q", p.read(data + (ys[0] - low) * 8,
                                                                       len(ys) * 8))):
                if a:
                    out.append((cx, cy, a))
    return out


def entities(m, surface: int, box) -> tuple:
    """(the chunks under ``box``, the entities on them), an entity ``(address, virtual table,
    prototype, x, y, left, top, right, bottom, turn, usage)`` with lengths in 256ths of a tile."""
    reach = box and tuple(v >> 5 for v in box)
    for (s, had), got in m.kept.items():
        if s == surface and (had is None or reach is not None and had[0] <= reach[0]
                             and had[1] <= reach[1] and reach[2] <= had[2] and reach[3] <= had[3]):
            return got                              # of a wider box: the callers take theirs
    key = surface, reach
    if key not in m.kept:
        p, at = m.p, m.at
        chunks = _chunks(m, surface, box)
        heads = p.gather([a + at["Chunk.advancedTiles"] for _x, _y, a in chunks], 2048)
        nodes = [n for n, in struct.iter_unpack("<Q", heads) if n]
        node, size = m.form(("EntityConnector.nextOnTile", "Q"), ("EntityConnector.entity", "Q"))
        found: dict = {}
        while nodes:
            links = list(node.iter_unpack(p.gather(nodes, size)))
            found.update(dict.fromkeys([e for _n, e in links]))
            nodes = [n for n, _e in links if n]
        body, size = m.form(("table", "Q"), ("Entity.prototype", "Q"), ("Entity.position", "ii"),
                            ("Entity.boundingBox", "iiiiI"), ("Entity.usageBitMask", "H"))
        every = list(found)
        m.kept[key] = chunks, [(a, *b) for a, b in zip(every, body.iter_unpack(p.gather(every,
                                                                                        size)))]
    return m.kept[key]


#: a box that is not turned: the way its top points, a vector of two 16-bit parts
_UPRIGHT = struct.unpack("<I", struct.pack("<hh", 0, -32767))[0]


def _turned_in(body, x0, y0, x1, y1) -> bool:
    """Whether a box turned about its centre, ``(left, top, right, bottom, turn)`` before it is
    turned, overlaps an upright one: no line parallel to a side of either parts the two."""
    left, top, right, bottom, turn = body
    ux, uy = (v / 32767 for v in struct.unpack("<hh", struct.pack("<I", turn)))
    dx, dy = (left + right - x0 - x1) / 2, (top + bottom - y0 - y1) / 2
    w, h, aw, ah = (right - left) / 2, (bottom - top) / 2, (x1 - x0) / 2, (y1 - y0) / 2
    ax, ay = abs(ux), abs(uy)
    return (abs(dx) < aw + w * ay + h * ax and abs(dy) < ah + w * ax + h * ay
            and abs(dx * uy - dy * ux) < w + aw * ay + ah * ax
            and abs(dx * ux + dy * uy) < h + aw * ax + ah * ay)


def pieces(m, game, box=None) -> tuple:
    """``(area, [Piece])``: what the force has in a box of cells, as the one read lists it (X1).
    With no box, all it has on the surface, and ``area`` is the box of tiles that holds it."""
    p, at = m.p, m.at
    kinds = types(m, game)
    fid = m._force_id(game.force)
    _chunks_, every = entities(m, m.surface(game.surface), box)
    owned, ghosts = [], []
    kind: dict = {}
    for e in every:
        k = kind.get(e[2])
        if k is None:
            name = m._name(e[2])
            t = kinds.get(name)
            of = () if t in SKIP else m.class_of(e[1])
            k = kind[e[2]] = (name, t, ghosts) if "EntityGhost" in of else \
                (name, t, owned) if "EntityWithOwner" in of else ()
        if k:
            k[2].append((e, k[0], k[1]))
    # a ghost holds the entity it is a ghost of: its force, name and direction are that one's
    inner = _pointers(p, [e[0] + at["EntityGhost.innerEntity"] for e, _n, _t in ghosts])
    head, size = m.form(("table", "Q"), ("Entity.prototype", "Q"))
    inside = {e[0]: (a, *b) for (e, _n, _t), a, b in zip(ghosts, inner, head.iter_unpack(
        p.gather(inner, size)))}
    force = at["EntityWithOwner.forceID"]
    ours = []                                       # (entity, name, type, unit number)
    for these, bodies, number in (
            (owned, [e[0] for e, _n, _t in owned], at["EntityWithOwner.unitNumber"]),
            (ghosts, inner, at["Ghost.unitNumber"])):
        these = [t for t, f in zip(these, p.gather([a + force for a in bodies], 1)) if f == fid]
        ours += [(*t, unit) for t, unit in zip(these, _pointers(
            p, [e[0] + number for e, _n, _t in these]))]
    if box is not None:
        x0, y0, x1, y1 = (box[0] << 8, box[1] << 8, box[2] + 1 << 8, box[3] + 1 << 8)
        ours = [o for o in ours if (
            o[0][5] < x1 and o[0][7] > x0 and o[0][6] < y1 and o[0][8] > y0
            if o[0][9] == _UPRIGHT else _turned_in(o[0][5:10], x0, y0, x1, y1))]
        area = box[0], box[1], box[2] + 1, box[3] + 1
    elif ours:
        area = (min(o[0][5] for o in ours) >> 8, min(o[0][6] for o in ours) >> 8,
                -(-max(o[0][7] for o in ours) >> 8), -(-max(o[0][8] for o in ours) >> 8))
    else:
        area = 0, 0, 1, 1
    bodies = []
    for e, name, t, _unit in ours:
        got = inside.get(e[0])
        if got is None:
            bodies.append((e[0], e[1], e[2], name, t))
        else:
            name = m._name(got[2])
            bodies.append((*got, name, kinds.get(name)))
    out_of = at["EntityUsageBitMask.TO_BE_DECONSTRUCTED"]
    return area, [Piece(b[3], b[4], e[3], e[4], d,
                        GHOST if e[0] in inside else ORDERED_OUT if e[10] & out_of else STANDING,
                        unit, b[0], b[1])
                  for (e, _n, _t, unit), b, d in zip(ours, bodies, _directions(m, bodies))]


def _directions(m, bodies) -> list:
    """The direction of each of ``(address, virtual table, prototype, ...)``."""
    out = [0] * len(bodies)
    by_class: dict = {}
    for i, b in enumerate(bodies):
        by_class.setdefault(b[1], []).append(i)
    for table, these in by_class.items():
        turn = m._turn(table, bodies[these[0]][2])
        if turn == -1:
            continue
        if isinstance(turn, str):
            for i in these:
                out[i] = m._direction(bodies[i][0], bodies[i][2], turn)
        else:
            for i, d in zip(these, m.p.gather([bodies[i][0] + turn for i in these], 1)):
                out[i] = d
    return out


# -- what they hold --------------------------------------------------------------------------------

_FUEL = ("fuel", "@.fuelInventory"), ("burnt_result", "@.burntResultInventory")
_CRAFTER = (_FUEL[0], ("crafter_input", "CraftingMachine.sourceInventory"),
            ("crafter_output", "CraftingMachine.resultInventory"),
            ("crafter_modules", "CraftingMachine.moduleInventory"), _FUEL[1],
            ("crafter_trash", "CraftingMachine.trashInventory"))
#: the inventories of the types read from memory, in the game's order and by the game's names:
#: ``*`` a pointer to one, ``@`` one of the burner that is its energy source, if it has one.
#: What any other type holds the game is asked for (``lua/said.lua``).
_INVENTORIES = {
    "container": (("chest", "*ContainerEntity.inventory"),),
    "logistic-container": (("chest", "*ContainerEntity.inventory"),
                           ("logistic_container_trash", "LogisticContainer.trashInventory")),
    "assembling-machine": _CRAFTER,
    "furnace": _CRAFTER,
    "lab": (("lab_input", "Lab.inputInventory"), ("lab_modules", "Lab.moduleInventory"),
            ("lab_trash", "Lab.trashInventory")),
    "mining-drill": (_FUEL[0], ("mining_drill_modules", "MiningDrill.moduleInventory"), _FUEL[1]),
    "boiler": _FUEL,
    "reactor": _FUEL,
    "inserter": _FUEL,
    "beacon": (("beacon_modules", "Beacon.broadcastModuleInventory"),),
    "roboport": (("roboport_robot", "Roboport.robotInventory"),
                 ("roboport_material", "Roboport.materialInventory")),
    "ammo-turret": (("turret_ammo", "AmmoTurret.inventory"),),
}
_SOURCE = {"assembling-machine": "CraftingMachine", "furnace": "CraftingMachine",
           "mining-drill": "MiningDrill", "boiler": "Boiler", "reactor": "Reactor",
           "inserter": "Inserter"}
_LANES = ("TransportBeltConnectable.leftLine", "TransportBeltConnectable.rightLine")
#: the lanes of the belts read from memory, ``lane1`` first
_BELTS = {
    "transport-belt": _LANES,
    "underground-belt": (*_LANES, "UndergroundBelt.leftUndergroundLine",
                         "UndergroundBelt.rightUndergroundLine"),
    "splitter": (*_LANES, *(f"Splitter.{n}" for n in (
        "secondaryLeftLine", "secondaryRightLine", "leftSplitLine", "rightSplitLine",
        "secondaryLeftSplitLine", "secondaryRightSplitLine"))),
}
#: the types whose contents are read from memory
KEPT = frozenset(_INVENTORIES) | frozenset(_BELTS)


def contents(m, found) -> tuple:
    """What pieces hold and what their inserters reach, by their addresses:
    ``({at: ((inventory or lane, item, count), ...)}, {at: hand}, {at: (pickup, drop)})``, for
    the types of ``KEPT``, as the one read words it (X1)."""
    by: dict = {}
    for p in found:
        if p.state != GHOST and p.type in KEPT:
            by.setdefault(p.type, []).append(p.at)
    holds: dict = {}
    _inventories(m, by, holds)
    _lanes(m, by, holds)
    return holds, *_hands(m, by.get("inserter", ()))


def _held(m, key: int) -> str:
    """An item by its number, as a reading words it: ``NAME``, or ``NAME@QUALITY``."""
    name, quality = m._of_list("Item", key & 0xFFFF), m._of_list("Quality", key >> 16 & 0xFF)
    return name if quality == "normal" else f"{name}@{quality}"


def _in_order(key: int) -> tuple:
    """The game lists contents by item, then by quality."""
    return key & 0xFFFF, key >> 16


def _pointers(p, places) -> tuple:
    return struct.unpack(f"<{len(places)}Q", p.gather(places, 8))


def _inventories(m, by, holds):
    p, at = m.p, m.at
    spots = []                                      # (entity, place in its list, label, inventory)
    for kind, wanted in _INVENTORIES.items():
        these = by.get(kind)
        if not these:
            continue
        burner = {}
        if kind in _SOURCE:
            to = at[f"{_SOURCE[kind]}.energySource"]
            have = [(e, s) for e, s in zip(these, _pointers(p, [e + to for e in these])) if s]
            burner = {e: s for (e, s), t in zip(have, _pointers(p, [s for _e, s in have]))
                      if m.class_of(t)[0] == "Burner"}
        for n, (label, member) in enumerate(wanted):
            if member[0] == "@":
                to = at["Burner" + member[1:]]
                spots += [(e, n, label, s + to) for e, s in burner.items()]
            elif member[0] == "*":
                to = at[member[1:]]
                spots += [(e, n, label, a) for e, a in zip(these, _pointers(
                    p, [e + to for e in these])) if a]
            else:
                to = at[member]
                spots += [(e, n, label, e + to) for e in these]
    head, size = m.form(("Inventory.data", "Q"), ("Inventory.dataSize", "H"))
    step = at["sizeof ItemStack"]
    slots, owner = [], []
    for spot, (data, n) in zip(spots, head.iter_unpack(p.gather([s[3] for s in spots], size))):
        slots += range(data, data + n * step, step)
        owner += [spot] * n
    stack, size = m.form(("ItemStack.count", "I"), ("ItemStack.itemID", "H"),
                         ("ItemStack.qualityID", "B"))
    sums: dict = {}
    for spot, (count, item, quality) in zip(owner, stack.iter_unpack(p.gather(slots, size))):
        if item and count:
            to = sums.setdefault(spot, {})
            key = item | quality << 16
            to[key] = to.get(key, 0) + count
    for spot in sorted(sums, key=lambda s: s[:2]):
        holds.setdefault(spot[0], []).extend(
            (spot[2], _held(m, k), sums[spot][k]) for k in sorted(sums[spot], key=_in_order))


def _lanes(m, by, holds):
    """Belts joined end to end share one line of items; each has a range of it."""
    p, at = m.p, m.at
    link, size = m.form(("TransportLineConnector.line", "Q"),
                        ("TransportLineConnector.range", "ii"))
    parts = []                                      # (entity, lane, line, from, to)
    for kind, members in _BELTS.items():
        these = by.get(kind, ())
        for n, member in enumerate(members):
            to = at[member]
            parts += [(e, n, *got) for e, got in zip(these, link.iter_unpack(
                p.gather([e + to for e in these], size)))]
    lines = list({q[2] for q in parts if q[2]})
    deque = at["TransportLine.items"]
    first = at["TransportLine.distanceToFirst"]
    begins = struct.unpack(f"<{len(lines)}i", p.gather([a + first for a in lines], 4))
    name = "CompactDeque<ItemOnTransportLine>."
    row, size = m.form((name + "_data", "Q"), (name + "_capacity", "I"), (name + "_head", "I"),
                       (name + "_size", "I"))
    queues = list(row.iter_unpack(p.gather([a + deque for a in lines], size)))
    step = at["sizeof ItemOnTransportLine"]
    places = []
    for data, room, head, n in queues:
        if n > room:
            raise Unreadable("a belt's items do not read")
        places += [data + (head + k) % room * step for k in range(n)]
    stack = at["ItemOnTransportLine.stack"]
    form = struct.Struct(f"<i{stack + at['ItemStack.count'] - 4}xI"
                         f"{at['ItemStack.itemID'] - 4}xHB")
    items = form.iter_unpack(p.gather(places, form.size))
    along = {}                                      # line -> (each item's place, (item, count))
    for a, begin, (_d, _r, _h, n) in zip(lines, begins, queues):
        where, what = [], []
        for _ in range(n):
            gap, count, item, quality = next(items)
            where.append(begin)
            what.append((item | quality << 16, count))
            begin += gap
        along[a] = where, what
    words: dict = {}
    for e, n, line, low, high in sorted(parts, key=lambda q: q[1]):
        where, what = along.get(line, ((), ()))
        i, j = bisect_left(where, low), bisect_left(where, high)
        if i == j:
            continue
        sums: dict = {}
        for key, count in what[i:j]:
            sums[key] = sums.get(key, 0) + count
        to = holds.setdefault(e, [])
        for key in sorted(sums, key=_in_order) if len(sums) > 1 else sums:
            word = words.get(key)
            if word is None:
                word = words[key] = _held(m, key)
            to.append((f"lane{n + 1}", word, sums[key]))


def _hands(m, these) -> tuple:
    p, at = m.p, m.at
    stack, size = m.form(("ItemStack.count", "I"), ("ItemStack.itemID", "H"))
    held = stack.iter_unpack(p.gather([e + at["Inserter.heldStack"] for e in these], size))
    hand = {e: ("hand", m._of_list("Item", item), n) for e, (n, item) in zip(these, held)
            if item and n}
    reach = []
    for member in ("pickupTarget", "dropTarget"):
        to = at[f"Inserter.{member}"] + at["TargeterBase.target"]
        got = _pointers(p, [e + to for e in these])
        form, size = m.form(("Entity.prototype", "Q"), ("Entity.position", "ii"))
        there = [a for a in got if a]
        said = {a: (m._name(q), x, y) for a, (q, x, y) in zip(there, form.iter_unpack(
            p.gather(there, size)))}
        reach.append([said.get(a, ()) for a in got])
    return hand, dict(zip(these, zip(*reach)))
