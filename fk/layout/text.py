"""The canonical ``.fkp`` text of a layout, and the entity line (L1, L3, G5).

    fkp 3 <name>                                        the first line
    inst <path> <kind> origin <x>,<y> rot <r> [box <x0>,<y0>,<x1>,<y1> | shape <x>,<y> ...]
    net <path>
    cover <name>
    w <net> red|green|copper <key>[.<connector>] <key>[.<connector>]
    e <key> <name> <x>,<y> [<DIR>] [k=v ...]            one entity: origin cell, direction

Every number is a whole cell (G1). A direction is ``N``, ``NNE`` ... ``NNW``; north is left
out. The canonical form is the header, then the ``inst``, ``net`` and ``cover`` lines by name,
the ``w`` lines sorted, then the ``e`` lines in natural key order; comments are dropped.
``dumps(loads(t)) == t`` for canonical ``t`` (L3). A value with whitespace, a quote, a backslash
or ``#`` is written in shell-style single quotes.

An **entity line** without its ``e`` and key (``<name> <x>,<y> [<DIR>] [k=v ...]``, with an
optional leading ``<label>:``) is how a seed (S4), ``fk seeds`` (S5) and a Literal's entity
list (M27) write an entity: the same reader and writer serve all three (G18).
"""
from __future__ import annotations

from .record import Layout, Entity

__all__ = ["FkpError", "loads", "dumps", "load", "save", "entity_line", "parse_entity_line",
           "natural_key", "DIR_NAMES"]

DIR_NAMES = ("N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW",
             "NW", "NNW")


class FkpError(ValueError):
    """A layout line that does not parse (I1)."""


def natural_key(key: str):
    """Sort key that orders ``a/2`` before ``a/10``."""
    import re
    return [int(p) if p.isdigit() else p for p in re.split(r"(\d+)", key)]


def loads(text: str, name: str = "") -> Layout:
    """``.fkp`` text -> a ``Layout`` in a fresh node."""
    # STUB: the prototype's fkp.loads, for the lines above
    raise NotImplementedError


def dumps(layout: Layout, catalog=None) -> str:
    """A ``Layout`` -> its canonical text. With a catalog it is the writer: it refuses a layout
    that breaks an invariant (I1) by raising ``InvariantError``."""
    # STUB: the prototype's fkp.dumps
    # TEST: L3 loads(dumps(x)) == x and dumps(loads(t)) == t for canonical t
    raise NotImplementedError


def load(path: str) -> Layout:
    with open(path, encoding="utf-8") as f:
        return loads(f.read())


def save(layout: Layout, path: str, catalog) -> str:
    """Write a layout's canonical text. The only writer of a ``.fkp`` file (I1)."""
    text = dumps(layout, catalog)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return path


def entity_line(layout: Layout, e: Entity, key: bool = True) -> str:
    """One entity as its line."""
    # STUB
    raise NotImplementedError


def parse_entity_line(line: str, node, key: str | None = None):
    """An entity line -> (label or None, Entity in ``node``)."""
    # STUB
    raise NotImplementedError
