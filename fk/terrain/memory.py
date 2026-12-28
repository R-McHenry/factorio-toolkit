"""The ground of an area out of a game's memory (X23): the same ``Terrain`` as the Lua of
``fk.terrain.read`` gives (Z1, Z2), from the chunks' tiles and the entities that stand on them.
Nothing is asked of the game but, once, which tiles block. A position is kept in 256ths of a tile:
its cell is the whole part (G7).
"""
from __future__ import annotations

import json
import re
import struct

from ..facts import cliffs as _cliffs
from ..game.memory_area import entities, types
from .file import Terrain

__all__ = ["ground"]


def _blocking(m, game) -> frozenset:
    """The names of the tiles that block what factories are built of."""
    from .read import BLOCKING
    if "blocking" not in m.fixed:
        m.fixed["blocking"] = frozenset(json.loads(game.lua(
            BLOCKING + " rcon.print(helpers.table_to_json(names))")) or ())
    return m.fixed["blocking"]


def ground(m, game, box, surface: str):
    """The ``Terrain`` of a box of cells (Z1), its surface properties apart."""
    p, at = m.p, m.at
    kinds, blocking = types(m, game), _blocking(m, game)
    s = m.surface(surface)
    x0, y0, x1, y1 = box
    # a cliff's cells lie round its position: those of one beside the box reach into it
    reach = _cliffs.reach() + 1
    chunks, every = entities(m, s, (x0 - reach, y0 - reach, x1 + reach, y1 + reach))
    whole = at["ChunkGeneratedStatus::Enum.Entities"]
    under = [(cx, cy, a) for cx, cy, a in chunks
             if x0 >> 5 <= cx <= x1 >> 5 and y0 >> 5 <= cy <= y1 >> 5]
    states = p.gather([a + at["Chunk.generatedStatus"] for _x, _y, a in under], 1)
    under = [c for c, state in zip(under, states) if state >= whole]
    have = {(cx, cy) for cx, cy, _a in under}

    def cells(cx, cy):
        return ((x, y) for y in range(max(y0, cy << 5), min(y1, (cy << 5) + 31) + 1)
                for x in range(max(x0, cx << 5), min(x1, (cx << 5) + 31) + 1))

    blocked: dict = {}
    tiles = p.gather([a + at["Chunk.tiles"] for _x, _y, a in under], 3072)
    names: dict = {}
    for i, (cx, cy, _a) in enumerate(under):
        b = tiles[i * 3072:(i + 1) * 3072]
        ids = list(zip(b[0::3], b[1::3]))
        for k in set(ids):
            if k not in names:
                name = m._of_list("Tile", k[0] | k[1] << 8)
                names[k] = name if name in blocking else None
            if names[k]:
                to = blocked.setdefault(names[k], set())
                n = -1
                for _ in range(ids.count(k)):
                    n = ids.index(k, n + 1)
                    to.add(((cx << 5) + (n >> 5), (cy << 5) + (n & 31)))
    if any(v & 31 for v in (x0, y0, x1 + 1, y1 + 1)):
        blocked = {k: {c for c in v if x0 <= c[0] <= x1 and y0 <= c[1] <= y1}
                   for k, v in blocked.items()}
    ungenerated = {c for cx in range(x0 >> 5, (x1 >> 5) + 1) for cy in range(y0 >> 5, (y1 >> 5) + 1)
                   if (cx, cy) not in have for c in cells(cx, cy)}

    resources, rocks, nests = {}, {}, {}
    cliffs, trees = set(), set()
    ore, stones, worms = [], [], []
    kind: dict = {}
    for e in every:
        k = kind.get(e[2])
        if k is None:
            name = m._name(e[2])
            k = kind[e[2]] = name, kinds.get(name)
        t = k[1]
        cell = e[3] >> 8, e[4] >> 8
        if t == "cliff":
            stones.append((e, k[0], cell))
        elif t == "simple-entity":
            # a rock is every cell its box overlaps (Z1), one centred beside the box too
            on = {(x, y) for x in range(e[5] >> 8, -(-e[7] >> 8))
                  for y in range(e[6] >> 8, -(-e[8] >> 8))
                  if x0 <= x <= x1 and y0 <= y <= y1 and (x >> 5, y >> 5) in have}
            if on:
                rocks.setdefault(k[0], set()).update(on)
        elif t in ("tree", "resource", "unit-spawner", "turret") \
                and x0 <= cell[0] <= x1 and y0 <= cell[1] <= y1 \
                and (cell[0] >> 5, cell[1] >> 5) in have:
            if t == "tree":
                trees.add(cell)
            elif t == "resource":
                ore.append((e[0], k[0], cell))
            else:
                worms.append((e[0], k[0], cell))
    for (_e, name, cell), (n,) in zip(ore, struct.iter_unpack("<I", p.gather(
            [e + at["ResourceEntity.resourceAmount"] for e, _n, _c in ore], 4))):
        resources.setdefault(name, {})[cell] = n
    if worms:
        enemy = m._force_id("enemy")
        for (_e, name, cell), force in zip(worms, p.gather(
                [e + at["EntityWithOwner.forceID"] for e, _n, _c in worms], 1)):
            if force == enemy:
                nests.setdefault(name, set()).add(cell)
    ways = _cliff_ways(m)
    for (e, name, cell), way in zip(stones, p.gather(
            [e[0] + at["Cliff.cliffOrientation"] for e, _n, _c in stones], 1)):
        on = _cliffs.cells(name, ways[way], cell, (e[3] / 256, e[4] / 256))
        if on is None:
            on = {(x, y) for x in range(e[5] >> 8, -(-e[7] >> 8))
                  for y in range(e[6] >> 8, -(-e[8] >> 8))}
        cliffs.update(c for c in on if x0 <= c[0] <= x1 and y0 <= c[1] <= y1
                      and (c[0] >> 5, c[1] >> 5) in have)
    return Terrain(surface, box, blocked, resources, frozenset(cliffs), frozenset(trees), rocks,
                   nests, frozenset(ungenerated))


def _cliff_ways(m) -> dict:
    """A cliff's orientation by its number, as the game's Lua spells it: ``west-to-east``."""
    if "ways" not in m.fixed:
        m.fixed["ways"] = {n: re.sub(r"(?<!^)(?=[A-Z])", "-", k.split(".")[1]).lower()
                           for k, n in m.at.items() if k.startswith("CliffOrientation.")}
    return m.fixed["ways"]
