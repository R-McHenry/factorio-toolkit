"""The layout record: a compile's output, listing every entity (L1, L2, S1, G18, G24).

A ``Layout`` has its own coordinate system (``Layout.node``); every entity is a ``Piece`` in it
(an origin cell and a direction, G18), whatever the entity belongs to (G24).

**Keys** (L2). An entity's key is ``<owner>/<local>``. The owner is one of:

- an instance path (``mall/gears``): an entity of that instance's Literal, the player's;
- ``~<net>`` (``~mall/iron``): a route piece of that net; two nets on one belt are
  ``~a|b`` (left lane | right lane);
- ``+<cover>`` (``+power``, ``+robots``, ``+beacons``, or a name the script gave): an entity of
  a cover;
- ``=<wire>``: a pole placed to carry a wire that was too long (Y9).

A layout matches a game by cell and name, never by the game's unit numbers (L2).

**Owners of route pieces** (S1). Every route piece has exactly one owner, the toolkit or the
player: the attribute ``own=player`` marks the player's (a seed, a piece of a held route, a
patched piece: S4, S5, S7); a route piece without it is the toolkit's.

**Attributes** are text to text: ``recipe``, ``net`` (a carrier's net: ``iron``, or lanes
``iron|copper``), ``ug`` (an underground's end: ``in`` or ``out``), ``own``, ``host`` (the net
whose belt a rider rides, H2), ``power`` (a pole's power net id, M26), ``patch`` (the patch that
set it, B14), and the game's blueprint fields as the codec names them.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field

from ..geom import Node, Piece
from ..geom import cells as _cells

__all__ = ["TOOLKIT", "PLAYER", "Entity", "InstRec", "WireRec", "Layout", "key_owner",
           "owner_kind", "net_owner", "cover_owner"]

TOOLKIT, PLAYER = "toolkit", "player"


def key_owner(key: str) -> str:
    """The owner part of a key."""
    return key.rsplit("/", 1)[0] if "/" in key else ""


def owner_kind(owner: str) -> str:
    """``net``, ``cover``, ``wire`` or ``instance``."""
    return {"~": "net", "+": "cover", "=": "wire"}.get(owner[:1], "instance")


def net_owner(net: str) -> str:
    return "~" + net


def cover_owner(cover: str) -> str:
    return "+" + cover


@dataclass(frozen=True)
class Entity:
    """One entity (L1): its key, its name, its origin cell and direction, its attributes."""
    key: str
    name: str
    piece: Piece
    attrs: tuple = ()               # ((name, value), ...), sorted by name

    def attr(self, name, default=None):
        for k, v in self.attrs:
            if k == name:
                return v
        return default

    def with_attrs(self, **changes) -> "Entity":
        d = dict(self.attrs)
        for k, v in changes.items():
            if v is None:
                d.pop(k, None)
            else:
                d[k] = str(v)
        return Entity(self.key, self.name, self.piece, tuple(sorted(d.items())))

    @property
    def owner(self) -> str:
        return key_owner(self.key)

    @property
    def owned_by(self) -> str:
        """Who owns a route piece (S1): the player or the toolkit. Every entity of an instance is
        the player's (S3)."""
        if owner_kind(self.owner) == "instance":
            return PLAYER
        return PLAYER if self.attr("own") == PLAYER else TOOLKIT


@dataclass(frozen=True)
class InstRec:
    """An instance in a layout: its path, where its origin stands in the layout, and its area in
    its own cells (I1: an entity outside its module's area)."""
    path: str
    kind: str
    x: int
    y: int
    rot: int = 0
    # a box tuple (x0, y0, x1, y1), a shape as the sorted tuple of every (x, y) cell it holds
    # (never its vertices: elaborate writes cells and the reader reads cells), or None
    area: object = None


@dataclass(frozen=True)
class WireRec:
    """One wire segment between two entities of the layout (Y9, Y13): a circuit wire of a wire
    net, or a copper wire. ``a`` and ``b`` are entity keys, maybe with a connector
    (``key.in``); the two ends are in natural key order."""
    net: str                        # the wire net's path; for copper, the power net id as text
    colour: str                     # "red" | "green" | "copper"
    a: str
    b: str


@dataclass(frozen=True, eq=False)
class Layout:
    """A layout: every entity, with what its keys resolve against.

    A value: every change returns a new ``Layout`` and leaves this one as it was (B19).
    """
    name: str = ""
    node: Node | None = None
    entities: object = field(default_factory=dict)     # key -> Entity
    insts: object = field(default_factory=dict)        # path -> InstRec
    nets: tuple = ()                                   # net paths its keys may name
    covers: tuple = ()                                 # cover names its keys may name
    wires: tuple = ()                                  # (WireRec, ...), canonical order
    #: the design's own area (M13, I1): a ``Box`` or ``Cells`` of fk.geom, a value of its own
    #: node (read it with ``.in_(layout.node)``); None: unstated. Every entity stands in it.
    area: object = None

    # -- reading -------------------------------------------------------------------------------

    def xy(self, e: Entity):
        return e.piece.xy(self.node)

    def dir(self, e: Entity):
        return e.piece.dir(self.node)

    def cells(self, catalog, e: Entity):
        """The cells an entity occupies, in this layout's system (G12)."""
        return catalog.cells(e.name, e.piece.xy(self.node), e.piece.dir(self.node))

    def at(self, catalog, cell):
        """The entity standing on a cell, or None."""
        idx = self.__dict__.get("_index")
        if idx is None:
            idx = {}
            for e in self.entities.values():
                for c in self.cells(catalog, e):
                    idx.setdefault(c, e)
            object.__setattr__(self, "_index", idx)      # a cache of this value, not a field
        return idx.get((_cells.whole(cell[0]), _cells.whole(cell[1])))     # G23: never rounded

    def box(self, catalog):
        """The box holding every entity's cells (V5); None for an empty layout."""
        b = None
        for e in self.entities.values():
            eb = catalog.box(e.name, e.piece.xy(self.node), e.piece.dir(self.node))
            b = eb if b is None else (min(b[0], eb[0]), min(b[1], eb[1]),
                                      max(b[2], eb[2]), max(b[3], eb[3]))
        return b

    def entity(self, key, name, x, y, d=None, attrs=()) -> Entity:
        """An entity of this layout from plain numbers: its origin cell and direction, read as
        this layout's (G22). It is not added."""
        if isinstance(attrs, dict):
            # an attribute is text (L2): a value that is none is its JSON, as a file has it
            attrs = tuple(sorted((k, v if isinstance(v, str) else json.dumps(
                v, sort_keys=True, separators=(",", ":"), ensure_ascii=False))
                for k, v in attrs.items()))
        return Entity(key, name, Piece(x, y, d, self.node), tuple(attrs))

    def owned(self, owner: str) -> tuple:
        """The entities of one owner, in key order."""
        return tuple(e for k, e in sorted(self.entities.items()) if e.owner == owner)

    def route_of(self, net: str) -> tuple:
        """The route pieces of a net: the entities of ``~net`` and of every shared owner that
        names it (``~a|net``)."""
        out = []
        for k, e in sorted(self.entities.items()):
            o = e.owner
            if o.startswith("~") and net in o[1:].replace("+", "|").split("|"):
                out.append(e)
        return tuple(out)

    # -- changing: each returns a new Layout ----------------------------------------------------

    def with_entities(self, add=(), remove=()) -> "Layout":
        gone = set(remove)                      # once: a set per key made this quadratic
        ents = {k: e for k, e in self.entities.items() if k not in gone}
        for e in add:
            ents[e.key] = e
        return self._replace(entities=ents)

    def without_owner(self, owner: str) -> "Layout":
        return self._replace(entities={k: e for k, e in self.entities.items() if e.owner != owner})

    def _replace(self, **fields) -> "Layout":
        import dataclasses
        return dataclasses.replace(self, **fields)

# TEST: L1 a layout lists every entity with key, name, origin cell, direction and attributes
# TEST: L2 every key is <owner>/<local>; no record holds a game unit number
# TEST: S1 every route piece is the toolkit's or the player's, never both or neither
