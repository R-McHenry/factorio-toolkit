"""The nets that stand, from a reading alone (X3, X6).

Which entities carry which items between which machines. A found net has the same form as a
declared one (``fk.design.Net`` with resolved connections: ``FoundNet`` mirrors it), with a
generated name. Entities the layout does not explain are in every view under their found nets;
they are not a separate kind of thing (X6).

Connectivity is the minimum a reading needs and is written here from the reading's own rows:
belts, underground belts and splitters join by facing, inserters and drills link what they pick
from to what they drop on, pipes join by their fluid-box connections. When ``fk.judge.carriers``
holds the carrier graph of the judge, ``_connectivity`` is the one function to swap for it.
"""
from __future__ import annotations

import dataclasses
from dataclasses import dataclass

from ..design.model import DRIVER, CONSUMER
from ..geom import cells as _cells
from ..layout.text import natural_key
from .reading import Reading

__all__ = ["FoundConnection", "FoundNet", "found_nets", "name_of", "net_from_row"]

_BELT_KINDS = ("transport-belt", "underground-belt", "splitter")
_PIPE_KINDS = ("pipe", "pipe-to-ground", "storage-tank")
_SKIP_KINDS = ("inserter", "mining-drill") + _BELT_KINDS + _PIPE_KINDS


@dataclass(frozen=True)
class FoundConnection:
    """Where a found net meets a machine: the machine's origin cell, name and key, its role and
    the items that pass."""
    cell: tuple
    name: str
    key: str
    role: str                       # DRIVER | CONSUMER
    items: tuple = ()


@dataclass(frozen=True)
class FoundNet:
    """The form of a declared ``fk.design.Net``, resolved against the reading."""
    path: str
    connections: tuple = ()         # (FoundConnection, ...)
    items: tuple = ()               # the items on it now, or the drivers' products
    carriers: tuple = ()            # the reading's keys of its belts, pipes and inserters
    fluid: bool = False
    scope: str = ""
    joined: str = ""
    owner: str = "found"

    def drivers(self):
        return tuple(c for c in self.connections if c.role == DRIVER)

    def consumers(self):
        return tuple(c for c in self.connections if c.role == CONSUMER)


def net_from_row(row: dict) -> FoundNet:
    """A saved net (``reading.dump``) back to a ``FoundNet``."""
    conns = tuple(FoundConnection(tuple(c["cell"]) if c["cell"] else (0, 0), c["name"], c["key"],
                                  c["role"], tuple(c["items"])) for c in row["connections"])
    return FoundNet(row["path"], conns, tuple(row["items"]), tuple(row["carriers"]),
                    bool(row.get("fluid")))


def _cell_of_key(text) -> tuple | None:
    """A cell from a cell, or a reading key ``?/<x>,<y>,<name>``."""
    if isinstance(text, (tuple, list)):
        return int(text[0]), int(text[1])
    try:
        x, y = str(text).split("/", 1)[-1].split(",")[:2]
        return int(x), int(y)
    except ValueError:
        return None


def name_of(carriers, items=()) -> str:
    """A found net's generated name: stable for the same carriers and items
    (``found-<item>-<x>,<y>`` from its first carrier in cell order; ``found-<x>,<y>`` with no
    item). ``carriers`` are cells or reading keys."""
    cs = sorted(c for c in (_cell_of_key(k) for k in carriers) if c is not None)
    where = f"{cs[0][0]},{cs[0][1]}" if cs else "0,0"
    item = sorted(items)[0] if items else ""
    return f"found-{item}-{where}" if item else f"found-{where}"


def _step(d):
    return _cells.side_step(_cells.side_of_dir((d or 0) % 16))


def _uf(keys):
    parent = {k: k for k in keys}

    def find(k):
        while parent[k] != k:
            parent[k] = parent[parent[k]]
            k = parent[k]
        return k
    return parent, find


def _recipe_items(catalog, recipe, which):
    if not recipe:
        return ()
    try:
        row = catalog.recipe(recipe.split("@")[0])
    except KeyError:
        return ()
    return tuple(sorted({x["name"] for x in row.get(which, ())}))


def _connectivity(layout, catalog, reading):
    """(group of carrier keys by component, the links) of a reading's layout:
    ``(comps, links)`` where ``comps`` is a list of (is_fluid, [keys]) and ``links`` a list of
    ``(src key, dst key, via key)`` between carriers and machines in pick-up to drop order, with
    fluid joins as ``(machine, pipe, 'fluid-out' | 'fluid-in')``."""
    ents = layout.entities
    kind = {k: catalog.kind(e.name) for k, e in ents.items()}
    pos = {k: tuple(layout.xy(e)) for k, e in ents.items()}
    dirs = {k: layout.dir(e) or 0 for k, e in ents.items()}
    at = {}
    for k, e in ents.items():
        for c in layout.cells(catalog, e):
            at.setdefault(c, k)
    belts = [k for k in ents if kind[k] in _BELT_KINDS]
    pipes = [k for k in ents if kind[k] in _PIPE_KINDS]
    parent, find = _uf(belts + pipes)

    def join(a, b):
        parent[find(a)] = find(b)

    # undergrounds: an entrance pairs with the nearest exit ahead of it
    pair = {}
    for k in belts:
        if kind[k] == "underground-belt" and ents[k].attr("ug") == "in":
            sx, sy = _step(dirs[k])
            reach = int(catalog.entity(ents[k].name).get("max_distance") or 5)
            x, y = pos[k]
            for n in range(1, reach + 1):
                o = at.get((x + sx * n, y + sy * n))
                if (o and kind[o] == "underground-belt" and ents[o].attr("ug") == "out"
                        and dirs[o] == dirs[k]):
                    pair[k] = o
                    join(k, o)
                    break
    for k in belts:
        if kind[k] == "underground-belt" and ents[k].attr("ug") == "in":
            continue                    # a tunnel's entrance feeds its exit only
        sx, sy = _step(dirs[k])
        for c in layout.cells(catalog, ents[k]):
            o = at.get((c[0] + sx, c[1] + sy))
            if o is None or o == k or kind[o] not in _BELT_KINDS:
                continue
            if dirs[o] == (dirs[k] + 8) % 16:
                continue                # head on
            join(k, o)
    # splitter halves are one carrier already (one entity); nothing more to join

    # pipes: a connection of one entity whose far side is a connection of another back at it
    def boxes(k):
        e = ents[k]
        try:
            return catalog.fluid_boxes(e.name, pos[k], dirs[k], recipe=e.attr("recipe"))
        except (KeyError, ValueError):
            return []

    fluid_conns = {k: [c for b in boxes(k) for c in b.conns] for k in ents
                   if catalog.has_fluid_boxes(ents[k].name)}
    fluid_links = []
    for k, conns in fluid_conns.items():
        for c in conns:
            if c.type == "normal" and c.target is not None:
                o = at.get(c.target)
                if o is None or o == k or o not in fluid_conns:
                    continue
                back = any(c2.tile == c.target and c2.target == c.tile for c2 in fluid_conns[o]
                           if c2.type == "normal")
                if not back:
                    continue
                if k in parent and o in parent:
                    join(k, o)
                elif k in parent:
                    fluid_links.append((o, k, c.flow))     # a machine at a pipe
            elif c.type == "underground" and k in parent:
                sx, sy = _cells.side_step(_cells.side_of_dir(c.dir))
                for n in range(1, int(c.reach or 10) + 1):
                    o = at.get((c.tile[0] + sx * n, c.tile[1] + sy * n))
                    if o and o in parent and kind[o] == "pipe-to-ground" and o != k:
                        if any(c2.type == "underground" and (c2.dir - c.dir) % 16 == 8
                               for c2 in fluid_conns.get(o, ())):
                            join(k, o)
                        break
    comps = {}
    for k in belts + pipes:
        comps.setdefault(find(k), []).append(k)
    out = [(kind[ks[0]] in _PIPE_KINDS, sorted(ks, key=natural_key)) for ks in comps.values()]
    out.sort(key=lambda c: natural_key(c[1][0]))

    links = []
    for k in ents:
        if kind[k] == "inserter":
            sp = _arms(ents[k], dirs[k], pos[k])
            if sp is None:
                continue
            p, d = at.get(sp[0]), at.get(sp[1])
            if p and d and p != d:
                links.append((p, d, k))
        elif kind[k] == "mining-drill":
            try:
                t = catalog.drop_cell(ents[k].name, pos[k], dirs[k])
            except (KeyError, ValueError):
                t = None
            d = at.get(t) if t else None
            if d and d != k:
                links.append((k, d, k))
    for m, pipe, flow in fluid_links:
        links.append((m, pipe, "fluid-out") if flow == "output" else (pipe, m, "fluid-in"))
    return out, links, find


def _arms(entity, d, cell):
    from ..facts import arms
    try:
        return arms.tiles(entity.name, d, dict(entity.attrs), cell)
    except (KeyError, ValueError, TypeError):
        return None


def _holds_items(reading, key) -> dict:
    s = reading.seen.get(key)
    out = {}
    if s is None:
        return out
    for label, item, n in s.holds:
        if label.startswith("lane") or label == "fluid":
            out[item] = out.get(item, 0) + n
    return out


def found_nets(reading, *, catalog=None):
    """The reading with its ``nets`` filled and each carrier's ``Seen.net`` set (a net the layout
    declared stays on a matched carrier, X4)."""
    if catalog is None:
        from ..facts.catalog import Catalog
        catalog = Catalog.load()
    layout = reading.layout
    comps, links, find = _connectivity(layout, catalog, reading)
    ents = layout.entities
    net_of = {}
    names, rows = [], []
    for fluid, keys in comps:
        items = {}
        for k in keys:
            for i, n in _holds_items(reading, k).items():
                items[i] = items.get(i, 0) + n
        rows.append([fluid, keys, items, []])
        for k in keys:
            net_of[k] = len(rows) - 1

    def connect(i, machine, role, via):
        rows[i][3].append((machine, role, via))
        if via in ents and via not in rows[i][1] and catalog.kind(ents[via].name) == "inserter":
            rows[i][1].append(via)      # an inserter is a route piece of the net it serves

    for src, dst, via in links:
        si, di = net_of.get(src), net_of.get(dst)
        if si is not None and di is not None:
            continue                    # a net fed through an inserter or splitter: two nets
        if si is not None:
            connect(si, dst, CONSUMER, via)
        elif di is not None:
            connect(di, src, DRIVER, via)
    nets = []
    taken = set()
    for fluid, keys, items, conns in rows:
        made = set()
        for m, role, _via in conns:
            if role == DRIVER:
                made |= set(_recipe_items(catalog, ents[m].attr("recipe"), "products"))
        shown = tuple(sorted(items, key=lambda i: (-items[i], i))) or tuple(sorted(made))
        base = name_of(keys, shown[:1])
        path, n = base, 1
        while path in taken:
            n += 1
            path = f"{base}#{n}"
        taken.add(path)
        seen_m, connections = set(), []
        for m, role, _via in sorted(conns, key=lambda c: (natural_key(c[0]), c[1])):
            if (m, role) in seen_m:
                continue
            seen_m.add((m, role))
            e = ents[m]
            its = _recipe_items(catalog, e.attr("recipe"),
                                "products" if role == DRIVER else "ingredients")
            connections.append(FoundConnection(tuple(layout.xy(e)), e.name, m, role, its))
        nets.append(FoundNet(path, tuple(connections), shown,
                             tuple(sorted(keys, key=natural_key)), fluid))
    seen = dict(reading.seen)
    for net, (fluid, keys, _i, _c) in zip(nets, rows):
        for k in keys:
            s = seen.get(k)
            if s is not None and s.net is None:
                seen[k] = dataclasses.replace(s, net=net.path)
    return dataclasses.replace(reading, nets=tuple(nets), seen=seen)

# TEST: X3 a found net has the fields of a declared net and a generated name
# TEST: X6 an entity the layout does not explain has its found net in every view
