"""The canonical ``.fkp`` text of a layout, and the entity line (L1, L3, G5).

    fkp 3 <name>                                        the first line (``fkp <name>``, the
                                                        version left out, reads as this one: L5)
    area box <x0>,<y0>,<x1>,<y1> | area cells <x>,<y> ... the design's own area, when stated
    inst <path> <kind> origin <x>,<y> rot <r> [box <x0>,<y0>,<x1>,<y1> | cells <x>,<y> ...]
    net <path>
    cover <name>
    w <net> red|green|copper <key>[.<connector>] <key>[.<connector>]
    e <key> <name> <x>,<y> [<DIR>] [k=v ...]            one entity: origin cell, direction

Every number is a whole cell (G1). A direction is ``N``, ``NNE`` ... ``NNW``; north is left
out, and an entity written without a direction reads as one that has none (which reads as
north). The canonical form is the header, then the ``inst``, ``net`` and ``cover`` lines by
name, the ``w`` lines sorted (each with its two ends in natural key order), then the ``e``
lines in natural key order; comments are dropped. ``dumps(loads(t)) == t`` for canonical ``t``
(L3). A value with whitespace, a quote, a backslash or ``#`` is written in shell-style single
quotes, and a line is read the shell way, so a quoted ``#`` is data, not a comment.

``area`` is the design's own area (M13), in the layout's cells: every entity stands in it (I1).
A box is its first and last cells; a shape is every cell it holds.

``inst`` carries its module's area in the instance's own cells about its origin (G25): a box
(first and last cells) or a shape, written as every cell it holds (``cells``, sorted), the same
form as the layout's own ``area cells``. ``InstRec.area`` holds a shape the same way: its cells,
never its vertices. (An older ``shape x,y ...`` of vertices is still read, as its cells.)

A ``w`` line's net is the wire net's path for a red or green wire, and the power net id as text
for a copper wire (Y13). An end may name a connector: ``key.in`` / ``key.out`` (a combinator's
sides) or ``key.left`` / ``key.right`` (a power switch's).

An **entity line** without its ``e`` and key (``[<label>:] <name> <x>,<y> [<DIR>] [k=v ...]``)
is how a seed (S4), ``fk seeds`` (S5) and a Literal's entity list (M27) write an entity: the
same reader and writer serve all three (G18). An entity-list file is one such line each; blank
lines and ``#`` comments are free. The entity of a line takes the line's label as its key; one
without a label takes its ordinal among the file's entities (``1``, ``2`` ...).

**Duplicate keys.** A layout holds each key once, so a text that gives a key twice is refused:
``loads`` raises ``FkpError`` naming the line. (``invariants`` still checks that every key in a
layout's table is the key of its entity.)
"""
from __future__ import annotations

import functools
import os
import re
import shlex

from ..geom import Node, Piece
from ..geom import cells as _cells
from ..geom import frame as _frame
from .record import Layout, Entity, InstRec, WireRec

__all__ = ["FkpError", "loads", "dumps", "load", "save", "entity_line", "parse_entity_line",
           "parse_entity_list", "entity_list_text", "natural_key", "DIR_NAMES", "COLOURS",
           "split_end", "canonical_wire", "sort_wires", "record_lines", "area_text",
           "area_parse", "area_frame", "top_area_text", "top_area_parse"]

DIR_NAMES = ("N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW",
             "NW", "NNW")
_DIR = {d: i for i, d in enumerate(DIR_NAMES)}

#: the colours of a ``w`` line
COLOURS = ("red", "green", "copper")
#: the connector a ``w`` end may name
_PORTS = ("in", "out", "left", "right")
#: how an entity's attribute names read in text (a name, never empty, no ``=``)
_ATTR_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_.\-]*")
_LABEL = re.compile(r"[A-Za-z_][A-Za-z0-9_.\-]*")


class FkpError(ValueError):
    """A layout line that does not parse (I1)."""

    def __init__(self, where, msg=None):
        if msg is None:
            where, msg = "", where
        super().__init__(f"{where}: {msg}" if where else msg)
        self.where, self.msg = where, msg


def natural_key(key: str):
    """Sort key that orders ``a/2`` before ``a/10``."""
    return list(_natural_key(key))


@functools.lru_cache(maxsize=1 << 17)
def _natural_key(s):
    return tuple((0, int(t), "") if t.isdigit() else (1, 0, t) for t in re.split(r"(\d+)", s))


def split_end(end: str):
    """A ``w`` end -> (entity key, connector word or None)."""
    key, dot, port = end.rpartition(".")
    if dot and port in _PORTS and "/" in key:
        return key, port
    return end, None


def canonical_wire(w: WireRec) -> WireRec:
    """The same wire with its two ends in natural key order."""
    if natural_key(w.b) < natural_key(w.a):
        return WireRec(w.net, w.colour, w.b, w.a)
    return w


def sort_wires(wires) -> tuple:
    """``w`` rows in canonical order, each once."""
    return tuple(sorted({canonical_wire(w) for w in wires},
                        key=lambda w: (natural_key(w.net), natural_key(w.a), natural_key(w.b),
                                       w.colour)))


# -- words -----------------------------------------------------------------------------------------

_PLAIN = re.compile(r"[^\s'\"\\#]*")


def _quote(v) -> str:
    """``v`` as one shell word: as it is when nothing in it is special, else single-quoted."""
    v = str(v)
    if v and _PLAIN.fullmatch(v):
        return v
    if v == "":
        return "''"
    return "'" + v.replace("'", "'\"'\"'") + "'"


def _kv_text(attrs, first=()) -> list:
    d = dict(attrs)
    keys = [k for k in first if k in d] + sorted(k for k in d if k not in first)
    return [f"{k}={_value_word(d[k])}" for k in keys]


def _value_word(v) -> str:
    """A value after ``k=``: empty is written bare so ``k=`` reads back empty."""
    v = str(v)
    return "" if v == "" else _quote(v)


def _int(s, where):
    try:
        return int(s)
    except (TypeError, ValueError):
        raise FkpError(where, f"expected a whole number, got {s!r}") from None


def _pair(s, where):
    parts = str(s).split(",")
    if len(parts) != 2:
        raise FkpError(where, f"expected x,y, got {s!r}")
    return _int(parts[0], where), _int(parts[1], where)


def _kv(tokens, where) -> dict:
    out = {}
    for t in tokens:
        if "=" not in t or t.startswith("="):
            raise FkpError(where, f"expected key=value, got {t!r}")
        k, v = t.split("=", 1)
        if not _ATTR_NAME.fullmatch(k):
            raise FkpError(where, f"{k!r} is not an attribute name")
        if k in out:
            raise FkpError(where, f"{k} given twice")
        out[k] = v
    return out


# -- areas -----------------------------------------------------------------------------------------

def _is_box(area) -> bool:
    return len(area) == 4 and all(not isinstance(v, (tuple, list)) for v in area)


def area_text(area) -> str:
    """An ``InstRec.area`` as its words: ``box x0,y0,x1,y1`` or ``cells x,y x,y ...`` (every
    cell of the shape, sorted); empty for None."""
    if area is None:
        return ""
    area = tuple(area)
    if _is_box(area):
        return "box " + _cells.area_text(area)
    return "cells " + " ".join(f"{_cells.whole(x, 'a cell')},{_cells.whole(y, 'a cell')}"
                               for x, y in sorted(set(map(tuple, area))))


def area_parse(tokens, where):
    """The words after ``box`` / ``cells`` -> an area: a box tuple, or the shape's cells as a
    sorted tuple. (``shape x,y ...``, a polygon's vertices, is read too and becomes its cells.)"""
    if not tokens:
        return None
    if tokens[0] == "box":
        if len(tokens) != 2:
            raise FkpError(where, "box <x0>,<y0>,<x1>,<y1>")
        try:
            return _cells.area(tokens[1])
        except ValueError as exc:
            raise FkpError(where, str(exc)) from None
    if tokens[0] == "cells":
        cells = tuple(sorted({_pair(t, where) for t in tokens[1:]}))
        if not cells:
            raise FkpError(where, "cells <x>,<y> ...: a shape holds a cell")
        return cells
    if tokens[0] == "shape":
        verts = tuple(_pair(t, where) for t in tokens[1:])
        why = _frame.shape_problem(verts) if len(verts) >= 3 else "a shape has three vertices"
        if why:
            raise FkpError(where, f"shape: {why}")
        return tuple(sorted(_frame.Frame.from_polygon(verts).tiles()))
    raise FkpError(where, f"expected box or cells, got {tokens[0]!r}")


def top_area_text(layout) -> str:
    """A layout's own ``area`` (``Layout.area``) as its line's words after ``area``, in the
    layout's cells; empty when it states none."""
    a = getattr(layout, "area", None)
    if a is None:
        return ""
    a = a.in_(layout.node)
    if hasattr(a, "tuple"):
        return "box " + _cells.area_text(a.tuple(layout.node))
    return "cells " + " ".join(f"{x},{y}" for x, y in sorted(a.cells(layout.node)))


def top_area_parse(tokens, node, where):
    """The words after ``area`` -> a ``Box`` or ``Cells`` in ``node``."""
    from ..geom import Box, Cells
    if len(tokens) == 2 and tokens[0] == "box":
        try:
            return Box(*_cells.area(tokens[1]), node)
        except ValueError as exc:
            raise FkpError(where, str(exc)) from None
    if len(tokens) >= 2 and tokens[0] == "cells":
        return Cells([_pair(t, where) for t in tokens[1:]], node)
    raise FkpError(where, "area box x0,y0,x1,y1 | area cells x,y x,y ...")


def area_frame(area):
    """An ``InstRec.area`` as a ``Frame`` of the instance's own cells; None for None."""
    if area is None:
        return None
    area = tuple(area)
    if _is_box(area):
        return _frame.Frame.from_box(*area)
    return _frame.Frame.from_tiles(area)


# -- reading ---------------------------------------------------------------------------------------

_QUOTED = re.compile(r"[\"'\\#]")


def _shell(raw, where):
    if raw.isascii() and not _QUOTED.search(raw):
        return raw.split()                      # what ``shlex`` gives such a line, 20 times faster
    try:
        return shlex.split(raw, comments=True, posix=True)
    except ValueError as exc:
        raise FkpError(where, str(exc)) from None


def loads(text: str, name: str = "", path: str = "<fkp>") -> Layout:
    """``.fkp`` text -> a ``Layout`` in a fresh node. The header's name wins; ``name`` is the
    name of a text whose header has none."""
    head = None
    node = None
    ents, insts = {}, {}
    nets, covers, wires = [], [], []
    area = None
    for n, raw in enumerate(text.splitlines(), 1):
        where = f"{path}:{n}"
        t = _shell(raw, where)
        if not t:
            continue
        if head is None:
            if t[0] == "fkp" and len(t) > 1 and t[1] == "2":
                raise FkpError(where, "an fkp 2 layout is the old form: compile it again")
            if t[0] == "fkp" and len(t) == 2 and not t[1].isdigit():
                t = ["fkp", "3", t[1]]       # L5: the version left out is the current one
            if t[0] != "fkp" or len(t) not in (2, 3) or t[1] != "3":
                raise FkpError(where, "the first line must be: fkp 3 <name>")
            head = t[2] if len(t) == 3 else name
            node = Node(head or "layout")
            continue
        word = t[0]
        try:
            if word == "area":
                if area is not None:
                    raise FkpError(where, "area given twice")
                area = top_area_parse(t[1:], node, where)
            elif word == "inst":
                if len(t) < 7 or t[3] != "origin" or t[5] != "rot":
                    raise FkpError(where, "inst <path> <kind> origin x,y rot r "
                                          "[box x0,y0,x1,y1 | cells x,y x,y ...]")
                x, y = _pair(t[4], where)
                rec = InstRec(t[1], t[2], x, y, _int(t[6], where) % 4,
                              area_parse(t[7:], where))
                if rec.path in insts:
                    raise FkpError(where, f"{rec.path} given twice")
                insts[rec.path] = rec
            elif word == "net":
                if len(t) != 2:
                    raise FkpError(where, "net <path>")
                if t[1] in nets:
                    raise FkpError(where, f"net {t[1]} given twice")
                nets.append(t[1])
            elif word == "cover":
                if len(t) != 2:
                    raise FkpError(where, "cover <name>")
                if t[1] in covers:
                    raise FkpError(where, f"cover {t[1]} given twice")
                covers.append(t[1])
            elif word == "w":
                if len(t) != 5 or t[2] not in COLOURS:
                    raise FkpError(where, "w <net> red|green|copper <key> <key>")
                wires.append(WireRec(t[1], t[2], t[3], t[4]))
            elif word == "e":
                if len(t) < 4:
                    raise FkpError(where, "e <key> <name> <x>,<y> [DIR] [k=v ...]")
                e = _entity_of(t[1], t[2:], node, where)
                if e.key in ents:
                    raise FkpError(where, f"duplicate key {e.key}")
                ents[e.key] = e
            else:
                raise FkpError(where, f"unknown line {word!r}")
        except IndexError:
            raise FkpError(where, f"incomplete {word} line") from None
    if head is None:
        raise FkpError(path, "empty text: the first line must be: fkp 3 <name>")
    return Layout(name=head, node=node, entities=ents, insts=insts,
                  nets=tuple(sorted(nets, key=natural_key)),
                  covers=tuple(sorted(covers, key=natural_key)), wires=sort_wires(wires),
                  area=area)


def _entity_of(key, words, node, where) -> Entity:
    """``<name> <x>,<y> [DIR] [k=v ...]`` -> an entity of ``key`` in ``node``."""
    if len(words) < 2:
        raise FkpError(where, "an entity is <name> <x>,<y> [DIR] [k=v ...]")
    name = words[0]
    x, y = _pair(words[1], where)
    rest, d = words[2:], None
    if rest and rest[0] in _DIR:
        d, rest = _DIR[rest[0]], rest[1:]
    attrs = _kv(rest, where)
    return Entity(key, name, Piece(x, y, d, node), tuple(sorted(attrs.items())))


# -- writing ---------------------------------------------------------------------------------------

def record_lines(layout: Layout) -> list:
    """Every line except the entities, in canonical order."""
    out = [" ".join(["fkp", "3"] + ([_quote(layout.name)] if layout.name else []))]
    top = top_area_text(layout)
    if top:
        out.append(f"area {top}")
    for path in sorted(layout.insts, key=natural_key):
        r = layout.insts[path]
        line = ["inst", _quote(r.path), _quote(r.kind), "origin",
                f"{_cells.whole(r.x, 'an origin')},{_cells.whole(r.y, 'an origin')}",
                "rot", str(_cells.whole(r.rot, 'a turn') % 4)]          # G23: never rounded
        a = area_text(r.area)
        out.append(" ".join(line + ([a] if a else [])))
    for n in sorted(set(layout.nets), key=natural_key):
        out.append(f"net {_quote(n)}")
    for c in sorted(set(layout.covers), key=natural_key):
        out.append(f"cover {_quote(c)}")
    for w in sort_wires(layout.wires):
        out.append(f"w {_quote(w.net)} {w.colour} {_quote(w.a)} {_quote(w.b)}")
    return out


def entity_line(layout: Layout, e: Entity, key: bool = True, label: str | None = None) -> str:
    """One entity as its line: ``e <key> <name> <x>,<y> [DIR] [k=v ...]``, or without its ``e``
    and key (``key=False``), with a leading ``<label>:`` when one is given."""
    x, y = e.piece.xy(layout.node)
    d = e.piece.dir(layout.node)
    parts = ["e", _quote(e.key)] if key else ([f"{label}:"] if label else [])
    parts += [_quote(e.name), f"{x},{y}"]
    if d is not None and d % 16:
        parts.append(DIR_NAMES[d % 16])
    return " ".join(parts + _kv_text(e.attrs, first=("recipe", "net", "ug")))


def dumps(layout: Layout, catalog=None) -> str:
    """A ``Layout`` -> its canonical text. With a catalog it is the writer: it refuses a layout
    that breaks an invariant (I1) by raising ``InvariantError``."""
    if catalog is not None:
        from .invariants import invariants, InvariantError
        found = invariants(layout, catalog)
        if found:
            raise InvariantError(found)
    lines = record_lines(layout)
    for k in sorted(layout.entities, key=natural_key):
        lines.append(entity_line(layout, layout.entities[k]))
    return "\n".join(lines) + "\n"


def load(path: str, design=None) -> Layout:
    """A ``.fkp`` file -> a ``Layout``. With ``design`` the layout stands in the design's root
    (its origin is the design's origin), so every step that takes (design, layout) reads it."""
    from . import made
    with open(path, encoding="utf-8") as f:
        text = f.read()
    got = loads(text, path=path)
    came = made.parse(text, os.path.dirname(os.path.abspath(path)))
    if came is not None:
        made.note(got.node, came)               # L6: written again, it says so again
    if design is not None:
        from .ops import stand_in
        got = stand_in(design, got)
    return got


def save(layout: Layout, path: str, catalog) -> str:
    """Write a layout's canonical text. The only writer of a ``.fkp`` file (I1)."""
    text = dumps(layout, catalog)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return path


# -- entity lines ----------------------------------------------------------------------------------

def parse_entity_line(line: str, node, key: str | None = None, where: str = "<line>"):
    """An entity line -> (label or None, Entity in ``node``). The entity's key is ``key`` when
    given, else its label, else ""."""
    t = _shell(line, where)
    label = None
    if t and t[0].endswith(":") and _LABEL.fullmatch(t[0][:-1]):
        label, t = t[0][:-1], t[1:]
    if not t:
        raise FkpError(where, "an entity line is [label:] <name> <x>,<y> [DIR] [k=v ...]")
    return label, _entity_of(key if key is not None else (label or ""), t, node, where)


def parse_entity_list(text: str, node, path: str = "<entities>") -> list:
    """A whole entity-list file -> [(label or None, Entity)] in file order. An entity's key is
    its label, or its ordinal among the file's entities."""
    out, seen = [], set()
    for n, raw in enumerate(text.splitlines(), 1):
        where = f"{path}:{n}"
        if not _shell(raw, where):
            continue
        label, e = parse_entity_line(raw, node, key="", where=where)
        key = label or str(len(out) + 1)
        if key in seen:
            raise FkpError(where, f"duplicate label {key}")
        seen.add(key)
        out.append((label, Entity(key, e.name, e.piece, e.attrs)))
    return out


def entity_list_text(layout: Layout, entities) -> str:
    """Entities as an entity-list file: each an ``Entity`` (labelled by the last part of its
    key when that reads as a label) or a ``(label, Entity)`` pair; one line each, in the order
    given."""
    lines = []
    for item in entities:
        if isinstance(item, Entity):
            local = item.key.rsplit("/", 1)[-1]
            label, e = (local if _LABEL.fullmatch(local) else None), item
        else:
            label, e = item
        lines.append(entity_line(layout, e, key=False, label=label))
    return "\n".join(lines) + ("\n" if lines else "")


# TEST: L1 a layout lists every entity with key, name, origin cell, direction and attributes
# TEST: L3 loads(dumps(x)) and x have the same text, and dumps(loads(t)) == t for canonical t
# TEST: G18 an entity line read in a node and written back is the same line
# TEST: I1 a text with a duplicate key, an unknown line or a bad number is refused with its line
