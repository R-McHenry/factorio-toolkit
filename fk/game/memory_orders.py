"""What a force waits for on a surface, out of a game's memory (X23): its ghosts, what of its own is
to be taken down or upgraded, and the items all of that takes.

The game keeps these in lists, one lot for each force and surface (its ``ConstructionManager``), so
nothing that only stands is read. What a robot is on its way to is in none of the lists: it is in
that robot's orders. ``waiting`` reads both; the rest works on what it gives, and counts as the Lua
of a sample does (``fk.planner.record.SAMPLE_LUA``).
"""
from __future__ import annotations

import json
import struct
from bisect import bisect_left
from collections import Counter, namedtuple
from itertools import compress
from operator import ne

from . import link
from .memory import Unreadable

__all__ = ["Waiting", "waiting", "counted", "places", "requests", "ghosts", "owed", "alerts",
           "unarmed", "labs"]

#: ``ghosts``: ``(a tile's, name, quality, x, y)`` each; ``others``: ``(name, x, y)`` of what is to
#: be taken down or upgraded, once for each; ``into``: ``(name, quality)`` of what each upgrade
#: makes; ``asked``: {item: how many} the ghosts want put in them; ``areas``: ``(whether a
#: construction robot is free, boxes)`` of each network. Lengths are in 256ths of a tile.
Waiting = namedtuple("Waiting", "ghosts others into asked areas")


def places(m, game) -> dict:
    """{(it is a tile, name): ((item, how many), ...)} of what items place, the same for as long as
    the game runs."""
    if "places" not in m.fixed:
        got = json.loads(game.lua(
            "local function of(l) local t = {} for n, p in pairs(l) do local i = {} "
            "for _, x in pairs(p.items_to_place_this or {}) do "
            "i[#i + 1] = {x.name, x.count or 1} end "
            "if #i > 0 then t[n] = i end end return t end rcon.print(helpers.table_to_json("
            "{e = of(prototypes.entity), t = of(prototypes.tile)}))"))
        m.fixed["places"] = {(tile, name): tuple((i, n) for i, n in items)
                             for tile, kind in ((False, "e"), (True, "t"))
                             for name, items in dict(got[kind] or {}).items()}
    return m.fixed["places"]


def requests(m, game) -> dict:
    """{item: how many} that item requests on what stands still want. The game says it, in one short
    call, where the force has any: its list of them leaves out the ones that sleep until the item is
    there."""
    p, at = m.p, m.at
    a, n = p.span(m.force(game.force) + at["ForceData.entityCounts"])
    if "requests" not in m.fixed:
        m.fixed["requests"] = next(i for i in range(1, n // 4)
                                   if m._of_list("Entity", i) == "item-request-proxy")
    if not p.u32(a + 4 * m.fixed["requests"]):
        return {}
    return dict(json.loads(game.lua(
        f"local s, f = game.get_surface({link.q(game.surface)}), game.forces[{link.q(game.force)}] "
        "local n = {} for _, e in pairs(s.find_entities_filtered{force = f, "
        "type = 'item-request-proxy'}) do for _, i in pairs(e.item_requests) do "
        "local k = i.quality == 'normal' and i.name or i.name .. ':' .. i.quality "
        "n[k] = (n[k] or 0) + i.count end end rcon.print(helpers.table_to_json(n))")) or {})


def _pointers(p, spots) -> tuple:
    return struct.unpack(f"<{len(spots)}Q", p.gather(spots, 8)) if spots else ()


def _listed(m, head: int, n: int = 8) -> dict:
    """The members of one of the game's lists, in order: {where one hangs in it: the ``n`` bytes
    from there on that begin with where the next one hangs}. What was in the list at the last look
    is read in one go first: neighbours that still follow each other are taken together, and only
    what is new is read one by one. Where nothing changed the answer is the last one, the very
    same."""
    p, at = m.p, m.at
    size = p.u64(head + at["OrderList.listSize"])
    if not size:
        return {}
    end, after = head + at["OrderList.data"], at["OrderHook.next"]
    node = p.u64(end + after)
    last, was = m.last.get((head, n), ({}, b""))
    had, b = list(last), b""
    if had:
        try:
            b = p.gather([h + after for h in had], n)
        except Unreadable:
            had = []                    # some of it is gone, and its place with it
    if had and len(had) == size and b == was and node == had[0]:
        return last
    rows = [b[i:i + n] for i in range(0, len(b), n)]
    follows = [to for to, in struct.iter_unpack(f"<Q{n - 8}x", b)]
    place = dict(zip(had, range(len(had))))
    ends = list(compress(range(len(had)), map(ne, follows, had[1:] + [0])))
    order: list = []
    found: list = []
    while node != end and node and len(order) < size:
        i = place.get(node)
        if i is None:
            order.append(node)
            found.append(p.read(node + after, n))
            node = int.from_bytes(found[-1][:8], "little")
        else:
            j = ends[bisect_left(ends, i)]
            order += had[i:j + 1]
            found += rows[i:j + 1]
            node = follows[j]
    out = dict(zip(order, found))
    if node != end or len(out) != size:
        raise Unreadable(f"no list at {head:#x}")
    m.last[head, n] = out, b"".join(found)
    return out


def _robots(m, managers, networks) -> tuple:
    """What robots are on their way to: (ghosts, what to take down, what to upgrade)."""
    p, at = m.p, m.at
    robots = [r for n in networks for r in p.pointers(n + at["LogisticNetwork.allRobots"])]
    for manager in managers:
        robots += [p.u64(e) for e in p.tree(manager + at["LogisticManager.noNetworkRobots"])]
    queue = at["RobotWithLogisticInterface.orderQueue"] + at["RobotOrders.begin_"]
    size, orders = at["sizeof WorkerRobotOrder"], []
    for a, b in struct.iter_unpack("<QQ", p.gather([r + queue for r in robots], 16)
                                   if robots else b""):
        if b < a or (b - a) % size or b - a > 1000 * size:
            raise Unreadable(f"no orders at {a:#x}")
        orders += range(a, b, size)
    out: tuple = ([], [], [])
    if not orders:
        return out
    kinds = p.gather([o + at["WorkerRobotOrder.type"] for o in orders], 1)
    job = at["WorkerRobotOrder.data"] + at["TargeterBase.target"]
    for got, kind, targets in zip(out, ("Construct", "Deconstruct", "Upgrade"), (
            ("ConstructionJob.constructionTarget",), ("DeconstructionJob.deconstructionTarget",),
            ("UpgradeJob.upgradeTarget1", "UpgradeJob.upgradeTarget2"))):
        these = [o for o, k in zip(orders, kinds) if k == at[f"RobotOrderType.{kind}"]]
        for t in targets:
            got += [e for e in _pointers(p, [o + job + at[t] for o in these]) if e]
    # a robot takes several tiles at once
    more = at["WorkerRobotOrder.data"] + at["ConstructionJob.tileGhostJobData"] \
        + at["TileGhostJobData.ghosts"]
    size, tiles = at["sizeof TileTarget"], []
    builds = [o for o, k in zip(orders, kinds) if k == at["RobotOrderType.Construct"]]
    for a, b in struct.iter_unpack("<QQ", p.gather([o + more for o in builds], 16)
                                   if builds else b""):
        if b < a or (b - a) % size or b - a > 1000 * size:
            raise Unreadable(f"no tiles at {a:#x}")
        tiles += range(a + at["TargeterBase.target"], b, size)
    out[0].extend([e for e in _pointers(p, tiles) if e])
    return out


def _areas(m, networks) -> tuple:
    """``Waiting.areas``: where each network's robots build. One that moves (a vehicle's or a
    player's) goes by where its owner is."""
    p, at = m.p, m.at
    out = []
    for n in networks:
        free = p.u32(n + at["LogisticNetwork.stationedConstructionRobots"]) > 0
        cells = p.pointers(n + at["LogisticNetwork.cells"])
        if len(cells) == 1 and p.read(cells[0] + at["LogisticCell.logisticCellFlags"], 1)[0] \
                & at["LogisticCellOptions::Type.IsMobile"]:
            of = p.u64(cells[0] + at["LogisticCell.logisticParameters"])
            boxes = []
            if p.read(of + at["LogisticCellParameters.allowDispatchingRobots"], 1)[0] == 1:
                r = int(struct.unpack("<f", p.read(
                    of + at["LogisticCellParameters.constructionRadius"], 4))[0] * 256)
                x, y = struct.unpack("<ii", p.read(p.u64(cells[0] + at["LogisticCell.owner"])
                                                   + at["Entity.position"], 8))
                boxes = [(x - r, y - r, x + r, y + r)] if r >= 0 else []
        else:
            a, size = p.span(n + at["LogisticNetwork.minimizedConstructionAreas"])
            boxes = [b for b in struct.iter_unpack("<iiii", p.read(a, size) if size else b"")
                     if b[:2] != b[2:]]
        out.append((free, boxes))
    return tuple(out)


def _managers(m, game) -> tuple:
    """(its construction managers, its logistic managers, their networks) of the game's force on
    its surface."""
    of = [m._on_surface(game.force, f"{k.lower()}Managers", f"{k}Manager", game.surface)
          for k in ("Construction", "Logistic")]
    return (*of, [n for g in of[1] for n in m.p.pointers(
        g + m.at["LogisticManager.networks"]) if n])


def _lists(m, managers, *names):
    """Where the lists of each construction manager begin."""
    return [g + m.at[f"ConstructionManager.{name}{far}"] for g in managers for name in names
            for far in ("", "OutOfNetwork")]


def counted(m, game) -> dict:
    """{name: count} of the ghosts, an entity's and a tile's alike: what ``ghosts`` makes of
    ``waiting``, in a third of the time or less."""
    p, at = m.p, m.at
    builders, managers, networks = _managers(m, game)
    hook, after = at["Ghost.@OrderHook"], at["OrderHook.next"]
    n = max(at["EntityGhost.innerEntity"] + 8, at["TileGhost.innerTile"] + 2) - hook - after
    # a ghost's number and what is in it tell its name from an earlier look
    start = at["Ghost.unitNumber"] - hook - after
    names = m.last.setdefault("names", {})

    def by_name(rows):
        keys = [row[start:] for row in rows.values()]
        got = list(map(names.get, keys))
        if None in got:
            for h, key, name in zip(rows, keys, got):
                if name is None:
                    names[key] = _ghost_name(m, h - hook)
            got = [names[key] for key in keys]
        return Counter(got)

    lists, out = [], Counter()
    for head in _lists(m, builders, "toRebuild", "tilesToRebuild"):
        rows = _listed(m, head, n)
        had = m.last.get(("names", head))
        if had is None or had[0] is not rows:
            had = m.last["names", head] = rows, by_name(rows)
        lists.append(rows)
        out.update(had[1])
    more = [h for h in {e + hook for e in _robots(m, managers, networks)[0]}
            if not any(h in rows for rows in lists)]
    if more:
        b = p.gather([h + after for h in more], n)
        out.update(by_name({h: b[i:i + n] for h, i in zip(more, range(0, len(b), n))}))
    if len(names) > 2 * sum(out.values()) + 10000:
        names.clear()                   # most of them are built by now
    return dict(out)


def _ghost_name(m, e: int) -> str:
    p, at = m.p, m.at
    kind = p.u64(e) - p.base
    if kind == at["TileGhost::`vftable'"]:
        return m._of_list("Tile", p.u16(e + at["TileGhost.innerTile"]))
    if kind != at["EntityGhost::`vftable'"]:
        raise Unreadable(f"no ghost at {e:#x}")
    return m._name(p.u64(p.u64(e + at["EntityGhost.innerEntity"]) + at["Entity.prototype"]))


def waiting(m, game) -> Waiting:
    """What the game's force waits for on its surface."""
    p, at = m.p, m.at
    builders, managers, networks = _managers(m, game)
    todo, down, up = _robots(m, managers, networks)
    ghost, order = (at[f"{k}.@OrderHook"] for k in ("Ghost", "DeconstructionOrder"))
    todo += [h - ghost for head in _lists(m, builders, "toRebuild", "tilesToRebuild")
             for h in _listed(m, head)]
    down += [e for e in _pointers(p, [h - order + at["TargeterBase.target"] for head in _lists(
        m, builders, "toDeconstruct") for h in _listed(m, head)]) if e]
    up += [e for e in _pointers(p, [o + at["UpgradeOrder.entity"] for head in _lists(
        m, builders, "toUpgrade") for o in p.deque(head, at["sizeof UpgradeOrder"])]) if e]
    asked: Counter = Counter()
    rows = _ghosts(m, list(dict.fromkeys(todo)), asked)
    others, into = _marked(m, m._force_id(game.force), list(dict.fromkeys(down)),
                           list(dict.fromkeys(up)))
    return Waiting(rows, others, into, {m._item(k): n for k, n in asked.items()},
                   _areas(m, networks))


def _ghosts(m, these, asked) -> list:
    """``Waiting.ghosts``, and into ``asked`` what they want put in them."""
    p, at = m.p, m.at
    tile_of, entity_of = (p.base + at[f"{k}Ghost::`vftable'"] for k in ("Tile", "Entity"))
    head, size = m.form(("table", "Q"), ("Entity.position", "ii"))
    tiles, entities = [], []
    for e, (table, x, y) in zip(these, head.iter_unpack(p.gather(these, size) if these else b"")):
        if table == tile_of:
            tiles.append((e, x, y))
        elif table == entity_of:
            entities.append((e, x, y))
        else:
            raise Unreadable(f"no ghost at {e:#x}")
    ids = p.gather([e + at["TileGhost.innerTile"] for e, _x, _y in tiles], 2) if tiles else b""
    out = [(True, m._of_list("Tile", k), "normal", x, y)
           for (k,), (_e, x, y) in zip(struct.iter_unpack("<H", ids), tiles)]
    if not entities:
        return out
    inner = _pointers(p, [e + at["EntityGhost.innerEntity"] for e, _x, _y in entities])
    body, size = m.form(("Entity.prototype", "Q"), ("EntityWithOwner.qualityID", "B"))
    for (_e, x, y), (kind, q) in zip(entities, body.iter_unpack(p.gather(inner, size))):
        out.append((False, m._name(kind), m._of_list("Quality", q), x, y))
    plan = at["EntityGhost.insertPlan"] + at["InsertPlan.data"]
    size = at["sizeof InsertItem"]
    items = []
    for a, b in struct.iter_unpack("<QQ", p.gather([e + plan for e, _x, _y in entities], 16)):
        if b < a or (b - a) % size or b - a > 10000 * size:
            raise Unreadable(f"no insert plan at {a:#x}")
        items += range(a, b, size)
    if not items:
        return out
    # so many into an equipment grid, and so many at each place of an inventory
    second = at["InsertItem.second"]
    grid = second + at["ItemInventoryPositions.gridCount"]
    keys = [k & 0xFFFFFF for k, in struct.iter_unpack("<I", p.gather(items, 4))]
    grids = struct.unpack(f"<{len(items)}I", p.gather([i + grid for i in items], 4))
    spots = second + at["ItemInventoryPositions.inventoryPositions"]
    size, whose, stacks = at["sizeof ItemStackLocationWithCount"], [], []
    for key, n, (a, b) in zip(keys, grids, struct.iter_unpack("<QQ", p.gather(
            [i + spots for i in items], 16))):
        if b < a or (b - a) % size or b - a > 10000 * size:
            raise Unreadable(f"no insert plan at {a:#x}")
        asked[key] += n
        each = range(a + at["ItemStackLocationWithCount.count"], b, size)
        stacks += each
        whose += [key] * len(each)
    for key, n in zip(whose, struct.unpack(f"<{len(stacks)}I", p.gather(stacks, 4))
                      if stacks else ()):
        asked[key] += n
    return out


def _force_at(m, table: int) -> int:
    """Where an entity of the class of a virtual table keeps its force, 0 where it has none. The
    mark on a tile that is to be taken up keeps its own."""
    kinds = m.class_of(table)
    kind = next((k for k in ("EntityWithOwner", "DeconstructibleTileProxy") if k in kinds), None)
    return m.at[f"{kind}.forceID"] if kind else 0


def _marked(m, fid: int, down, up) -> tuple:
    """``Waiting.others`` and ``Waiting.into``. An entity is among them for as long as it is
    marked, whatever list or robot still names it."""
    p, at = m.p, m.at
    head, size = m.form(("table", "Q"), ("Entity.prototype", "Q"), ("Entity.position", "ii"),
                        ("Entity.usageBitMask", "H"))
    others, into = [], []
    for these, mark in (down, "TO_BE_DECONSTRUCTED"), (up, "TO_BE_UPGRADED"):
        bit = at[f"EntityUsageBitMask.{mark}"]
        rows = [(e, row, _force_at(m, row[0])) for e, row in zip(these, head.iter_unpack(
            p.gather(these, size) if these else b"")) if row[4] & bit]
        rows = [r for r in rows if r[2]]                    # a tree has no force
        whose = p.gather([e + to for e, _r, to in rows], 1) if rows else b""
        rows = [r[:2] for r, f in zip(rows, whose) if f == fid]
        others += [(m._name(kind), x, y) for _e, (_table, kind, x, y, _use) in rows]
        if these is up and rows:
            into += [(m._of_list("Entity", to), m._of_list("Quality", q)) for to, q in
                     struct.iter_unpack("<HB", p.gather(
                         [e + at["EntityWithHealth.upgradeTargetID"] for e, _r in rows], 3))]
    return others, into


# -- what a sample makes of it ---------------------------------------------------------------------

def ghosts(w: Waiting) -> dict:
    """{name: count} of the ghosts, an entity's and a tile's alike."""
    return dict(Counter([g[1] for g in w.ghosts]))


def owed(w: Waiting, placed: dict, wanted: dict) -> dict:
    """{item: count} claimed of what the networks hold (K34): the first item that places each ghost
    and each upgrade, what the ghosts want put in them, and ``wanted``, the item requests."""
    out = Counter(w.asked)
    out.update(wanted)
    lots = Counter([g[:3] for g in w.ghosts])
    lots.update([(False, name, quality) for name, quality in w.into])
    for (tile, name, quality), n in lots.items():
        items = placed.get((tile, name))
        if items:
            item, each = items[0]
            out[item if quality == "normal" else f"{item}:{quality}"] += each * n
    return dict(out)


def alerts(w: Waiting, placed: dict, stock: dict) -> dict:
    """The alerts of what waits (K25): ``no-material``, ``no-robots`` and ``out-of-reach``."""
    out = {"no-material": {}, "no-robots": {}, "out-of-reach": {}}
    for (tile, name), n in Counter([g[:2] for g in w.ghosts]).items():
        if not any(stock.get(i, 0) >= each for i, each in placed.get((tile, name), ())):
            out["no-material"][name] = out["no-material"].get(name, 0) + n
    near: dict = {}                     # a chunk -> the boxes that reach into it
    for name, x, y in [(g[1], g[3], g[4]) for g in w.ghosts] + w.others:
        key = x >> 13, y >> 13
        boxes = near.get(key)
        if boxes is None:
            left, top = key[0] << 13, key[1] << 13
            boxes = near[key] = sorted(((free, b) for free, area in w.areas for b in area
                                        if b[0] < left + 8192 and b[2] >= left
                                        and b[1] < top + 8192 and b[3] >= top), reverse=True)
        kind = "out-of-reach"
        for free, (x0, y0, x1, y1) in boxes:        # the ones with a robot free come first
            if x0 <= x <= x1 and y0 <= y <= y1:
                kind = "" if free else "no-robots"
                break
        if kind:
            out[kind][name] = out[kind].get(name, 0) + 1
    return out


def unarmed(m, game) -> dict:
    """The alert ``no-ammo``: {name: count} of the force's ammo turrets on the surface with none."""
    p, at = m.p, m.at
    k = p.u32(m.surface(game.surface) + at["Surface.index"])
    turrets = [t for e in p.tree(m.force(game.force) + at["ForceData.turrets"])
               if p.u32(e) == k for t in p.pointers(e + 8) if t]
    out: dict = {}
    size, count = at["sizeof ItemStack"], at["ItemStack.count"]
    for t in turrets:
        if "AmmoTurret" not in m.class_of(p.u64(t)):
            continue
        a, n = p.u64(t + at["AmmoTurret.inventory"] + at["Inventory.data"]), \
            p.u16(t + at["AmmoTurret.inventory"] + at["Inventory.dataSize"])
        if not any(p.u32(a + i * size + count) for i in range(n)):
            name = m._name(p.u64(t + at["Entity.prototype"]))
            out[name] = out.get(name, 0) + 1
    return out


def labs(m, game) -> dict:
    """The alert ``no-research``: {name: count} of the force's labs on the surface while no research
    is queued."""
    p, at = m.p, m.at
    r = p.u64(m.force(game.force) + at["ForceData.researchManager"])
    if p.u64(r + at["ResearchManager.technologyInResearch"]) or p.deque(
            r + at["ResearchManager.researchQueue"] + at["ResearchQueue.queue"], 2):
        return {}
    s = m.surface(game.surface)
    return dict(Counter([m._name(p.u64(e + at["Entity.prototype"])) for e in (
        p.u64(n) for n in p.tree(r + at["ResearchManager.labs"]))
        if p.u64(e + at["Entity.surface"]) == s]))
