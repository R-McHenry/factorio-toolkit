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

__all__ = ["mating", "rail_mating", "step_of", "index"]


def mating(ports, node) -> tuple:
    """The mating pairs of a cell module's ports: ``([(out port, in port), ...], [messages])``.

    Two pinned edge ports mate when one is ``out`` and the other ``in``, they carry the same
    items on the same lane (a port of two lanes is two ports, so a pair mates lane by lane, G14),
    and they stand on opposite sides. Where several ``in`` ports could take an ``out``
    port, the one straight across (the step moves along the side's own direction only) is its
    mate.
    """
    edge = [p for p in ports if p.kind == "edge" and p.edge is not None]
    outs = sorted((p for p in edge if p.way == "out"), key=lambda p: p.name)
    ins = sorted((p for p in edge if p.way == "in"), key=lambda p: p.name)
    pairs, used = [], set()
    for o in outs:
        (ox, oy), oside = o.edge.at(node)
        sx, sy = C.side_step(oside)
        cands = []
        for i in ins:
            if i.path in used:
                continue
            (ix, iy), iside = i.edge.at(node)
            if iside == C.turn_side(oside, 2) and i.items == o.items and i.lane == o.lane:
                dx, dy = ox + sx - ix, oy + sy - iy
                across = dx * sy - dy * sx          # 0 when the step is along the side's normal
                cands.append((across != 0, abs(across), i.name, i))
        if cands:
            i = min(cands)[3]
            pairs.append((o, i))
            used.add(i.path)
    msgs = [] if pairs else ["the cell module has no mating pair of ports (an out and an in "
                             "edge port with the same items on opposite sides): the step "
                             "between cells is unknown (M21)"]
    return pairs, msgs


def rail_mating(faces) -> list:
    """The pairs of a cell module's rail ports that meet when one cell stands after another (M21, RL5):
    ``[(name, name of the one it meets, step)]``. A track has no direction the way a belt has, so each step is the
    one to the right or down."""
    out, used = [], set()
    rails = sorted((f for f in faces.values() if f.wide > 1), key=lambda f: f.name)
    for a in rails:
        if a.side not in "es" or a.name in used:
            continue
        sx, sy = C.side_step(a.side)
        cands = []
        for b in rails:
            if b.name not in used and b.side == C.turn_side(a.side, 2) and a.meets(b):
                steps = {(int(x[2][0] + sx - y[2][0]), int(x[2][1] + sy - y[2][1])) for x, y in zip(a.lanes, a.partner(b))}
                if len(steps) == 1:
                    step = steps.pop()
                    across = step[0] * sy - step[1] * sx
                    cands.append((abs(across), b.name, step))
        if cands:
            _across, b, step = min(cands)
            out.append((a.name, b, step))
            used |= {a.name, b}
    return out


def step_of(pairs, node, along: str | None = None, rails=()) -> tuple:
    """The step from one cell to the next: ``((dx, dy) or None, [forward, ...], [messages])``,
    in the Stack's own cells.

    A pair's own step is the move that puts the next cell's ``in`` port on this cell's ``out``
    port. Every pair must give the same step, or its exact opposite: a pair whose step is the
    opposite mates backwards (cell k+1's ``out`` meets cell k's ``in``), as a belt that runs
    against the others does. ``forward`` says, for each pair, which way it mates.

    ``along`` names the port the Stack grows across: cell k+1 stands across that port's edge of
    cell k. Naming an ``in`` port grows the Stack upstream, so the end that items leave by stays
    where it is as cells are added. With no ``along`` the step most pairs give is the Stack's,
    and the pairs giving its opposite mate backwards; an even split asks for ``along``.
    """
    steps = []
    for o, i in pairs:
        (ox, oy), oside = o.edge.at(node)
        (ix, iy), _ = i.edge.at(node)
        sx, sy = C.side_step(oside)
        steps.append((ox + sx - ix, oy + sy - iy))     # next cell's in edge on this cell's out edge
    if not steps and not rails:
        return None, [], []
    base = None
    if along is not None or not steps:
        for a, b, s in rails:
            if along in (a, b) or (along is None and base is None):
                base = (-s[0], -s[1]) if along == b else s
    if along is not None:
        for (o, i), s in zip(pairs, steps):
            # a pair port is named by its own name or a lane's (G14): `along=ab_out`
            if along in (o.name, o.name.rsplit(".", 1)[0]):
                base = s
            elif along in (i.name, i.name.rsplit(".", 1)[0]):
                base = (-s[0], -s[1])
        if base is None:
            return None, [], [f"along={along}: no mating port of the cell has that name; the "
                              "mating ports are " + ", ".join(sorted(
                                  [p.name for pair in pairs for p in pair] + [n for r in rails for n in r[:2]]))]
    elif steps:
        # The step follows from the mating (M21): where every pair gives one step or its
        # opposite, the step most pairs give is the Stack's and the others mate backwards. Only
        # an even split leaves the way the Stack grows unsaid, and along= says it.
        base = steps[0]
        if len(set(steps)) > 1:
            opp = (-base[0], -base[1])
            if set(steps) == {base, opp} and steps.count(base) != steps.count(opp):
                base = max((base, opp), key=steps.count)
            else:
                return None, [], ["the mating pairs give different steps between cells: "
                                  + ", ".join(f"{o.name}->{i.name} {s}"
                                              for (o, i), s in zip(pairs, steps))
                                  + "; write along=<port> to say which port the Stack grows across"]
    for a, b, s in rails:
        if s not in (base, (-base[0], -base[1])):
            return None, [], [f"the rail ports {a} and {b} give the step {s}, neither {base} nor its opposite"]
    if base == (0, 0):
        return None, [], ["the mating gives a step of (0, 0)"]
    forward = []
    for (o, i), s in zip(pairs, steps):
        if s == base:
            forward.append(True)
        elif s == (-base[0], -base[1]):
            forward.append(False)
        else:
            return None, [], [f"the pair {o.name}->{i.name} gives the step {s}, neither {base} "
                              "nor its opposite"]
    return base, forward, []


def index(ref_index, n: int) -> tuple:
    """The cells an index names: ``k``, ``-1`` for the last, ``"*"`` for every cell (M22)."""
    if ref_index == "*":
        return tuple(range(n))
    k = ref_index if ref_index >= 0 else n + ref_index
    if not 0 <= k < n:
        raise IndexError(f"cell [{ref_index}] of a Stack of {n}")
    return (k,)


def cells_at(base: str, ref_index, n) -> tuple:
    """The paths of the cells ``base[ref_index]`` names, for a net's connection and a wire's end
    alike (M22, Y4) -> (paths, why not). ``n``: the Stack's cell count, falsy where ``base`` is no
    Stack."""
    if not n:
        return (), "an index names a cell of a Stack (M22)"
    try:
        return tuple(f"{base}/{k}" for k in index(ref_index, n)), None
    except IndexError as err:
        return (), str(err)

# TEST: M21 the step between cells follows from the mating and from nothing else
# TEST: M21 a Stack turned by rot r grows from its origin, turned
# TEST: M21 along=<an in port> grows upstream; a pair that runs against the others mates backwards
# TEST: M22 s[k].p, s[-1].p and s[*].p; an unmated, unnamed port is a warning
