"""A script's own changes to a design (B12, N6, S4, S5, Y11).

Each call takes a design and returns a new one; the one it was given is unchanged (B19).
Anything a script changes is the player's (S1): a net it adds has ``owner="script"``.
"""
from __future__ import annotations

import dataclasses
from types import MappingProxyType

from ..report import Misuse
from . import model as M

__all__ = ["add_instance", "add_net", "add_connection", "alter", "seed", "unroute", "hold",
           "unhold", "not_flowing"]


def _with(design, **fields):
    for k, v in fields.items():
        if isinstance(v, dict):
            fields[k] = MappingProxyType(v)
    return dataclasses.replace(design, **fields)


def _net(design, net):
    if net not in design.nets:
        raise Misuse(f"no net {net!r} in the design", advice="nets: " + ", ".join(sorted(design.nets)))
    return design.nets[net]


def _conn(design, port, role, rate=None, intermittent=False):
    if port not in design.ports:
        raise Misuse(f"no port {port!r} in the design")
    p = design.ports[port]
    if p.kind not in (M.EDGE, M.CELL):
        raise Misuse(f"{port} is a {p.kind} port: a connection of a net is an edge or a cell port")
    return M.Connection(port, role, tuple(i for lane in p.items for i in lane), rate, intermittent)


def add_instance(design, name, kind, params=None, *, at, parent="", catalog=None):
    """A new instance in a design (B12)."""
    # STUB: elaborate one instance of a module (or a Literal) into a standing design: needs the
    # design's Source kept on it, and elaborate's module pass run at one path
    raise NotImplementedError


def add_net(design, name, drivers, consumers, *, reach=None, scope=""):
    """A new net (B12). ``drivers`` and ``consumers`` are port paths."""
    path = f"{scope}/{name}" if scope else name
    if path in design.nets:
        raise Misuse(f"a net {path!r} already stands", advice="add_connection adds to it")
    conns = tuple(_conn(design, p, M.DRIVER) for p in drivers) + \
        tuple(_conn(design, p, M.CONSUMER) for p in consumers)
    fluid = bool(conns) and all(design.ports[c.port].fluid for c in conns)
    nets = dict(design.nets)
    nets[path] = M.Net(path, scope, conns, reach, fluid=fluid, joined=path, owner="script")
    layout = dataclasses.replace(design.layout, nets=tuple(sorted(nets)))
    return _with(design, nets=nets, layout=layout)


def add_connection(design, net, port, role, *, rate=None, intermittent=False):
    """A driver or a consumer added to a net that already stands (N6). A bus is a net built this
    way: inputs and outputs added to a net that has them."""
    # TEST: N6 after adding a consumer, the net's standing route is grown (S2), not laid again
    n = _net(design, net)
    if any(c.port == port for c in n.connections):
        raise Misuse(f"{port} is already a connection of {net}")
    nets = dict(design.nets)
    nets[net] = dataclasses.replace(
        n, connections=n.connections + (_conn(design, port, role, rate, intermittent),))
    return _with(design, nets=nets)


def alter(design, path, **fields):
    """An instance, a port or a net with some fields replaced (B12)."""
    for table in ("nets", "ports", "instances"):
        cur = getattr(design, table)
        if path in cur:
            new = dict(cur)
            try:
                new[path] = dataclasses.replace(cur[path], **fields)
            except TypeError as err:
                raise Misuse(f"alter {path}: {err}") from None
            return _with(design, **{table: new})
    raise Misuse(f"alter: no net, port or instance {path!r}")


def seed(design, net, entities):
    """These pieces stand, and the toolkit completes the route around them (S4): the script call
    with the meaning of the ``seed`` line. ``entities`` are ``Entity`` values in the design's
    node, or entity lines."""
    _net(design, net)
    from ..layout.text import parse_entity_line
    new = []
    for e in entities:
        if isinstance(e, str):
            _, e = parse_entity_line(e, design.root)
        new.append(M.Seed(net, e.name, e.piece.in_(design.root), tuple(e.attrs)))
    return _with(design, seeds=design.seeds + tuple(new))


def unroute(design, net):
    """Discard the route (S4)."""
    _net(design, net)
    return design if net in design.unroute else _with(design, unroute=design.unroute + (net,))


def hold(design, net):
    """The net's whole current route becomes the player's (S5)."""
    return alter(design, net, hold=True) if _net(design, net) else design


def unhold(design, net):
    """Give a held route back to the toolkit (S5)."""
    return alter(design, net, hold=False) if _net(design, net) else design


def not_flowing(design, *, machines=(), nets=()):
    """Mark machines or nets as not flowing for a judgement (Y11): what a circuit switches off.
    Returns the set to hand to ``asks(design, not_flowing=...)``: net paths, and the paths of
    the ports that stand on the machines (entity keys, or instance paths for every machine
    inside). The ask table leaves them out."""
    out = set()
    for n in nets:
        _net(design, n)
        out.add(n)
    for m in machines:
        hit = [p.path for p in design.ports.values()
               if p.machine is not None and (p.machine == m or p.machine.startswith(m + "/"))]
        if not hit:
            raise Misuse(f"not_flowing: no port stands on a machine at {m!r}")
        out.update(hit)
    return frozenset(out)

# TEST: S4 seed and unroute mean the same in source and as a call
# TEST: B12 an altered design's changed things are the player's
