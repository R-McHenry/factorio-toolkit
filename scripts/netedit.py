"""Net edits on paper (the prototype's ``split-to-chest``, ``net-to-chests``, ``chests-to-net``,
``insert`` and ``merge``), as calls over a ``Design``. Uses only ``fk.api`` (B18): ``add_instance``,
``add_net``, ``add_connection``, ``alter`` and the library's ``Chest``, ``Buffer`` and ``Merge``.

Each function returns a new design and leaves the one given as it was (B19). What it adds is the
player's (B12, S1): the next ``route`` places the changed nets and keeps what stands (S2). The
prototype edited the ``.fk`` text and stripped the changed nets' routes from the ``.fkp``; here
the design is edited between steps, so a script keeps the edit by running it on every compile.

    from scripts.netedit import insert, split_to_chest, net_to_chests, chests_to_net, merge_nets
    d = elaborate("factory.fk")
    d = insert(d, "plates", "buf", "Buffer", at=(20, 5))          # a buffer in the middle
    d = split_to_chest(d, "gears", "spare", at=(3, 9))           # one more consumer: a chest
    d = net_to_chests(d, "ore", provider=("p", (4, 2)), requester=("q", (30, 2)))
    d = chests_to_net(d, "p", "q")                               # and back to a belt
    d = merge_nets(d, "west", "east", "both", at=(12, 7))        # two nets into one belt

How a net is cut: ``alter``-ing its connections down to the part that keeps its name and adding
the rest as a new net with ``add_net``, which works the joined nets out again over the whole
design (J7). A whole net or instance goes with the api's ``remove_net`` and ``remove_instance``
(card 0035), so an undo (``chests_to_net``, ``undo_insert``, ``undo_split_to_chest``) leaves
nothing behind. By the owner's decision (card 0035) the rest stay script helpers here:
``rename_net`` (add the new net, remove the old), taking one connection away (``alter`` the
net's connections), a chest port's items (``_carrying``), a ``set`` line (``patch(layout,
set=)`` on the layout), a turned design (``scripts.checks.turn_source``) and a module routed with
changed ports (``scripts.alone``). ``EDIT_LEFT`` names what an edit leaves for the player to
finish (a requester chest's request).
"""
from __future__ import annotations

import os
import sys

if __package__ in (None, ""):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fk.api import (Misuse, add_connection, add_instance, add_net, alter, remove_instance,
                    remove_net)

#: what an edit leaves for the player to finish: (what, path) rows appended by the functions
#: below, for the script to report; an undo takes its rows away. A list for the process.
EDIT_LEFT: list = []


# -- reading a net ------------------------------------------------------------------------------

def _net(design, net):
    if net not in design.nets:
        raise Misuse(f"no net {net!r} in the design",
                     advice="nets: " + ", ".join(sorted(design.nets)[:20]))
    return design.nets[net]


def drivers(design, net) -> tuple:
    """The driver connections of ``net``."""
    return tuple(c for c in _net(design, net).connections if c.role == "driver")


def consumers(design, net) -> tuple:
    """The consumer connections of ``net``."""
    return tuple(c for c in _net(design, net).connections if c.role == "consumer")


def _path(parent, name):
    return f"{parent}/{name}" if parent else name


def _items(design, net) -> tuple:
    """The items a net carries, from its connections."""
    seen = []
    for c in _net(design, net).connections:
        for i in c.items:
            if i not in seen:
                seen.append(i)
    return tuple(seen)


def _rebuild(design, net, keep, add=()):
    """``net`` with only the connections ``keep`` (Connection values it has) and then the ports
    ``add`` ((port, role, rate, intermittent), ...) added; joins worked out again (J7)."""
    design = alter(design, net, connections=tuple(keep))
    for port, role, rate, inter in add:
        design = add_connection(design, net, port, role, rate=rate, intermittent=inter)
    return design


def _add_net(design, name, conns, scope=""):
    """A new net of the given Connection values, their rates and intermittency kept."""
    first = [c for c in conns]
    d = add_net(design, name, (), (), scope=scope)
    path = _path(scope, name)
    for c in first:
        d = add_connection(d, path, c.port, c.role, rate=c.rate, intermittent=c.intermittent)
    return d


def _carrying(design, ports, items):
    """``design`` with each port of ``ports`` that names no item given ``items`` (one lane).
    A library ``Chest`` writes no items on its ports: in source the net it stands on says what
    it holds, but ``add_connection`` takes a connection's items from its port (see the gaps)."""
    for p in ports:
        if not any(design.ports[p].items):
            design = alter(design, p, items=(tuple(items),))
    return design


def _free_name(design, base, table="nets"):
    have = getattr(design, table)
    if base not in have:
        return base
    k = 2
    while f"{base}{k}" in have:
        k += 1
    return f"{base}{k}"


# -- split_to_chest (the prototype's split-to-chest) -------------------------------------------

def split_to_chest(design, net, name, at, *, role="consumer", entity="iron-chest", rate=None,
                   parent=""):
    """A chest added to ``net`` as one more end: a consumer (``fill``) by default, or a driver
    (``take``) with ``role="driver"``. ``at`` is (x, y) in ``parent``'s cells; ``entity`` the
    chest (``passive-provider-chest`` to hand the items to robots, ``requester-chest`` to take
    them from robots: its request is a ``set`` line, see the gaps). The net keeps every other
    end and its route; the next route grows it to the chest (N6, S2)."""
    # TEST: B12 N6 the net has one more connection, at the chest, and keeps its others
    _net(design, net)
    d = add_instance(design, name, "Chest", {"entity": entity}, at=at, parent=parent)
    port = _path(parent, name) + (".fill" if role == "consumer" else ".take")
    d = _carrying(d, [port], _items(design, net))
    return add_connection(d, net, port, role, rate=rate)


# -- insert: a module in the middle of a net ----------------------------------------------------

def insert(design, net, name, kind, at, *, params=None, inp=None, out=None, consumers_of=None,
           parent="", source=None, rest=None):
    """Module ``kind`` put in the middle of ``net``: the net's drivers feed its ``inp`` port and
    its ``out`` port drives the net's consumers (all of them, or those whose port paths are in
    ``consumers_of``; the others stay on the drivers' side). ``net`` keeps its name on the
    drivers' side; the consumers' side is a new net ``rest`` (default ``<net>_<name>``).
    ``inp``/``out`` default to the library's names: ``fill``/``take`` for ``Chest`` and
    ``Buffer``, ``left``/``out`` for ``Merge``, ``in``/``out`` otherwise. A ``Buffer`` cuts the
    flow (M34): what goes in is a sink, what comes out a supply. ``params``, ``parent`` and
    ``source`` are ``add_instance``'s."""
    # TEST: B12 J7 after insert the drivers' side and the consumers' side are two nets, each
    #       with the module's port as an end; with a Chest they are not joined (the chest cuts)
    if inp is None or out is None:
        dflt = {"Chest": ("fill", "take"), "Buffer": ("fill", "take"),
                "Merge": ("left", "out")}.get(kind, ("in", "out"))
        inp, out = inp or dflt[0], out or dflt[1]
    n = _net(design, net)
    moved = [c for c in n.connections if c.role == "consumer"
             and (consumers_of is None or c.port in consumers_of)]
    if not moved:
        raise Misuse(f"insert: {net} has no consumer to put {name} before")
    kept = [c for c in n.connections if c not in moved]
    d = add_instance(design, name, kind, params, at=at, parent=parent, source=source)
    inst = _path(parent, name)
    d = _carrying(d, [f"{inst}.{inp}", f"{inst}.{out}"], _items(design, net))
    d = _rebuild(d, net, kept, [(f"{inst}.{inp}", "consumer", None, False)])
    rest = rest or _free_name(d, f"{net}_{name}")
    d = add_net(d, rest, (f"{inst}.{out}",), (), scope=n.scope)
    rest_path = _path(n.scope, rest)
    for c in moved:
        d = add_connection(d, rest_path, c.port, c.role, rate=c.rate, intermittent=c.intermittent)
    return d


# -- net_to_chests and chests_to_net (robots carry between two chests) --------------------------

def net_to_chests(design, net, provider, requester, *, provider_entity="passive-provider-chest",
                  requester_entity="requester-chest", parent="", rest=None):
    """``net`` cut into a hand-off through two chests: its drivers fill a provider chest, a
    requester chest drives its consumers (robots carry between them, a logistic network the
    robot cover places, Q3). ``provider`` and ``requester`` are (name, (x, y)) in ``parent``'s
    cells. ``net`` keeps its name on the drivers' side; the consumers' side is ``rest``
    (default ``<net>_req``). The requester's request is a ``set`` line the api cannot write
    yet (see the gaps): the chest stands with none."""
    # TEST: B12 the drivers' net ends at the provider chest and the consumers' net starts at the
    #       requester chest; nothing else of the design changes
    (pn, pat), (rn, rat) = provider, requester
    n = _net(design, net)
    d = add_instance(design, pn, "Chest", {"entity": provider_entity}, at=pat, parent=parent)
    d = add_instance(d, rn, "Chest", {"entity": requester_entity}, at=rat, parent=parent)
    p, r = _path(parent, pn), _path(parent, rn)
    d = _carrying(d, [f"{p}.fill", f"{p}.take", f"{r}.fill", f"{r}.take"],
                  _items(design, net))
    moved = [c for c in n.connections if c.role == "consumer"]
    d = _rebuild(d, net, [c for c in n.connections if c.role == "driver"],
                 [(f"{p}.fill", "consumer", None, False)])
    rest = rest or _free_name(d, f"{net}_req")
    d = add_net(d, rest, (f"{r}.take",), (), scope=n.scope)
    for c in moved:
        d = add_connection(d, _path(n.scope, rest), c.port, c.role, rate=c.rate,
                           intermittent=c.intermittent)
    EDIT_LEFT.append(("request not set", f"{r}: requester-chest request for "
                      + ", ".join(_items(design, net))))
    return d


def _chest_net(design, chest, port):
    """The one net a chest's port is a connection of."""
    got = [n for n in design.nets.values() if any(c.port == f"{chest}.{port}" for c in n.connections)]
    if len(got) != 1:
        raise Misuse(f"{chest}.{port} is a connection of {len(got)} nets; "
                     "chests_to_net wants exactly one")
    return got[0]


def chests_to_net(design, provider, requester, *, name=None):
    """The reverse of ``net_to_chests``: the net that fills chest ``provider`` and the net chest
    ``requester`` drives become one net, the first's drivers to the second's consumers, placed as
    a route on the next compile. Like the prototype it refuses when either net has other ends on
    the chest's side ("split it first"). The joined net keeps the provider's net's name, or is
    renamed ``name``; the requester's net and both chests are removed (``remove_net``,
    ``remove_instance``)."""
    # TEST: B12 J7 after chests_to_net one net runs from the provider net's drivers to the
    #       requester net's consumers, and neither chest nor the requester's net stands
    a = _chest_net(design, provider, "fill")
    b = _chest_net(design, requester, "take")
    if a.path == b.path:
        raise Misuse("chests_to_net: the two chests are on one net already")
    if [c for c in a.connections if c.role == "consumer" and c.port != f"{provider}.fill"]:
        raise Misuse(f"chests_to_net: {a.path} has other consumers than {provider}: split it first")
    if [c for c in b.connections if c.role == "driver" and c.port != f"{requester}.take"]:
        raise Misuse(f"chests_to_net: {b.path} has other drivers than {requester}: split it first")
    keep = [c for c in a.connections if c.port != f"{provider}.fill"]
    add = [(c.port, c.role, c.rate, c.intermittent) for c in b.connections
           if c.port != f"{requester}.take"]
    d = remove_net(design, b.path)
    d = _rebuild(d, a.path, keep, add)
    d = remove_instance(remove_instance(d, provider), requester)
    _forget(provider, requester)
    if name and name != a.path:
        d = rename_net(d, a.path, name)
    return d


def _forget(*paths):
    """``EDIT_LEFT`` without the rows about ``paths`` (an undo took them away)."""
    EDIT_LEFT[:] = [(w, p) for w, p in EDIT_LEFT
                    if not any(p == x or p.startswith(x + ":") for x in paths)]


def rename_net(design, net, name):
    """``net`` under the name ``name`` (same scope), its connections and fields kept: a script
    helper by the owner's decision (card 0035): the new net added, the old removed."""
    n = _net(design, net)
    d = add_net(design, name, (), (), reach=n.reach, scope=n.scope)
    new = _path(n.scope, name)
    d = alter(d, new, connections=n.connections, hold=n.hold, limited=n.limited, limit=n.limit,
              sushi=n.sushi, data=n.data)
    return remove_net(d, net)                    # works the joined nets out again (J7)


def undo_insert(design, net, name, *, parent="", rest=None):
    """The reverse of ``insert``: module ``name`` removed and the consumers of the net it drove
    (``rest``, default ``<net>_<name>``) put back on ``net``; that net removed."""
    # TEST: B12 undo_insert(insert(d, ...)) has d's nets, connections and instances
    inst = _path(parent, name)
    n = _net(design, net)
    rest = _path(n.scope, rest or f"{net}_{name}")
    back = [c for c in _net(design, rest).connections
            if c.role == "consumer" and not c.port.startswith(inst + ".")]
    d = remove_instance(design, inst)
    d = remove_net(d, rest)
    for c in back:
        d = add_connection(d, net, c.port, c.role, rate=c.rate, intermittent=c.intermittent)
    _forget(inst)
    return d


def undo_split_to_chest(design, name, *, parent=""):
    """The reverse of ``split_to_chest``: the chest removed, and with it its connection."""
    inst = _path(parent, name)
    _forget(inst)
    return remove_instance(design, inst)


# -- merge_nets: two nets into one belt through the library's Merge -----------------------------

def merge_nets(design, a, b, name, at, *, item=None, rot=0, parent=""):
    """Nets ``a`` and ``b`` merged into one belt through the library's lane ``Merge`` (two
    one-lane inputs onto one belt, ``merge.fk``): ``a``'s drivers feed its ``left`` lane, ``b``'s
    its ``right`` lane, and its ``out`` drives every consumer of both, a new net ``name``.
    ``a`` and ``b`` keep their names, each now ending at the merge. ``at`` and ``rot`` place the
    merge (``rot`` 1 runs south, 3 north); ``item`` defaults to the one item both carry."""
    # TEST: B12 J7 the two nets and the new one are one joined net through the merge; each
    #       input keeps its own asks (A5)
    ia, ib = _items(design, a), _items(design, b)
    if item is None:
        both = [i for i in ia if i in ib]
        if len(both) != 1:
            raise Misuse(f"merge_nets: {a} carries {ia}, {b} {ib}: name the item",
                         advice="merge_nets(..., item=NAME)")
        item = both[0]
    na, nb = _net(design, a), _net(design, b)
    mg = _free_name(design, f"merge_{name}", "instances")
    d = add_instance(design, mg, "Merge", {"item": item}, at=(at[0], at[1], rot), parent=parent)
    m = _path(parent, mg)
    outs = [c for c in na.connections + nb.connections if c.role == "consumer"]
    d = _rebuild(d, a, [c for c in na.connections if c.role == "driver"],
                 [(f"{m}.left", "consumer", None, False)])
    d = _rebuild(d, b, [c for c in nb.connections if c.role == "driver"],
                 [(f"{m}.right", "consumer", None, False)])
    d = add_net(d, name, (f"{m}.out",), (), scope=parent)
    for c in outs:
        d = add_connection(d, _path(parent, name), c.port, c.role, rate=c.rate,
                           intermittent=c.intermittent)
    return d


def split_net(design, net, ports, name):
    """The connections of ``net`` whose port paths are in ``ports`` moved to a new net ``name``
    (in the same scope). Both halves keep their rates. A helper for the edits above and for a
    script that wants two nets where the source wrote one."""
    n = _net(design, net)
    moved = [c for c in n.connections if c.port in set(ports)]
    if not moved:
        raise Misuse(f"split_net: none of {ports} is a connection of {net}")
    d = alter(design, net, connections=tuple(c for c in n.connections if c not in moved))
    return _add_net(d, name, moved, scope=n.scope)


# -- the example: a corpus hourglass, edited each way and routed --------------------------------

def _routed(label, d, options):
    from fk.api import asks, judge, route
    t = asks(d)
    r = route(d, d.layout, t, options=options)
    j = judge(d, r.layout, t, routed=r, options=options)
    v = j.verdict
    print(f"{label}: {len(d.nets)} nets, {len(r.layout.entities)} entities, "
          f"{'complete' if v.complete else 'not complete'} (unrouted {v.unrouted}, "
          f"leaking {v.leaking}, design-bound {v.design_bound})")
    return j


def _example():
    from fk.api import elaborate, force
    from scripts._common import EXPRESS, corpus
    force("none")
    d0 = elaborate(corpus("hourglass-8to8"))   # 8 chests of plates -> 8 chests, one net
    _routed("as written", d0, EXPRESS)
    # insert a buffer in the middle: the sources fill it, it feeds the boxes
    _routed("insert Buffer", insert(d0, "plates", "buf", "Buffer", at=(18, 15)), EXPRESS)
    # one more consumer: a chest
    _routed("split_to_chest", split_to_chest(d0, "plates", "spare", at=(18, 4)), EXPRESS)
    # a robot hand-off in the middle, and back
    d1 = net_to_chests(d0, "plates", ("pp", (14, 15)), ("rq", (22, 15)))
    _routed("net_to_chests", d1, EXPRESS)
    d2 = chests_to_net(d1, "pp", "rq")
    _routed("chests_to_net", d2, EXPRESS)
    # the undos leave the design as written
    d4 = undo_insert(insert(d0, "plates", "buf", "Buffer", at=(18, 15)), "plates", "buf")
    d5 = undo_split_to_chest(split_to_chest(d0, "plates", "spare", at=(18, 4)), "spare")
    for label, d in (("chests_to_net", d2), ("undo_insert", d4), ("undo_split_to_chest", d5)):
        same = (sorted(d.instances) == sorted(d0.instances) and sorted(d.nets) == sorted(d0.nets)
                and {c.port for c in d.nets["plates"].connections}
                == {c.port for c in d0.nets["plates"].connections})
        print(f"{label}: {'the design as written' if same else 'NOT the design as written'}")
    print("renamed:", sorted(rename_net(d0, "plates", "iron").nets))
    # two nets (the plates split by source) merged onto one belt
    half = [f"p{k}.take" for k in range(4, 8)]
    d3 = split_net(d0, "plates", half, "plates_b")
    _routed("split_net", d3, EXPRESS)
    _routed("merge_nets", merge_nets(d3, "plates", "plates_b", "plates_all", at=(18, 15)),
            EXPRESS)
    print(f"EDIT_LEFT after the undos: {EDIT_LEFT}")


if __name__ == "__main__":
    _example()
