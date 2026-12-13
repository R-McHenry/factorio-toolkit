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

__all__ = ["EndRow", "Ends", "find_ends"]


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
