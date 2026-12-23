"""Stretches of a net its own ends do not show, with nothing laid (J1).

The judge reads a joined net from its outermost sources to its outermost takers, and module boundaries change nothing
in that (J7). But a net can hold a stretch those ends say nothing about: a loop has neither, and a side road that leaves
a junction and comes back to it can be missing while every end is served. Such a stretch is owed as it is written, so
for it, and for it alone, this asks: at each belt port it names, does anything stand on the net's own side of the edge?
A belt that crosses there has to. Two ports of a net on one crossing kiss (J7): nothing is owed between them, and each
is asked about by the net on its other side.
"""
from __future__ import annotations

import dataclasses

from ..design.model import DRIVER, EDGE
from ..report import UNRESOLVED, Finding
from .flat import across


def bare(design, layout, cat, fn, options=None) -> list:
    """[(port path, cell)]: the ports with nothing at them, of the parts of the joined net ``fn`` that its ends do
    not show (``_shown``). Not asked: a fluid; a port of
    a module that states no area (it bounds nothing, M13); a net the script lets through the module's box
    (``cross``, M14)."""
    # TEST: J1 tests/test_judge_bare_ports.py
    if fn.fluid:
        return []
    node, out = layout.node if layout.node is not None else design.root, []
    for path in fn.parts:
        net = design.nets.get(path)
        if net is None or net.fluid:
            continue
        sides = []                      # (port, the cell on the net's side, the crossing, is it asked)
        for c in net.connections:
            port = design.ports.get(c.port)
            if port is None or port.kind != EDGE or port.edge is None or port.fluid:
                continue
            inst = design.instances.get(port.instance)
            cell, side = port.edge.in_(node).at(node)
            over, inner = across((cell, side)), port.instance == net.scope
            asked = inst is not None and inst.area is not None and not (
                not inner and options is not None and options.may_cross(fn.net, net.scope, port.instance))
            sides.append((c.port, cell if inner else over, frozenset((cell, over)), asked))
        for name, cell, crossing, asked in sides:
            if asked and layout.at(cat, cell) is None and \
                    not any(x == crossing and p != name for p, _c, x, _a in sides):
                out.append((path, name, cell))
    return sorted({p: cell for path, p, cell in out if not _shown(design, fn, path)}.items()) if out else []


def _shown(design, fn, part) -> bool:
    """Do the ends of ``fn`` show the net ``part``: is it an end's own, or on every way from some source to a taker
    it owes? Then the judge's own reading of those ends finds it missing."""
    drives, takes, ends = {}, {}, []
    outer = {c.port for c in fn.connections} | set(fn.kissed)
    for path in fn.parts:
        for c in design.nets[path].connections:
            (drives if c.role == DRIVER else takes).setdefault(c.port, set()).add(path)
            if c.port in outer:
                ends.append((c.role, path, set(c.items)))
    on = {}                             # part -> the parts it hands on to, at a port both name
    for port, froms in takes.items():
        for a in froms:
            on.setdefault(a, set()).update(drives.get(port, ()))

    def reached(start, without):
        seen, todo = {start}, [start]
        while todo:
            for b in on.get(todo.pop(), ()):
                if b not in seen and b != without:
                    seen.add(b)
                    todo.append(b)
        return seen
    for role, a, items in ends:
        if role != DRIVER:
            continue
        whole, cut = reached(a, None), reached(a, part) if a != part else set()
        for other, b, wants in ends:
            if other != DRIVER and b in whole and b not in cut and (not items or not wants or items & wants):
                return True
    return False


def graded(jn, gaps):
    """``jn`` (a net's grade) with ``gaps`` counted: a net that is not all there is not connected."""
    if not gaps or not (jn.routed and jn.connected):
        return jn
    return dataclasses.replace(jn, connected=False, cls=jn.cls or UNRESOLVED, reason=jn.reason or _text(gaps),
                               where=jn.where or f"{gaps[0][1][0]},{gaps[0][1][1]}")


def _text(gaps):
    port, (x, y) = gaps[0]
    more = f", nor at {len(gaps) - 1} more of its ports" if len(gaps) > 1 else ""
    return f"nothing stands at {port} (cell {x},{y}){more}: that part of the net is not laid"


def finding(fn, gaps) -> Finding:
    return Finding("port-bare", fn.net, _text(gaps), step="judge", cls=UNRESOLVED)
