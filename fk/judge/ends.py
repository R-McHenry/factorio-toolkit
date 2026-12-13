"""Every end, found and reported (E1).

An end is a cell that at least one inserter takes from into a machine, and that nothing else
leaves except inserters dropping into a sink. What feeds the cell does not matter: a belt, an
underground exit, or an inserter.

It is read on the lane graph: a carrier (a belt, an underground end, a splitter, a route's own
hold chest) with a ``pickup`` edge into an inserter whose every drop is into a machine. A machine
or a chest that is a connection is not an end, though an inserter takes from it. A cell an
inserter takes from into a machine that something else also leaves is a row with ``end`` false
and ``leaves`` saying what else leaves. A splitter's lane node stands for both halves: what
leaves either half leaves it.
"""
from __future__ import annotations

from dataclasses import dataclass

from ..report import Result
from . import lanes as lanesmod

__all__ = ["EndRow", "Ends", "find_ends", "sushi_ends"]


@dataclass(frozen=True)
class EndRow:
    cell: tuple                     # (x, y) in the layout's system: the cell the takers take from
    net: str                        # the first of ``nets``, or ""
    carrier: str                    # the key of the piece on the cell
    takers: tuple                   # the keys of the inserters that take from it
    machines: tuple                 # the keys of the machines they feed
    name: str = ""                  # the carrier's prototype
    lanes: tuple = ()               # the lanes whose items the takers can take (L, R)
    nets: tuple = ()                # the nets whose items arrive there, by the lane physics
    fed: tuple = ()                 # ((key, how), ...) what feeds it
    end: bool = True                # nothing else leaves it
    leaves: tuple = ()              # ((key, how), ...) what else leaves it


@dataclass(frozen=True)
class Ends(Result):
    rows: tuple = ()

    @property
    def ends(self):
        return tuple(r for r in self.rows if r.end)


def find_ends(carrier_graph, flat, lane_graph=None, catalog=None) -> Ends:
    """Every end of a layout."""
    # TEST: E1 a belt end, an underground exit and an inserter-fed cell are each found
    lg = lane_graph
    if lg is None:
        from ..facts.catalog import Catalog
        lg = lanesmod.build(carrier_graph, catalog or Catalog.load(), flat)
    g = carrier_graph
    canon = lg.canon
    # what each lane can carry: the nets its carrier names, moved along the lane graph, and the
    # nets of the connections that put items on
    seeds = []
    for nid, n in lg.nodes.items():
        if n.nets and n.kind in ("lane", "splitter", "inserter"):
            seeds += [(nid, canon.get(x, x)) for x in n.nets]
    if flat is not None:
        for fn in flat.nets:
            for c in fn.connections:
                if c.role == "driver" and not c.fluid:
                    seeds += [(nid, fn.net) for nid in lanesmod.nodes_of(lg, c)]
    have = lanesmod.contents(lg, seeds)
    by_key = {}
    for nid, n in lg.nodes.items():
        if n.kind in ("lane", "splitter", "hold"):
            by_key.setdefault(n.key, []).append(nid)
    rows = []
    for key, nids in by_key.items():
        takers, leaves = {}, []
        for nid in nids:
            for e in lg.out.get(nid, ()):
                dst = lg.nodes[e.dst]
                if e.via == "pickup" and dst.kind == "inserter":
                    drops = lg.out.get(e.dst, ())
                    into = [d.dst[0] for d in drops if lg.nodes[d.dst].kind == "machine"]
                    if drops and len(into) == len(drops):
                        takers.setdefault(dst.key, into[0])
                    elif drops and (dst.key, "pickup") not in leaves:
                        leaves.append((dst.key, "pickup"))
                elif (e.dst[0], e.via) not in leaves:
                    leaves.append((e.dst[0], e.via))
        if not takers:
            continue
        fed = []
        for nid in nids:
            for e in lg.inn.get(nid, ()):
                if e.via != "pickup" and (e.src[0], e.via) not in fed:
                    fed.append((e.src[0], e.via))
        labelled = [nid for nid in nids if have.get(nid)]
        lanes = tuple(nid[1] for nid in (labelled or nids) if nid[1])
        nets = sorted(set().union(*(have.get(nid, frozenset()) for nid in nids)))
        cells_of = {}
        for ins in takers:
            hand = g.inserter_tiles(ins)
            tile = tuple(hand[0]) if hand is not None and g.at.get(tuple(hand[0])) == key \
                else g.nodes[key].cell
            cells_of.setdefault(tile, []).append(ins)
        for cell, mine in sorted(cells_of.items(), key=lambda t: (t[0][1], t[0][0])):
            rows.append(EndRow(cell, nets[0] if nets else "", key, tuple(mine),
                               tuple(takers[i] for i in mine), g.nodes[key].name, lanes,
                               tuple(nets), tuple(fed), not leaves, tuple(leaves)))
    rows.sort(key=lambda r: (not r.end, r.cell[1], r.cell[0]))
    n_end = sum(1 for r in rows if r.end)
    lines = [f"{n_end} end{'' if n_end == 1 else 's'}; {len(rows) - n_end} cell"
             f"{'' if len(rows) - n_end == 1 else 's'} an inserter takes from into a machine "
             "that something else also leaves"]
    for r in rows:
        x, y = r.cell
        lines.append(
            f"  {'end' if r.end else 'not an end'} ({x}, {y}) {r.carrier} {r.name}"
            + (f" lanes {','.join(r.lanes)}" if r.lanes else "")
            + ": taken by " + ", ".join(f"{i} into {m}" for i, m in zip(r.takers, r.machines))
            + "; fed by " + (", ".join(f"{k} ({how})" for k, how in r.fed) or "nothing")
            + "; nets " + (", ".join(r.nets) or "none")
            + ("" if r.end else "; also leaves to "
               + ", ".join(f"{k} ({how})" for k, how in r.leaves)))
    return Ends(rows=tuple(rows), lines=tuple(lines))


def sushi_ends(design, flat, ends, catalog=None) -> tuple:
    """N9 read on the flat design (the owner, 2026-12-13: "that should be something determined
    by flattened topology when inserters pull from a belt end into a machine"): each end of the
    layout (``find_ends``: hands take from the cell into a machine or chest, nothing else leaves
    it) that a sushi net's items reach is the end of that net's belt, and the holder the hands
    feed must be a buffer's (M32) whose port takes every item of the net. Any other holder there
    is a finding ``sushi-end`` naming the items with nowhere to go: those it does not take, or,
    for one that takes them all, that it blocks the belt once it is full of one. A consumer at a
    module's edge port is no end: the belt goes on. -> findings."""
    # TEST: N9 a routed sushi belt whose last hand feeds a machine is a finding naming the items
    #       the machine does not take; one ending at a buffer taking `all` is clean
    from ..facts import sets as setmod
    from ..report import Finding
    out = []
    for fn in flat.nets:
        if not fn.sushi or fn.fluid:
            continue
        items = sorted({i for c in fn.connections for i in c.items
                        if not setmod.is_set(i)})
        holders = []                # (entity key or instance prefix, items, a buffer taking all)
        for c in fn.connections:
            if c.role != "consumer":
                continue
            port = design.ports.get(c.port) if design is not None else None
            at = c.machine or (port.instance + "/" if port is not None and port.instance
                               else None)
            if at is None:
                continue
            ok = False
            if port is not None and design.buffer_of(c.port) is not None:
                written = [i for lane in port.items for i in lane]
                ok = bool(written) and not setmod.takes_all(written, items, catalog)
            holders.append((at, tuple(c.items), ok))

        def holder(m):
            return [h for h in holders if h[0] == m or (h[0].endswith("/")
                                                         and m.startswith(h[0]))]
        for r in ends:
            if not r.end or fn.net not in r.nets:
                continue
            for m in r.machines:
                hs = holder(m)
                if any(ok for _a, _i, ok in hs):
                    continue
                its = tuple(i for _a, i_, _ok in hs for i in i_)
                nowhere = [i for i in items if not setmod.covers_any(its, i, catalog)]
                x, y = r.cell
                why = (f"{', '.join(nowhere)} {'have' if len(nowhere) > 1 else 'has'} nowhere "
                       "to go" if nowhere else "it takes every item, and blocks the belt once "
                       "it is full of one")
                out.append(Finding("sushi-end", f"({x}, {y})",
                                   f"sushi net {fn.net}'s belt ends at ({x}, {y}), where "
                                   f"{', '.join(r.takers)} take into {m}, which is no buffer "
                                   f"taking every item: {why} (N9)", step="judge",
                                   advice="end the belt at a buffer's port that takes every "
                                   "item (`module NAME buffer`, `port fill: in all`), and seed "
                                   "or hold the route so the buffer is last"))
    return tuple(out)
