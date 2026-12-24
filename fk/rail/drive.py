"""fk.rail.drive: the rails and signals of a layout as the ways a train can take (RL13)."""
from __future__ import annotations

import heapq
import math

from . import ports as P
from . import track as T

SIGNALS = ("rail-signal", "rail-chain-signal")


class Ways:
    """``on[joint]``: the pieces a train goes onto as it crosses the joint, as (next joint, key)."""

    def __init__(self, layout, cat):
        self.pieces, self.on, self.signals = {}, {}, {}
        self.kind = {}                                  # key of a signal -> its name
        node = layout.node
        for key, e in layout.entities.items():
            if cat.is_rail(e.name):
                self.lay(key, P.piece_of(e, node, cat))
            elif e.name in SIGNALS:
                self.signals[P.centre(e, node, cat)] = key
                self.kind[key] = e.name

    def lay(self, key, p):
        try:
            a, b = T.ends_of(p)
        except ValueError:
            return
        self.pieces[key] = p
        self.on.setdefault(a.back, []).append((b, key))
        self.on.setdefault(b.back, []).append((a, key))

    def signal(self, j):
        """The signal a train crossing ``j`` obeys, or None."""
        return next((self.signals[at] for at in T.places(j) if at in self.signals), None)

    def shut(self, j):
        """The signal that lets no train cross ``j`` this way: one for the other way alone."""
        return None if self.signal(j) else self.signal(j.back)

    def drive(self, a, b, keep=lambda key: True):
        """(length, None) of the shortest way from joint ``a`` to joint ``b`` on the pieces ``keep``
        lets by, or (None, why not and where the track stops)."""
        if a == b:                                      # two ports that meet
            return 0.0, None
        if not any(keep(k) for _j, k in self.on.get(a, ())):
            return None, f"no rail begins at {a.x},{a.y}"
        far, heap, stuck = {a: 0.0}, [(0.0, a)], []
        while heap:
            d, j = heapq.heappop(heap)
            if d > far[j]:
                continue
            by = self.shut(j)
            if by:
                stuck.append((j, f"{by} at {j.x},{j.y} is a signal for the other way alone"))
                continue
            if j == b:
                return d, None
            on = [(to, k) for to, k in self.on.get(j, ()) if keep(k)]
            if not on:
                stuck.append((j, f"the track stops at {j.x},{j.y}"))
            for to, k in on:
                c = d + self.pieces[k].length
                if c < far.get(to, math.inf):
                    far[to] = c
                    heapq.heappush(heap, (c, to))
        if not stuck:
            return None, "every track from there runs back into itself"
        return None, min(stuck, key=lambda s: (math.hypot(s[0].x - b.x, s[0].y - b.y), s[0]))[1]


    def reach(self, *starts, shut=()):
        """Every joint a train can come to from these, as it crosses it, by no step (joint, joint) of ``shut``."""
        seen, todo = set(starts), list(starts)
        for j in todo:
            if self.shut(j):
                continue
            for to, _k in self.on.get(j, ()):
                if to not in seen and (j, to) not in shut:
                    seen.add(to)
                    todo.append(to)
        return seen

    def together(self):
        """{joint, whichever way it is crossed: the network of rails it is in}."""
        up = {}

        def find(a):
            while up.setdefault(a, a) != a:
                up[a] = up[up[a]]
                a = up[a]
            return a
        for p in self.pieces.values():
            a, b = (min(j, j.back) for j in T.ends_of(p))
            up[find(a)] = find(b)
        return {a: find(a) for a in list(up)}


def line_ends(port, scope, node):
    """(the joint where a train comes onto a line of ``scope`` at this port, the joint where it leaves the
    line there): a module's own port is crossed inward to come onto its line, a port of one inside it outward."""
    if port.instance == scope:
        return P.enters(port, node), P.leaves(port, node)
    return P.leaves(port, node), P.enters(port, node)


def keeper(design, layout, cat, scope):
    """Which keys a line of ``scope`` is judged on: what stands in the module (RL13)."""
    if not scope:
        return lambda key: True
    inst = design.instances[scope]
    inside = P.within(inst.area, layout.node) if inst.area is not None else None

    def keep(key):
        if key.startswith(scope + "/"):
            return True
        if not key.startswith("~"):
            return False
        return inside is None or all(inside(c) for c in layout.cells(cat, layout.entities[key]))
    return keep


def pairs(design, t, node):
    """[(from port, to port, joint, joint)]: the drives a line owes (RL6)."""
    at = {p: line_ends(design.rail_ports[p], t.scope, node) for p in t.ports}
    return [(p, q, at[p][0], at[q][1]) for p, q in t.ways]
