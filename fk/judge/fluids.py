"""Two fluids in one fluid segment (J1).

Pipe connections that meet in the game join, whoever placed the pieces and whether or not a net
names them. A segment (the boxes joined to each other: pipes, pipes-to-ground, tanks, a box a
fluid passes through) holds one fluid; where two are spoken for in one, the game moves nothing
there or mixes them. What speaks for a box's fluid:

- the game: a box with a fixed fluid (a turbine takes steam only, a recipe's boxes), and an
  offshore pump's water where nothing else names it;
- the design: a fluid net's connection on the box, and the net a pipe names.
"""
from __future__ import annotations

from collections import deque
from types import SimpleNamespace

from . import lanes as lanesmod

__all__ = ["mixed"]


def _segments(graph):
    """(segments of two boxes or more, or holding a box, as lists of box ids; {box: [box]})."""
    adj = {nid: [] for nid in graph.boxes}
    for a, b, _via in graph.joins:
        adj[a].append(b)
        adj[b].append(a)
    seen, out = set(), []
    for start in sorted(adj):
        if start in seen:
            continue
        seg, todo = [], [start]
        seen.add(start)
        while todo:
            v = todo.pop()
            seg.append(v)
            for w in adj[v]:
                if w not in seen:
                    seen.add(w)
                    todo.append(w)
        out.append(sorted(seg))
    return out, adj


def _evidence(graph, flat, catalog):
    """({box: {fluid: why}}, {box: {nets}}): what speaks for each box's fluid, and the nets a
    box is a connection or a pipe of."""
    said, nets = {}, {}
    view = SimpleNamespace(graph=graph, flat=flat, catalog=catalog)     # what boxes_of reads
    canon = flat.canon()
    carried = {}
    for nid, box in graph.boxes.items():
        if box.fluid is not None:
            way = {"input": "takes", "output": "gives"}.get(box.production, "holds")
            said.setdefault(nid, {})[box.fluid] = f"the game: it {way} {box.fluid} only"
    for fn in flat.nets:
        if not fn.fluid:
            continue
        items = [i for c in fn.connections for i in c.items if catalog.is_fluid(i)]
        carried[fn.net] = tuple(dict.fromkeys(items))
        for c in fn.connections:
            for nid in lanesmod.boxes_of(view, c):
                nets.setdefault(nid, set()).add(fn.net)
                for item in c.items:
                    if catalog.is_fluid(item):
                        said.setdefault(nid, {}).setdefault(item, f"net {fn.net}")
    for nid in graph.boxes:
        node = graph.nodes[nid[0]]
        if node.carrier:
            for name in sorted({canon.get(x, x) for x in node.nets}):
                if name in carried:
                    nets.setdefault(nid, set()).add(name)
                    for item in carried[name]:
                        said.setdefault(nid, {}).setdefault(item, f"net {name}")
    for nid in graph.boxes:
        if nid not in said and catalog.kind(graph.nodes[nid[0]].name) == "offshore-pump":
            said[nid] = {"water": "an offshore pump gives water"}
    return said, nets


def _tiles(graph, a, b):
    """The cells of the two connections by which boxes ``a`` and ``b`` meet."""
    for c in graph.boxes[a].conns:
        for d in graph.boxes[b].conns:
            if c.target == d.tile and d.target == c.tile:
                return c.tile, d.tile
    return graph.nodes[a[0]].cell, graph.nodes[b[0]].cell       # an underground pair


def _end(graph, nid, fluid, why):
    node = graph.nodes[nid[0]]
    return f"{fluid} of {nid[0]} ({node.name}) at {node.cell[0]},{node.cell[1]} ({why})"


def _meeting(graph, seg, adj, said):
    """The text naming both ends of ``seg``'s two fluids and where they meet, and that cell."""
    for nid in seg:
        got = said.get(nid, {})
        if len(got) > 1:                        # one box spoken for twice
            (fa, wa), (fb, wb) = sorted(got.items())[:2]
            cell = graph.nodes[nid[0]].cell
            return f"{_end(graph, nid, fa, wa)} is also given {fb} ({wb})", cell
    label = {nid: next(iter(said[nid].items())) for nid in seg if said.get(nid)}
    source = {nid: nid for nid in label}
    todo = deque(sorted(label))
    while todo:
        v = todo.popleft()
        for w in sorted(adj[v]):
            if w not in label:
                label[w], source[w] = label[v], source[v]
                todo.append(w)
            elif label[w][0] != label[v][0]:
                (fa, wa), (fb, wb) = label[v], label[w]
                ca, cb = _tiles(graph, v, w)
                one, two = source[v], source[w]
                return (f"{_end(graph, one, fa, wa)} and {_end(graph, two, fb, wb)} are one "
                        f"segment: they meet between {ca[0]},{ca[1]} ({v[0]}) and "
                        f"{cb[0]},{cb[1]} ({w[0]})", ca)
    return None


def mixed(graph, flat, catalog) -> list:
    """[(text, cell, nets)]: every fluid segment of ``graph`` spoken for by two fluids, with
    the nets of ``flat`` that have a pipe or a connection in it."""
    # TEST: J1 tests/test_judge_fluid_mix.py
    if not graph.boxes:
        return []
    segments, adj = _segments(graph)
    said, nets = _evidence(graph, flat, catalog)
    out = []
    for seg in segments:
        if len({f for nid in seg for f in said.get(nid, ())}) < 2:
            continue
        got = _meeting(graph, seg, adj, said)
        if got is None:
            continue
        who = sorted(set().union(*(nets.get(nid, set()) for nid in seg)))
        out.append((f"two fluids in one pipe segment: {got[0]}", got[1], tuple(who)))
    return out
