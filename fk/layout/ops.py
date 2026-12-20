"""Whole-layout operations: place into, turn, select, merge (G17, G18, G26, B4, Q2).

Each returns a new ``Layout`` and changes neither argument (B19).
"""
from __future__ import annotations

import re

from ..geom import Node, Piece, Transform
from ..report import Misuse
from .record import Layout, Entity, InstRec, WireRec, owner_kind, key_owner
from .text import split_end, sort_wires, natural_key

__all__ = ["place_into", "place_routes", "turned", "select", "merge"]

#: the attributes that name nets (a lane pair ``a|b`` names two)
_NET_ATTRS = ("net", "host")
_NAMES = re.compile(r"[^|+]+")


def _need_node(layout, what):
    if layout.node is None:
        raise Misuse(f"{what}: the layout has no coordinate system (build it with a node)")
    return layout.node


def _moved(piece: Piece, src: Node, dst: Node, t: Transform) -> Piece:
    """An entity record seen as ``dst``'s: its cell turns and moves, its direction adds (G18)."""
    d = piece.dir(src)
    x, y = t.cell(*piece.xy(src))
    return Piece(x, y, d if d is None and not t.rot else t.dir(d), dst)


def _area_moved(area, src: Node, dst: Node, t: Transform):
    """A layout's own area (``Layout.area``) seen as ``dst``'s, as ``_moved`` moves a record."""
    if area is None:
        return None
    return area.in_(src)._apply(t, dst)


def _named(prefix):
    """A function that puts ``prefix/`` before a path."""
    if not prefix:
        return lambda p: p
    return lambda p: f"{prefix}/{p}"


def _rekey(key, name):
    """An entity key with every path in its owner put under ``name`` (a function of a path)."""
    owner = key_owner(key)
    if not owner:
        return key
    local = key[len(owner) + 1:]
    kind = owner_kind(owner)
    if kind == "net":
        new = "~" + _NAMES.sub(lambda m: name(m.group()), owner[1:])
    elif kind == "wire":
        new = "=" + name(owner[1:])
    elif kind == "cover":
        new = owner
    else:
        new = name(owner)
    return f"{new}/{local}"


def _rename_end(end, rename):
    key, port = split_end(end)
    return rename(key) + (f".{port}" if port else "")


def _add_all(into: Layout, entities, insts, nets, covers, wires, what, area=None) -> Layout:
    ents = dict(into.entities)
    for k, e in entities.items():
        if k in ents:
            raise Misuse(f"{what}: the key {k} is in both layouts")
        ents[k] = e
    ins = dict(into.insts)
    for p, r in insts.items():
        if p in ins:
            raise Misuse(f"{what}: the instance {p} is in both layouts")
        ins[p] = r
    return into._replace(
        entities=ents, insts=ins,
        area=area if getattr(into, "area", None) is None else into.area,
        nets=tuple(sorted(set(into.nets) | set(nets), key=natural_key)),
        covers=tuple(sorted(set(into.covers) | set(covers), key=natural_key)),
        wires=sort_wires(tuple(into.wires) + tuple(wires)))


def _group_namer(design, prefix):
    """(name of a net, key of a route piece) functions for a layout placed under ``prefix`` into
    ``design`` (B9, pass 44): a net of the placed layout is ``prefix/net`` in the design, and its
    route pieces are named by the group the design's router reads that net in (its joined net,
    J7), so they stand as that net's own pieces. A key is ``~<groups>/<prefix>.<old owner>.<n>``
    (dots for slashes), unique however many copies and nets one group holds."""
    from ..router.standing import net_names_of
    groups = net_names_of(design)
    put = _named(prefix)

    def name(n):
        p = put(n)
        return groups.get(p, p)

    def key(k):
        owner = key_owner(k)
        if owner_kind(owner) != "net":
            return _rekey(k, put)
        local = k[len(owner) + 1:]
        new = "~" + _NAMES.sub(lambda m: name(m.group()), owner[1:])
        tag = re.sub(r"[/|+]", ".", f"{prefix}.{owner[1:]}" if prefix else owner[1:])
        return f"{new}/{tag}.{local}"
    return name, key


def place_into(into, layout, x: int, y: int, rot: int = 0, prefix: str = "", design=None):
    """``layout`` placed into ``into`` at ``@(x, y, rot r)`` (G17): the layout's cell (0, 0) on
    cell (x, y), the layout turned about it. Each entity record's cell turns and moves and its
    direction adds (G18); an instance's origin moves the same way and its turn adds. With a
    ``prefix`` (the placed layout's own instance path in ``into``) every path of it is put
    under the prefix: instances, nets, keys, wire nets and the nets an entity names; covers keep
    their names and join. A key or an instance both layouts have is ``Misuse``.

    The new records are computed from ``Transform(x, y, rot)``, the transform of a child node
    placed at ``@(x, y, rot r)`` in ``into.node``, so no node is added to ``into``'s tree.

    ``design`` (B9, pass 44: a layout routed for a module alone, placed at a copy of it): the
    design ``into`` is of. The route pieces are then named by the nets the design's router reads
    for that copy's parts (their joined nets, J7), lane pairs' pieces by both, so the router
    reads them as those nets' standing routes; any turn (G26)."""
    # TEST: B9 G26 tests/test_router_p44_hierarchy.py pieces placed with design= at each turn are
    #       named by the outer design's groups and kept by the router
    dst, src = _need_node(into, "place_into"), _need_node(layout, "place_into")
    t = Transform(x, y, rot)
    name = _named(prefix)
    rekey = (lambda k: _rekey(k, name))
    if design is not None:
        name, rekey = _group_namer(design, prefix)
    ents = {}
    for k, e in layout.entities.items():
        nk = rekey(k)
        attrs = e.attrs
        if prefix or design is not None:
            attrs = tuple((a, _NAMES.sub(lambda m: name(m.group()), v) if a in _NET_ATTRS else v)
                          for a, v in attrs)
        ents[nk] = Entity(nk, e.name, _moved(e.piece, src, dst, t), attrs)
    insts = {}
    for p, r in layout.insts.items():
        ix, iy = t.cell(r.x, r.y)
        insts[name(p)] = InstRec(name(p), r.kind, ix, iy, (r.rot + t.rot) % 4, r.area)
    wires = [WireRec(name(w.net) if w.colour != "copper" else w.net, w.colour,
                     _rename_end(w.a, lambda k: _rekey(k, name)),
                     _rename_end(w.b, lambda k: _rekey(k, name))) for w in layout.wires]
    # the placed layout's own area becomes the result's only where ``into`` states none and the
    # place_into puts it under no instance path (stand_in): under a prefix it is an instance's, whose
    # area is its inst record (I1)
    area = None if prefix else _area_moved(getattr(layout, "area", None), src, dst, t)
    return _add_all(into, ents, insts, [name(n) for n in layout.nets], layout.covers, wires,
                    "place_into", area)


def place_routes(into, layout, design, path: str):
    """The route pieces of ``layout`` (a module routed alone, ``fk.api.route_module``, in the
    module's own frame) placed into ``into`` at the copy ``path`` of ``design``: at that
    instance's origin and turn (G17, G18, G26), named by the nets the design's router reads for
    that copy's parts (``place_into``'s ``design=``). Only route pieces come across: the copy's own
    entities are the design's already. A path that names no instance is ``Misuse``."""
    # TEST: B9 tests/test_router_p44_hierarchy.py the placed pieces of every copy are the ones
    #       the top-level route keeps
    inst = design.instances.get(path)
    if inst is None:
        raise Misuse(f"place_routes: {path!r} names no instance of the design")
    routes = layout._replace(
        entities={k: e for k, e in layout.entities.items() if owner_kind(key_owner(k)) == "net"},
        insts={}, wires=(), covers=(), area=None,
        nets=tuple(n for n in layout.nets))
    t = design.root.find(f"{design.root.name}/{path}").to_world() \
        if design.root is not None else inst.at
    return place_into(into, routes, t.x, t.y, t.rot, prefix=path, design=design)


def stand_in(design, layout):
    """``layout`` standing in ``design``'s own coordinate system, so a step that takes both
    (judge, checks, covers, standing_layout) can read it. A layout read from a file stands in a
    node of its own; its cells are the design's (the file's origin is the design's origin), so
    its records move over unchanged. A layout already in the design's hierarchy, or one with no
    node, is returned as it is."""
    root = getattr(design, "root", design)
    node = getattr(layout, "node", None)
    if node is None or root is None or node.root is root.root:
        return layout
    from .record import Layout
    return place_into(Layout(name=layout.name, node=root), layout, 0, 0)


def turned(layout, rot: int):
    """A layout turned ``rot`` quarter turns clockwise about its origin (G26), in a node of its
    own. Entities' cells turn and their directions add; an instance's origin turns and its turn
    adds (its area stays in its own cells); nets, covers and wires are as they were."""
    src = _need_node(layout, "turned")
    t = Transform(0, 0, rot)
    node = Node(layout.name or "layout")
    ents = {k: Entity(k, e.name, _moved(e.piece, src, node, t), e.attrs)
            for k, e in layout.entities.items()}
    insts = {}
    for p, r in layout.insts.items():
        ix, iy = t.cell(r.x, r.y)
        insts[p] = InstRec(p, r.kind, ix, iy, (r.rot + t.rot) % 4, r.area)
    return layout._replace(node=node, entities=ents, insts=insts,
                           area=_area_moved(getattr(layout, "area", None), src, node, t))


def _inside(path, paths):
    return any(path == p or path.startswith(p + "/") for p in paths)


def select(layout, design, paths, *, covers=(), nets=None, anchors=()):
    """The layout holding only the instances a script names by path (B4, M3, K15): the entities
    of those instances and of the instances below them, explicit entity keys in anchors, the routes of the nets whose every
    connection is inside them (or exactly the nets ``nets`` names), the covers named, the wires
    both of whose ends are kept, and the ``inst`` rows of the instances kept. A path that names
    no instance, a net the design and the layout lack, or a cover the layout lacks is
    ``Misuse``."""
    anchors = frozenset(anchors)
    unknown = anchors.difference(layout.entities)
    if unknown:
        raise Misuse(f"select: unknown anchor {min(unknown)!r}")
    paths = tuple(paths)
    for p in paths:
        if p not in design.instances:
            raise Misuse(f"select: {p!r} names no instance of the design")
    covers = tuple(covers)
    for c in covers:
        if c not in layout.covers:
            raise Misuse(f"select: {c!r} is no cover of the layout")
    known = set(layout.nets) | set(design.nets)
    if nets is None:
        chosen = set()
        for n in design.nets.values():
            owners = [(design.ports[c.port].instance if c.port in design.ports
                       else c.port.rpartition(".")[0]) for c in n.connections]
            if owners and all(o and _inside(o, paths) for o in owners):
                chosen.add(n.path)
    else:
        chosen = set(nets)
        for n in chosen:
            if n not in known:
                raise Misuse(f"select: {n!r} is no net of the design or the layout")

    def wanted(key):
        owner = key_owner(key)
        kind = owner_kind(owner) if owner else "instance"
        if kind == "instance":
            return _inside(owner, paths)
        if kind == "cover":
            return owner[1:] in covers
        if kind == "net":
            names = [p for p in _NAMES.findall(owner[1:])]
            return bool(names) and all(p in chosen for p in names)
        return None                              # a wire's pole: decided after the wires

    # Keep the anchor's owner declaration, without pulling in its other entities.
    owners = {key_owner(k) for k in anchors}
    anchor_nets = {n for o in owners if owner_kind(o) == "net" for n in _NAMES.findall(o[1:])}
    ents = {k: e for k, e in layout.entities.items() if wanted(k) is True or k in anchors}
    wires = tuple(w for w in layout.wires
                  if split_end(w.a)[0] in ents and split_end(w.b)[0] in ents)
    kept_nets = {w.net for w in wires}
    for k, e in layout.entities.items():
        if wanted(k) is None and key_owner(k)[1:] in kept_nets:
            ents[k] = e
    wires = tuple(w for w in layout.wires
                  if split_end(w.a)[0] in ents and split_end(w.b)[0] in ents)
    return layout._replace(
        entities=ents, insts={p: r for p, r in layout.insts.items() if _inside(p, paths) or p in owners},
        nets=tuple(n for n in layout.nets if n in chosen or n in anchor_nets),
        covers=tuple(c for c in layout.covers if c in covers or "+" + c in owners), wires=wires)


def merge(base, other):
    """``other``'s rows added to ``base`` (Q2: a cover added to a factory's layout). ``other``'s
    entities are read in ``base``'s system (a layout of another system must be placed instead).
    A key or an instance both have is ``Misuse``."""
    dst = _need_node(base, "merge")
    ents = {}
    for k, e in other.entities.items():
        if e.piece.node is not dst:
            try:
                piece = e.piece.in_(dst)
            except ValueError:
                src = e.piece.node
                # a step's result read back from the store holds its own copy of the node: the
                # same system when it is a root of the same name
                if getattr(src, "parent", None) is None and getattr(dst, "parent", None) is None \
                        and src.path == dst.path:
                    q = e.piece
                    ents[k] = Entity(k, e.name, type(q)(q._x, q._y, q._d, dst), e.attrs)
                    continue
                raise Misuse(f"merge: {k} is in {e.piece.node.path}, not {dst.path}: "
                             "place it with place_into instead") from None
        else:
            piece = e.piece
        ents[k] = Entity(k, e.name, piece, e.attrs)
    return _add_all(base, ents, other.insts, other.nets, other.covers, other.wires, "merge")


# TEST: B3 judge, checks, covers and standing_layout accept a layout read from a file (stand_in)
# TEST: G17 place_into puts the layout's cell (0, 0) on (x, y) and turns it about that cell
# TEST: G18 placing turns every entity record's cell and adds to its direction
# TEST: G26 turned(compile(d), r) == compile(d at rot r) for r in 1, 2, 3
# TEST: B4 a script writes any number of layouts from one routed design
# TEST: Q2 a cover merged into a factory's layout is the union of their rows
