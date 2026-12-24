"""The invariants of a layout (I1, J6).

The writer refuses a layout that breaks one, and this is the only thing that stops a compile by
itself. The invariants are:

- two entities on one cell (two rail pieces may share one: the game builds them overlapping; a rail
  signal may share one with a rail where the game lets it, as measured: RL3);
- a rail off the two-tile grid (RL2);
- an entity outside its module's area (the owner instance's ``InstRec.area``, placed by the
  record's origin and turn); and any entity, the player's, a route's or a cover's, outside the
  design's own area (``Layout.area``, the top level's ``box``: M13) when the layout states one;
- a key whose owner does not resolve: an instance path that is no ``inst`` row, a ``~net`` (each
  name of a shared ``~a|b``) that is no ``net`` row, a ``+cover`` that is no ``cover`` row, an
  ``=wire`` that no ``w`` row names;
- a duplicate key (a key of the table that is not its entity's own key; the text itself cannot
  hold one, ``loads`` refuses it);
- a carrier with no net or with two nets on one lane. A carrier (N2) is a route piece, an entity
  of kind belt, underground, splitter, inserter, pipe, pipe-to-ground, pump or loader that a
  ``~net`` owns; an entity of an instance is the player's and is held to the form of its
  ``net`` attribute only when it has one;
- a line that does not parse: an entity that has no text form (a key with no owner, an attribute
  name that cannot be written, an attribute value holding a line break, a piece in another
  system, an unknown entity name).

Each is a ``Finding`` with code ``malformed`` and the entity's key (or the row) in ``where``.
"""
from __future__ import annotations

import re

from ..geom import Transform
from ..report import Broken, Finding
from .record import owner_kind, key_owner
from .text import natural_key, area_frame

__all__ = ["InvariantError", "invariants", "CARRIERS", "LANE_KINDS", "net_names", "net_lanes"]

#: the entity kinds that carry a net (N2)
CARRIERS = ("transport-belt", "underground-belt", "splitter", "inserter", "pipe",
            "pipe-to-ground", "pump", "loader")
#: the carriers with two lanes, whose ``net`` may name a net per lane (``iron|copper``)
LANE_KINDS = ("transport-belt", "underground-belt", "splitter", "loader")

#: what stands beside rails, and may share a cell with one (RL3)
SIGNALS = ("rail-signal", "rail-chain-signal")

_ATTR_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_.\-]*")
_SPACE = re.compile(r"\s")
#: what ends a line of text (str.splitlines): no value written on one line may hold one
_BREAK = re.compile("[\n\r\x0b\x0c\x1c\x1d\x1e\x85\u2028\u2029]")


class InvariantError(Broken):
    """A layout that breaks an invariant was handed to the writer (I1)."""

    def __init__(self, findings):
        super().__init__("; ".join(f.text() for f in findings[:5])
                         + (f" (and {len(findings) - 5} more)" if len(findings) > 5 else ""))
        self.findings = tuple(findings)


def net_names(net) -> list:
    """Every net a ``net`` attribute names, once each, in order: ``iron|copper`` -> [iron,
    copper]."""
    out = []
    for part in re.split(r"[|+]", net or ""):
        if part and part not in out:
            out.append(part)
    return out


def net_lanes(net):
    """``(left, right)`` of a ``net`` written with lanes (``iron|copper``, ``iron|``,
    ``|copper``); None for one written without (``iron``, on whichever lanes its items fall)."""
    if not net or "|" not in net:
        return None
    left, right = net.split("|", 1)
    return left, right


def _bad(where, msg) -> Finding:
    return Finding("malformed", where, msg)


def _net_problem(kind, name, net):
    """What is wrong with a carrier's ``net`` attribute, or None."""
    if not net or not net_names(net):
        return f"a {name} carries no net"
    if "," in net:
        return f"a {name} carries two nets ({net}): lanes are written a|b"
    parts = net.split("|")
    if len(parts) > 2:
        return f"a {name} has two lanes, not {len(parts)} ({net})"
    if kind == "inserter" and len(parts) == 1 and "+" in net:
        names = net.split("+")
        if all(names) and len(set(names)) == len(names):
            return None
    for part in parts:
        if "+" in part:
            return f"a {name} carries two nets on one lane ({net})"
    if len(parts) == 2 and kind not in LANE_KINDS:
        return f"a {name} has no lanes ({net})"
    return None


def invariants(layout, catalog) -> tuple:
    """Every invariant a layout breaks, as findings with code ``malformed``, in key order. With
    ``catalog`` None the checks that need the entities' cells (the clash and the area) are left
    out."""
    out = []
    node = layout.node
    wire_nets = {w.net for w in layout.wires}
    nets, covers = set(layout.nets), set(layout.covers)
    frames = {}
    taken = {}
    top, top_text = _top_frame(layout)
    for key in sorted(layout.entities, key=natural_key):
        e = layout.entities[key]
        # a duplicate key: the table's key is not the entity's own
        if e.key != key:
            out.append(_bad(key, f"key {key} holds the entity of key {e.key}: a key is given "
                                 "once"))
            continue
        # a line that does not parse
        owner = key_owner(key)
        if not owner:
            out.append(_bad(key, "a key is <owner>/<local>"))
        elif not key.rsplit("/", 1)[1]:
            out.append(_bad(key, "a key's local part is empty"))
        if _SPACE.search(key) or not e.name or _SPACE.search(e.name):
            out.append(_bad(key, "the key and the name of an entity are one word each"))
        for k, v in e.attrs:
            if not _ATTR_NAME.fullmatch(k):
                out.append(_bad(key, f"attribute {k!r} cannot be written"))
            elif _BREAK.search(str(v)):                                         # L3, I1
                out.append(_bad(key, f"attribute {k}'s value holds a line break: an entity "
                                     "is written on one line"))
        if e.piece.node is not node:
            out.append(_bad(key, f"its piece is in {e.piece.node.path}, not the layout's "
                                 f"{getattr(node, 'path', node)}"))
            continue
        # an owner that does not resolve
        kind = owner_kind(owner) if owner else "instance"
        if owner:
            if kind == "net":
                names = [p for p in re.split(r"[|+]", owner[1:]) if p]
                if not names:
                    out.append(_bad(key, f"owner {owner} names no net"))
                for n in names:
                    if n not in nets:
                        out.append(_bad(key, f"owner {owner}: {n} is not a net of this layout"))
            elif kind == "cover":
                if owner[1:] not in covers:
                    out.append(_bad(key, f"owner {owner} is not a cover of this layout"))
            elif kind == "wire":
                if owner[1:] not in wire_nets:
                    out.append(_bad(key, f"owner {owner}: no w row names the wire {owner[1:]}"))
            elif owner not in layout.insts:
                out.append(_bad(key, f"owner {owner} is not an instance of this layout"))
        if catalog is None:
            continue
        if not catalog.has_entity(e.name):
            out.append(_bad(key, f"unknown entity {e.name}"))
            continue
        # a carrier with no net, or two nets on one lane
        ekind = catalog.kind(e.name)
        if ekind in CARRIERS and (kind == "net" or e.attr("net") is not None):
            why = _net_problem(ekind, e.name, e.attr("net"))
            if not why and ekind == "inserter" and kind == "net" and "+" in e.attr("net"):
                for n in net_names(e.attr("net")):
                    if n not in nets:
                        why = f"shared inserter names undeclared net {n}"
                        break
            if why:
                out.append(_bad(key, why))
        # the cells: a clash, and the module's area
        try:
            cells = layout.cells(catalog, e)
        except ValueError as exc:
            out.append(_bad(key, str(exc)))
            continue
        frame = None
        area_owner = owner      # the nearest enclosing instance with an area (a Literal has none)
        while kind == "instance" and area_owner in layout.insts \
                and layout.insts[area_owner].area is None and "/" in area_owner:
            area_owner = area_owner.rsplit("/", 1)[0]
        if kind == "instance" and area_owner in layout.insts \
                and layout.insts[area_owner].area is not None:
            if area_owner not in frames:
                rec = layout.insts[area_owner]
                try:
                    frames[area_owner] = area_frame(rec.area).placed(Transform(rec.x, rec.y, rec.rot))
                except ValueError as exc:
                    out.append(_bad(area_owner, f"the area of {area_owner} is not a shape: {exc}"))
                    frames[area_owner] = None
            frame = frames[area_owner]
        for c in sorted(cells):
            other = taken.get(c)
            if other is not None:
                pair = (e.name, layout.entities[other].name)
                # rails cross, and a signal beside a rail is measured below (RL3)
                rails = sum(catalog.is_rail(n) for n in pair)
                if not (rails == 2 or rails and any(n in SIGNALS for n in pair)):
                    out.append(_bad(key, f"cell {c[0]},{c[1]} is already {other}"))
            else:
                taken[c] = key
            if frame is not None and not frame.contains(*c):
                out.append(_bad(key, f"cell {c[0]},{c[1]} is outside the area of {area_owner}"))
        if top is not None:
            off = sorted(c for c in cells if not top(c))
            if off:
                # TEST: I1 a route piece outside the design's box is refused, named by its key
                out.append(_bad(key, f"{e.name} at {', '.join(f'{x},{y}' for x, y in off[:4])}"
                                     + (" ..." if len(off) > 4 else "")
                                     + f" is outside the design's area {top_text}"))
    if catalog is not None:
        out += _rails(layout, catalog)
    return tuple(out)


def _rails(layout, catalog) -> list:
    """RL2: rails off the two-tile grid; RL3: signals that stand on a rail."""
    if not any(catalog.is_rail(e.name) for e in layout.entities.values()):
        return []
    from ..rail import ports, track
    out, off = [], dict(ports.off_grid(layout, catalog))
    moves = [(key_owner(k), off.get(k, (0, 0))) for k, e in layout.entities.items() if catalog.is_rail(e.name)]
    for path, by in ports.blame(moves) if off else ():
        rec = layout.insts.get(path)
        to = "" if by is None or rec is None or "/" in path else \
            f": the nearest place for {path} is @({rec.x + by[0]}, {rec.y + by[1]}{f', rot {rec.rot}' if rec.rot else ''})"
        out.append(_bad(path, "its rails are off the two-tile grid the game stands rails on" + to))
    near = {}                                           # a square of 8 cells -> the rails in and about it
    signals = []
    for key, e in layout.entities.items():
        if e.piece.node is not layout.node or not catalog.has_entity(e.name):
            continue
        if catalog.is_rail(e.name):
            p = ports.piece_of(e, layout.node, catalog)
            for i in (-1, 0, 1):
                for k in (-1, 0, 1):
                    near.setdefault((p.x // 8 + i, p.y // 8 + k), []).append((key, p))
        elif e.name in SIGNALS:
            signals.append((key, *ports.centre(e, layout.node, catalog)))
    for key, x, y, d in sorted(signals):
        for other, p in near.get((int(x // 8), int(y // 8)), ()):
            if track.hits(p, x, y, d):
                out.append(_bad(key, f"the signal stands on the rail {other}: the game would not let it"))
                break
    return out


def _top_frame(layout):
    """(a test of a cell in the layout's system, the area's text) for the design's own area,
    or (None, "") when the layout states none."""
    a = getattr(layout, "area", None)
    if a is None or layout.node is None:
        return None, ""
    a = a.in_(layout.node)
    if hasattr(a, "tuple"):
        x0, y0, x1, y1 = a.tuple(layout.node)
        return (lambda c: x0 <= c[0] <= x1 and y0 <= c[1] <= y1), f"{x0},{y0},{x1},{y1}"
    held = a.cells(layout.node)
    return (lambda c: tuple(c) in held), f"of {len(held)} cells"


# TEST: I1 each of the six, one layout apiece, is refused by the writer and by nothing else
