"""What stands: owners, seeds, hold and unroute, and what becomes of each standing route
(S1-S7, H2, H4, U1).

The committed layout, with the routes that stand in it, is an input of the route step (U1, S2).
Before the router searches, this module sorts every net into one of:

- **skip**: the script left it alone (S6);
- **discard**: ``unroute`` was said; its toolkit pieces are removed, the player's stay (S3, S4);
- **held**: ``hold``; the whole route is the player's and is completed only when it does not
  connect (S5);
- **keep**: the toolkit's route, judged against the net as it is now, still satisfies it (S2);
- **carried**: no route of the toolkit's stands and the layout carries the net as it stands (the
  player's pieces, the seeds, or nothing at all where its ports kiss): nothing is placed (S2);
- **grow**: it no longer satisfies the net, or the net gained a connection (N6): the route is
  completed around what stands, or placed again when that fails (S2);
- **seeded**: the player's pieces stand and the toolkit completes the route around them (S4);
- **fresh**: nothing stands.

The toolkit never moves, changes or removes a player's piece (S3). A patched piece is seeded
(S7). A seeded piece on a shared belt is fixed for both nets (H4). A change to a host sends its
riders through this sort again (H2).

**Groups.** The router places one route for the connections that meet at ports, whatever modules
they cross (J7). ``groups`` makes those wholes for one unit's worth of nets: the nets written in
one unit (a module the script chose to route as one, M15, or the top level), joined where they
share a port; a port two nets of the group meet at is a place on a belt, not an end; a port a
net of another unit meets is an end of both. A group is named by the joined net's path (the
judge's name for it, J7) or, when the joined net is cut by a unit's boundary, by the path of
its first net. The route's owner is ``~<group name>``.
"""
from __future__ import annotations

import dataclasses

import fnmatch
from dataclasses import dataclass

from ..design.model import CELL, DRIVER, EDGE
from ..layout.record import (Entity, Layout, PLAYER, key_owner, net_owner, owner_kind)

__all__ = ["Plan", "Group", "plan", "direct_plan", "groups", "unit_of", "net_names_of",
           "standing_layout", "apply_seeds", "discard", "hold_route", "unhold_route",
           "seed_pieces", "SKIP", "DISCARD", "HELD", "KEEP", "GROW", "SEEDED", "FRESH",
           "CARRIED"]

#: the plan's reason for a net the player's own entities join short of its ask: the router adds
#: what it can, and where it can add nothing the player's pieces stand as the route (S3)
PLAYER_SHORT = "the player's own entities join the net short of its ask (S3)"

SKIP, DISCARD, HELD, KEEP, GROW, SEEDED, FRESH = ("skip", "discard", "held", "keep", "grow",
                                                  "seeded", "fresh")
#: S2: a net with no route of the toolkit's that the layout carries as it stands: nothing is placed
CARRIED = "carried"
#: the route record's words for it
CARRIED_WHY = ("carried as it stands, nothing placed: every driver reaches a consumer and the "
               "judge finds the net complete")


@dataclass(frozen=True)
class Plan:
    """What the router is to do with each net, and the layout it starts from."""
    layout: object                  # the standing layout with seeds placed and discards removed
    nets: tuple                     # ((net path, one of the words above, reason), ...)

    def word(self, net: str) -> str | None:
        for n, w, _why in self.nets:
            if n == net:
                return w
        return None

    def of(self, *words) -> tuple:
        return tuple(n for n, w, _why in self.nets if w in words)


@dataclass(frozen=True)
class Group:
    """The nets of one unit joined at their ports (see the module docstring).

    ``parts`` are the paths of the nets joined into it; ``conns`` its ends, each a
    ``fk.judge.flat.FlatConn`` (a port resolved to cells or an edge in the layout's system, with
    its figure from the ask table)."""
    name: str
    unit: str
    parts: tuple
    conns: tuple
    reach: str | None = None
    hold: bool = False
    fluid: bool = False
    limited: bool = False
    scope: str = ""                 # the shallowest scope among its parts
    total: float = 0.0
    supply: float | None = None
    need: float | None = None
    sushi: bool = False             # N7: one mixed belt, its rates not worked out (N10)
    kissed: tuple = ()              # the ports of its ends that kiss (G14, J7), left out of conns


# -- units and groups -----------------------------------------------------------------------------

def unit_of(scope: str, units) -> str:
    """The unit a net written in ``scope`` is routed in: the deepest of ``units`` that holds the
    scope; "" (the top level) when none does (M15)."""
    best = ""
    for u in units:
        if u and (scope == u or scope.startswith(u + "/")) and len(u) > len(best):
            best = u
    return best


def net_names_of(design, units=()) -> dict:
    """{net path: the name of the group it is in}. The same names ``groups`` gives."""
    out = {}
    for g in groups(design, None, None, units):
        for p in g.parts:
            out[p] = g.name
    return out


def groups(design, layout, table, units=()) -> tuple:
    """Every group of the design, by name (see the module docstring). ``layout`` and ``table``
    resolve the ends (cells, edges, figures); None for either gives groups with no ends worked
    out, which is enough for naming."""
    from ..judge import flat as fl
    node = layout.node if layout is not None and layout.node is not None else design.root
    units = tuple(units or ())
    nets = [design.nets[p] for p in sorted(design.nets)]
    unit = {n.path: unit_of(n.scope, units) for n in nets}
    parent = {n.path: n.path for n in nets}

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    seen: dict = {}
    for n in nets:
        for c in n.connections:
            port = design.ports.get(c.port)
            if port is not None and port.kind == CELL:
                continue                    # nets meet at a cell port as two ends (N1, M17)
            for o in seen.setdefault(c.port, []):
                if unit[o] == unit[n.path]:
                    parent[find(o)] = find(n.path)
            seen[c.port].append(n.path)
    members: dict = {}
    for n in nets:
        members.setdefault(find(n.path), []).append(n)
    # names: the joined net's path where the joined net is whole in one group, else the first
    # net's path (the shallowest unit's group keeps the joined name)
    wanted: dict = {}
    for root, ms in members.items():
        j = ms[0].joined or ms[0].path
        wanted.setdefault(j, []).append((min(unit[m.path].count("/") + (1 if unit[m.path] else 0)
                                             for m in ms), root))
    names: dict = {}
    for j, rows in wanted.items():
        rows.sort()
        for k, (_depth, root) in enumerate(rows):
            names[root] = j if k == 0 else members[root][0].path
    out = []
    for root in sorted(members, key=lambda r: names[r]):
        ms = members[root]
        name = names[root]
        meets = fl.meeting_ports(design, ms)
        conns, shared = [], {}
        for m in ms:
            for c in m.connections:
                if c.port in meets:
                    continue                         # a place on a belt, not an end
                fc = _conn(design, table, node, name, m, c, fl)
                k = shared.get(c.port)
                if k is not None:
                    # one end of two nets of the group (a port two of them name in one role
                    # from one side, J7): one connection, its figures summed
                    was = conns[k]
                    conns[k] = dataclasses.replace(
                        was, items=tuple(dict.fromkeys(tuple(was.items) + tuple(fc.items))),
                        figure=was.figure + fc.figure)
                    continue
                shared[c.port] = len(conns)
                conns.append(fc)
        # J7 G14: a driver and a consumer kissing on one edge are a place on a belt (as the
        # judge's flat design reads them)
        kiss = fl.kissing(conns)
        kissed = tuple(sorted(conns[k].port for k in kiss))
        if kiss:
            conns = [c for k, c in enumerate(conns) if k not in kiss]
        total, sup, nee = sizes(table, ms, conns)
        out.append(Group(
            name=name, unit=unit[ms[0].path], parts=tuple(sorted(m.path for m in ms)),
            conns=tuple(conns), reach=next((m.reach for m in ms if m.reach), None),
            hold=any(m.hold for m in ms), fluid=any(m.fluid for m in ms),
            limited=any(m.limited for m in ms),
            scope=min((m.scope for m in ms), key=lambda s: (s.count("/"), s)),
            total=total, supply=sup, need=nee, sushi=any(m.sushi for m in ms), kissed=kissed))
    return tuple(out)


def sizes(table, ms, conns) -> tuple:
    """(total, supply, need) of a group of nets ``ms`` with ends ``conns`` (A3, A5, P1): the
    largest of the nets' own asks (series parts of one joined net each carry the whole), or the
    ends' consumer figures where the table asks none of them. A part cut from a group
    (``ends._split``) is sized by its own nets the same way, never by the whole group's."""
    # TEST: A5 a 12/s tap leg cut from a 45/s bus is sized 12/s (tests/test_router_p40_bus_parts.py)
    asks = [table.net(m.path) for m in ms] if table is not None else []
    asks = [a for a in asks if a is not None]
    total = max((float(a.total) for a in asks), default=sum(
        c.figure for c in conns if c.role != DRIVER and not c.intermittent))
    sup = None if not asks or any(a.supply is None for a in asks) \
        else max(a.supply for a in asks)
    nee = None if not asks or any(a.need is None for a in asks) \
        else max(a.need for a in asks)
    return total, sup, nee


def _conn(design, table, node, name, m, c, fl):
    """One connection resolved as the judge's flat design resolves it (J7)."""
    port = design.ports.get(c.port)
    row = table.of(m.path, c.port) if table is not None else None
    if row is None and table is not None and name != m.path:
        row = table.of(name, c.port)
    cells, edge = (), None
    if port is not None and port.kind in (EDGE, CELL):
        v = design.resolved(c.port)
        if v is not None:
            v = v.in_(node)
            if port.kind == EDGE:
                edge = v.at(node)
            else:
                cells = tuple(sorted(v.cells(node)))
    items = fl._flat_items(c.items or (row.items if row else ()) or (port.items if port else ()))
    return fl.FlatConn(
        net=name, port=c.port, role=c.role, items=items, cells=cells, edge=edge,
        lane=fl.lane_of(port.lane) if port else None, way=port.way if port else None,
        figure=float(row.figure) if row is not None else float(c.rate or 0.0),
        intermittent=bool(c.intermittent or (row is not None and row.intermittent)),
        machine=port.machine if port else None, fluid=bool(m.fluid or (port.fluid if port else False)),
        inner=bool(port is not None and port.instance == m.scope),
        part=m.path, source=row.source if row is not None else "",
        module=port.instance if port is not None else "")


# -- the layout a route step starts from ----------------------------------------------------------

def standing_layout(design, committed=None):
    """The layout a route step starts from (S2, U1): the design's own entities as they are now,
    with the routes that stand in the committed layout (a ``Layout``, a ``.fkp`` path, or None
    for nothing standing). A route piece of a net the design no longer has is left out; a
    player's entity is taken from the design, never from the committed file (S3). A joined net is
    called by the first of its nets' names, so a net added to it can rename it: what stands is
    called by the name the group has now, where both names are nets of one module."""
    base = design.layout
    if committed is None:
        return base
    if isinstance(committed, str):
        import os
        if not os.path.exists(committed):               # the first compile: nothing stands yet
            return base
        from ..layout import text
        committed = text.load(committed)
    valid = set(design.nets) | {n.joined for n in design.nets.values() if n.joined}
    names = net_names_of(design)
    valid |= set(names)
    node = base.node
    # (nets of two modules may be two units' groups with a name each, U3: those are left)
    names = {n: g for n, g in names.items()
             if g in design.nets and design.nets[g].scope == design.nets[n].scope}
    add, taken = [], set(base.entities) | set(committed.entities)
    for k, e in sorted(committed.entities.items()):
        if owner_kind(e.owner) != "net" or k in base.entities:
            continue
        if not all(n in valid for n in _owner_nets(e.owner)):
            continue
        # a committed file is in the design's own system by its numbers (L2): it is read into
        # a root of its own, so the numbers are carried across, not transformed
        own = e.piece.node
        piece = e.piece if own is node else node.piece(*e.piece.xy(own), e.piece.dir(own))
        key, attrs = _named_now(k, e, names)
        if key != k:
            n, free = 1, key
            while free in taken:            # two groups that stood apart and are one now
                n += 1
                free = f"{key}m{n}"
            taken.add(free)
            key = free
        add.append(Entity(key, e.name, piece, attrs))
    if not add:
        return base
    nets = tuple(sorted(set(base.nets) | {n for e in add for n in _owner_nets(e.owner)}))
    return base.with_entities(add=add)._replace(nets=nets)


def _named_now(key, e, names) -> tuple:
    """(key, attributes) of a standing route piece with its nets called as ``names`` has them."""
    def now(text):
        return "|".join("+".join(names.get(n, n) for n in lane.split("+"))
                        for lane in text.split("|"))
    owner, _, rest = key.rpartition("/")
    fresh = "~" + now(owner[1:])
    if fresh == owner:
        return key, e.attrs
    return f"{fresh}/{rest}", tuple(sorted(
        (k, now(v) if k in ("net", "host") and isinstance(v, str) else v) for k, v in e.attrs))


def _owner_nets(owner: str) -> list:
    return [x for x in owner[1:].replace("+", "|").split("|") if x]


def apply_seeds(layout, design, catalog=None, names=None):
    """The layout with every seed of the design standing as the player's piece (S4), and the
    findings: a seed that collides with an entity is design-bound (J3, "a seed in the way").
    ``names`` maps a net path to its group's name (``net_names_of``); without it the joined
    net's path."""
    from ..report import Finding, DESIGN_BOUND
    if names is None:
        names = {p: (n.joined or p) for p, n in design.nets.items()}
    add, found, gone = [], [], set()
    taken = {}
    if catalog is not None:
        for e in layout.entities.values():
            for c in layout.cells(catalog, e):
                taken.setdefault(c, e)
    count: dict = {}
    for s in design.seeds:
        # a piece two nets share (``a|b``, H4) is seeded under both groups' names
        net = "|".join(names.get(x, x) for x in s.net.split("|"))
        owner = net_owner(net)
        mine_nets = net.split("|")
        piece = s.piece if s.piece.node is layout.node else s.piece.in_(layout.node)
        attrs = dict(s.attrs)
        attrs.update(net=net, own=PLAYER, seed="1")
        probe = Entity("", s.name, piece, ())
        xy, d = layout.xy(probe), layout.dir(probe)
        route = {e.key: e for n in mine_nets for e in layout.route_of(n)}
        dup = [e for e in route.values()
               if e.name == s.name and layout.xy(e) == xy and layout.dir(e) == d
               and e.attr("seed")]
        if dup:
            continue
        k = count.get(net, 0)
        key = f"{owner}/s{k}"
        while key in layout.entities:
            k += 1
            key = f"{owner}/s{k}"
        count[net] = k + 1
        e = layout.entity(key, s.name, xy[0], xy[1], d, attrs)
        # S7 S3: a seed where a piece the toolkit placed for the same net stands takes that piece
        # over (seeding a standing piece seeds it); the toolkit's piece goes, the seed stands
        # TEST: S4 S7 tests/test_router_p39_already_routed.py seeding every standing piece of a
        #       route leaves one piece on each cell, the player's
        mine = layout.cells(catalog, e) if catalog is not None else [xy]
        for t in route.values():
            if t.owned_by == PLAYER or t.owner != owner or t.key in gone:
                continue
            cells = layout.cells(catalog, t) if catalog is not None else [layout.xy(t)]
            if set(cells) & set(mine):
                gone.add(t.key)
                for c in cells:
                    if taken.get(c) is t:
                        del taken[c]
        if catalog is not None:
            for c in layout.cells(catalog, e):
                other = taken.get(c)
                if other is not None and other.owner != owner:
                    found.append(Finding(
                        "seed-in-the-way", net,
                        f"the seed {s.name} at {c[0]},{c[1]} stands where {other.key} stands",
                        s.line or None, step="route", cls=DESIGN_BOUND,
                        advice="move the seed or the entity"))
                taken[c] = e
        add.append(e)
    nets = tuple(sorted(set(layout.nets) | {n for e in add for n in e.owner[1:].split("|")}))
    return layout.with_entities(add=add, remove=sorted(gone))._replace(nets=nets), tuple(found)


def discard(layout, net: str):
    """The layout without the toolkit's pieces of a net (S4 unroute). The player's stay (S3)."""
    return layout.with_entities(remove=[e.key for e in layout.route_of(net)
                                        if e.owned_by != "player"])


def hold_route(layout, net: str):
    """The layout with a net's whole current route marked the player's (S5)."""
    return layout.with_entities(add=[e.with_attrs(own="player") for e in layout.route_of(net)])


def unhold_route(layout, net: str):
    """The layout with a net's route given back to the toolkit (S5). Seeds stay the player's."""
    return layout.with_entities(add=[e.with_attrs(own=None) for e in layout.route_of(net)
                                     if not e.attr("seed")])


def seed_pieces(layout, keys):
    """The layout with the pieces ``keys`` names made seeds (S7: patching a piece the toolkit
    placed seeds that piece)."""
    return layout.with_entities(add=[layout.entities[k].with_attrs(own="player", seed="1")
                                     for k in keys])


# -- the sort -------------------------------------------------------------------------------------

def _matches(name: str, parts, patterns) -> bool:
    return any(fnmatch.fnmatchcase(n, p) for p in patterns for n in (name, *parts))


def _satisfied(judged, net: str):
    """Does the judge say the standing route of ``net`` connects, leaks nothing and meets the
    net's asks (S2)? None when the judge has nothing on it."""
    for jn in getattr(judged, "nets", ()):
        if jn.net == net:
            return bool(jn.routed and jn.connected and not jn.leaks and jn.met)
    return None


def direct_plan(design, layout, table, options, units=(), catalog=None, unit=None,
                judge_for=None) -> Plan:
    """The plan of a ``route()`` call given none: applies seeds, honors ``skip``/``only``/
    ``unroute``/``hold`` and kissing ends. A net none of whose standing pieces is the toolkit's
    (nothing of its own stands, or only the player's seeds) is read as it stands by the same test
    ``plan`` makes (``_as_it_stands``: carried, held, the S3 short-player rule), ``judge_for``
    giving the judge's call on the layout with the seeds placed; every other net is routed directly,
    its toolkit pieces discarded (``SEEDED`` when player/seed pieces stand on it, else
    ``FRESH``). Reuse of the toolkit's standing routes (``KEEP``/``GROW``) is the make script's
    to ask for via ``plan_routes`` (S2)."""
    # TEST: S2 tests/test_router_p65_carried_unplanned.py a net a Literal belt carries is carried
    #       without a plan, nothing placed; a net whose toolkit route stands is placed fresh
    every = groups(design, layout, table, units)
    names = {p: g.name for g in every for p in g.parts}
    gs = [g for g in every if unit is None or g.unit == unit]
    lay, _found = apply_seeds(layout, design, catalog, names)
    judge_net = judge_for(lay) if judge_for is not None else None
    cache = {}
    unrouted = set(design.unroute)
    out = {}
    for g in gs:
        n = g.name
        if _matches(n, g.parts, options.skip):
            out[n] = (SKIP, "left alone by the script (S6)")
            continue
        if options.only is not None and not _matches(n, g.parts, options.only):
            out[n] = (SKIP, "not asked for in this call")
            continue
        if unrouted & set(g.parts) or n in unrouted:
            lay = discard(lay, n)
            has_player = bool(lay.route_of(n))
            out[n] = (SEEDED if has_player else FRESH, "unroute: the toolkit's pieces discarded (S4)")
            continue
        if g.kissed and not g.conns:
            out[n] = (CARRIED, CARRIED_WHY.replace(
                "every driver reaches a consumer and the judge finds the net complete",
                "its ends kiss, each driver handing its items across the edge its consumer "
                "takes them from") + " (S2, G14)")
            continue
        route = lay.route_of(n)
        player = [e for e in route if e.owned_by == PLAYER]
        mine = [e for e in route if e.owned_by != PLAYER]
        if g.hold:
            if mine:
                lay = hold_route(lay, n)
            route = lay.route_of(n)
            out[n] = (HELD, "held (S5)") if route else \
                _as_it_stands(g, n, route, judge_net, cache)
            continue
        if judge_net is not None and not mine and (not route or _all_seeds(route)):
            # S2 S3 S4: only the player's pieces stand for it: read as they stand
            out[n] = _as_it_stands(g, n, route, judge_net, cache)
            continue
        if mine:
            lay = discard(lay, n)
        out[n] = (SEEDED, "seeded by player pieces (S4)") if player else (FRESH, "")
    return Plan(lay, tuple((g.name, *out[g.name]) for g in gs))


def _as_it_stands(g, n, route, judge_net, cache) -> tuple:
    """(word, reason) for a net none of whose standing pieces ``route`` is the toolkit's (none
    at all, or the player's seeds alone; for a held net, none at all), read by the judge on the
    layout as it stands (S2, S3, S4, S5): ``plan`` and ``direct_plan`` share it."""
    if g.hold:
        # the player's own entities may already carry it: then hold places nothing (S5)
        # TEST: S5 a held net the player's entities already join gets no route piece
        if _judge_connects(judge_net, n, cache):
            return (HELD, "held: the player's own entities carry the net (S5)")
        return (FRESH, "hold with nothing standing: placed, then the player's")
    if route:
        # S4 S2: the seeds alone, read as they stand
        # TEST: S4 tests/test_router_p39_already_routed.py every piece of a net seeded:
        #       carried, nothing placed, never refused on width
        if _carried(judge_net, n, cache):
            return (CARRIED, CARRIED_WHY.replace("stands,", "stands by the player's seeds,")
                    + " (S2, S4)")
        return (SEEDED, "the player's pieces stand; the route is completed around them (S4)")
    # S2 S3: a net the player's own entities (a Literal's inserters and belts) carry, or nothing
    # at all (its ports kiss, G14), is carried as it stands: nothing is placed
    # TEST: S3 N1 a net the player's own inserter carries at its ask gets no route piece
    if g.kissed and not g.conns:
        # J7 G14: every end kisses another (a group cut at a unit's boundary too, which the
        # judge, reading the whole net, has no row for): the crossing carries it
        return (CARRIED, CARRIED_WHY.replace(
            "every driver reaches a consumer and the judge finds the net complete",
            "its ends kiss, each driver handing its items across the edge its consumer "
            "takes them from") + " (S2, G14)")
    if _carried(judge_net, n, cache):
        return (CARRIED, CARRIED_WHY + " (S2)")
    if _judge_connects(judge_net, n, cache):
        return (FRESH, PLAYER_SHORT)
    return (FRESH, "nothing stands")


def plan(design, layout, table, options, judge_net, units=(), catalog=None, unit=None,
         judge_for=None) -> Plan:
    """Sort every net of the design (see the module docstring). ``judge_net`` is the judge's
    call for one net, ``judge_net(name) -> Judged``: a standing route is kept only when the judge
    says it connects, leaks nothing and meets the net's current asks (S2). ``judge_for``, where
    given, makes that call for a layout (``judge_for(layout) -> judge_net``) and is used in its
    place on the layout the plan sorts: the standing layout with the seeds placed, so a net the
    player's seeds or held pieces carry is read as they carry it (S4, S5). ``unit`` limits the
    sort to the nets written in that unit (the others are not in the plan). None, or a judge that
    cannot answer (``NotImplementedError``), sends every standing route to be grown: the router
    judges what it grows as it judges what it places.

    **Carried as it stands** (S2): before anything is placed for a net with no route of the
    toolkit's standing, the judge reads it on that layout: first by the loosest reach (every
    driver reaches some consumer and every consumer is reached by some driver: each input lane
    joined to an output lane), then as it grades the net (its own reach, no leak, its asks met).
    Where both hold the net is ``CARRIED``: nothing is placed for it, its route record says so,
    and it is never searched (so never failed for want of a way, nor refused on width). The
    player's pieces, the seeds or nothing at all (ports that kiss, G14) may carry it."""
    # TEST: S2 a route that no longer satisfies its net is grown or placed again
    # TEST: S3 no call of the toolkit moves, changes or removes an entity with own=player
    # TEST: S5 a held route is completed only when it does not connect
    # TEST: S6 a skipped net's pieces are the same before and after
    # TEST: S7 a patched toolkit piece is a seed on the next compile
    # TEST: H2 a change to a host sends its riders to be judged again
    # TEST: H4 a seeded piece on a shared belt is fixed for both nets
    # TEST: U1 the plan depends on the standing layout only through its content
    every = groups(design, layout, table, units)
    names = {p: g.name for g in every for p in g.parts}
    gs = [g for g in every if unit is None or g.unit == unit]
    lay, _found = apply_seeds(layout, design, catalog, names)
    if judge_for is not None:
        judge_net = judge_for(lay)
    unrouted = set(design.unroute)
    out, judged_cache = {}, {}
    off = set(options.keep_off) | set(options.obstacles.blocked)
    if off and catalog is None:
        from ..facts.catalog import Catalog
        catalog = Catalog.load()
    for g in gs:
        n = g.name
        if _matches(n, g.parts, options.skip):
            out[n] = (SKIP, "left alone by the script (S6)")
            continue
        if options.only is not None and not _matches(n, g.parts, options.only):
            out[n] = (SKIP, "not asked for in this call")
            continue
        if unrouted & set(g.parts) or n in unrouted:
            lay = discard(lay, n)
            has_player = bool(lay.route_of(n))
            out[n] = (SEEDED if has_player else FRESH, "unroute: the toolkit's pieces discarded (S4)")
            continue
        route = lay.route_of(n)
        player = [e for e in route if e.owned_by == PLAYER]
        mine = [e for e in route if e.owned_by != PLAYER]
        if g.hold:
            if mine:
                lay = hold_route(lay, n)
            route = lay.route_of(n)
            if not route:
                out[n] = _as_it_stands(g, n, route, judge_net, judged_cache)
                continue
            # S5 S2: the held route read as it stands, the player's seeds with it
            # TEST: S5 tests/test_router_p39_already_routed.py a held route the seeds join to new
            #       drivers, complete as it stands, is held with nothing placed
            ok = _judge(judge_net, n, judged_cache)
            out[n] = (HELD, f"held (S5): {CARRIED_WHY}") if ok else \
                (SEEDED, "held route does not connect (S5)")
            continue
        if not route or (player and not mine and _all_seeds(player)):
            # S2 S3 S4: nothing of its own stands, or only the player's seeds: read as it stands
            out[n] = _as_it_stands(g, n, route, judge_net, judged_cache)
            continue
        if off and any(set(lay.cells(catalog, e)) & off for e in mine):
            # Z5: a cell now kept off: the toolkit's pieces are not kept, the net is routed anew
            # (patched, the standing legs outside a module it is cut at stayed where they were)
            lay = discard(lay, n)
            out[n] = (SEEDED if player else FRESH,
                      "a piece of its standing route was on a kept-off cell: routed anew (Z5)")
            continue
        ok = _judge(judge_net, n, judged_cache)
        if ok:
            out[n] = (KEEP, "the standing route still satisfies the net (S2)")
        else:
            out[n] = (GROW, "the standing route no longer satisfies the net (S2)"
                      if ok is False else "the standing route is not judged: grown (S2)")
    # H2: a rider whose pieces stand on a host that is placed again is sorted again (whether its
    # pieces still stand is the router's placement question, ``again._riders_kept``)
    for g in gs:
        w, _why = out[g.name]
        if w not in (KEEP, HELD, CARRIED):
            continue
        for e in lay.route_of(g.name):
            host = e.attr("host")
            if host and out.get(host, (KEEP,))[0] not in (KEEP, HELD, SKIP, CARRIED):
                out[g.name] = (GROW, f"its pieces stand on {host}'s, which is placed again (H2)")
                break
    # U1 F1 (pass 43): a piece two nets share (a lane pair's belt, ``a|b``) is both nets'. Where
    # one of them is placed again and the other would be kept, the kept one is grown with it from
    # what stands (the two go to the search as one pair job, each patched with its pieces), so
    # placing the one again never takes away the other's pieces
    # TEST: U1 tests/test_router_p43_pair_recompile.py a warm recompile that places one lane of a pair
    #       again keeps the other lane's pieces and routes it
    import re
    again = {n for n, (w, _y) in out.items() if w in (GROW, FRESH, SEEDED)}
    for _round in range(len(gs)):
        moved = False
        for g in gs:
            w, _why = out[g.name]
            if w not in (KEEP, CARRIED):
                continue
            for e in lay.route_of(g.name):
                if e.owned_by == PLAYER:
                    continue
                other = next((m for m in re.split(r"[|+]", str(e.attr("net") or ""))
                              if m and m != g.name and m in again), None)
                if other is not None:
                    out[g.name] = (GROW, f"its pieces on the belt it shares with {other}, which is "
                                         "placed again, are grown with it (U1)")
                    again.add(g.name)
                    moved = True
                    break
        if not moved:
            break
    return Plan(layout=lay, nets=tuple((g.name, *out[g.name]) for g in gs))


def _carried(judge_net, net, cache):
    """Is ``net`` carried as it stands (S2, the module's ``plan``)? Joined at the loosest reach
    (every driver reaches some consumer, every consumer is reached by some driver), then met as
    the judge grades it. Where the judge's call has no such reading (``judge_net.carried``), its
    met reading alone."""
    carried = getattr(judge_net, "carried", None)
    if carried is None:
        return _judge(judge_net, net, cache)
    k = ("carried", net)
    if k not in cache:
        try:
            loose, met = carried(net)
        except NotImplementedError:
            loose, met = None, None
        cache[k] = None if loose is None else bool(loose and met)
        if loose:
            cache[("met", net)] = met
    return cache[k]


def _all_seeds(pieces) -> bool:
    return all(e.attr("seed") for e in pieces)


def _judged(judge_net, net, cache):
    """The judge's row for ``net`` (cached), or None."""
    if judge_net is None:
        return None
    if net not in cache:
        try:
            j = judge_net(net)
            cache[net] = next((jn for jn in getattr(j, "nets", ()) if jn.net == net), None)
        except NotImplementedError:
            cache[net] = None
    return cache[net]


def _judge_connects(judge_net, net, cache):
    """Does the judge say ``net`` connects with nothing leaking, whatever its asks (S5)?"""
    jn = _judged(judge_net, net, cache)
    return None if jn is None else bool(jn.routed and jn.connected and not jn.leaks)


def _judge(judge_net, net, cache):
    """Does the judge say ``net`` connects, leaks nothing and meets its asks (S2)? Where the
    judge's call carries a cheap reading of that alone (``judge_net.met``: the judge's
    ``net_met``, which stops at "not met" without the per-end solves), it is asked instead of the
    whole reading; a whole reading already made answers it."""
    met = getattr(judge_net, "met", None)
    if met is not None and net not in cache:
        k = ("met", net)
        if k not in cache:
            try:
                cache[k] = met(net)
            except NotImplementedError:
                cache[k] = None
        return cache[k]
    jn = _judged(judge_net, net, cache)
    return None if jn is None else bool(jn.routed and jn.connected and not jn.leaks and jn.met)
