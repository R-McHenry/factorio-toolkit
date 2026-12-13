"""``Stack<cell=Module, n=COUNT>``: COUNT instances of one module in a line (M21, M22).

The module's mating ports come in pairs, and each pair meets when one cell stands after another.
The step from one cell to the next follows from the mating: it is the move that puts the next
cell's ``in`` port of each pair on the edge of this cell's ``out`` port (G16). The Stack's origin
is its first cell's origin; cell k's path is ``<stack>/<k>``.

A cell's other ports are named by index: ``s[k].p``, ``s[-1].p`` for the last cell, ``s[*].p``
for every cell. A port that neither mates nor is named by a net is reported as a warning (M22).

The expansion itself is in ``fk.design.elaborate`` (``_Elab.stack``): it elaborates cell 0,
asks this module for the pairs and the step, and places the other cells.
"""
from __future__ import annotations

from ..geom import cells as C

__all__ = ["mating", "step_of", "index"]


def mating(ports, node) -> tuple:
    """The mating pairs of a cell module's ports: ``([(out port, in port), ...], [messages])``.

    Two pinned edge ports mate when one is ``out`` and the other ``in``, they carry the same
    items, and they stand on opposite sides (the out port's side faces the in port's).
    """
    edge = [p for p in ports if p.kind == "edge" and p.edge is not None]
    outs = sorted((p for p in edge if p.way == "out"), key=lambda p: p.name)
    ins = sorted((p for p in edge if p.way == "in"), key=lambda p: p.name)
    pairs, used = [], set()
    for o in outs:
        (_, oside) = o.edge.at(node)
        for i in ins:
            if i.path in used:
                continue
            (_, iside) = i.edge.at(node)
            if iside == C.turn_side(oside, 2) and i.items == o.items:
                pairs.append((o, i))
                used.add(i.path)
                break
    msgs = [] if pairs else ["the cell module has no mating pair of ports (an out and an in "
                             "edge port with the same items on opposite sides): the step "
                             "between cells is unknown (M21)"]
    return pairs, msgs


def step_of(pairs, node) -> tuple:
    """The step from one cell to the next, ``((dx, dy) or None, [messages])``, in the Stack's own
    cells. Every pair must give the same step."""
    steps = []
    for o, i in pairs:
        (ox, oy), oside = o.edge.at(node)
        (ix, iy), _ = i.edge.at(node)
        sx, sy = C.side_step(oside)
        steps.append((ox + sx - ix, oy + sy - iy))     # next cell's in edge on this cell's out edge
    if not steps:
        return None, []
    if len(set(steps)) > 1:
        return None, ["the mating pairs give different steps between cells: "
                      + ", ".join(f"{o.name}->{i.name} {s}" for (o, i), s in zip(pairs, steps))]
    if steps[0] == (0, 0):
        return None, ["the mating gives a step of (0, 0)"]
    return steps[0], []


def index(ref_index, n: int) -> tuple:
    """The cells an index names: ``k``, ``-1`` for the last, ``"*"`` for every cell (M22)."""
    if ref_index == "*":
        return tuple(range(n))
    k = ref_index if ref_index >= 0 else n + ref_index
    if not 0 <= k < n:
        raise IndexError(f"cell [{ref_index}] of a Stack of {n}")
    return (k,)

# TEST: M21 the step between cells follows from the mating and from nothing else
# TEST: M21 a Stack turned by rot r grows from its origin, turned
# TEST: M22 s[k].p, s[-1].p and s[*].p; an unmated, unnamed port is a warning
