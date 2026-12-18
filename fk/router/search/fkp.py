"""fkcore.fkp: the layout record (.fkp 2) for a factory or a surface.

    fkp 2 factory <name> | fkp 2 surface <name>        the first line
    box <x0>,<y0> <x1>,<y1>                             a factory's frame: its first and last
                                                        cells about its origin (SPEC G3)
    inst <path> <Kind> [k=v ...] origin <x>,<y> rot <r> sig <sig>
                                                        an instance: the layout's cell its own
                                                        cell (0, 0) stands on, and its turn
                                                        about that cell (SPEC G8, G9)
    cover <name> <kind> [k=v ...]                       a coverage object (power, robots)
    plot <factory> origin <x>,<y> rot <r> box <x0>,<y0> <x1>,<y1> [k=v ...]
                                                        a placed factory: the surface's cell
                                                        its cell (0, 0) stands on, its turn
                                                        about it, and its area, a box in the
                                                        factory's own cells about that origin
    port <inst>.<name> at <x>,<y> dir <DIR> lane <L|R|LR> items <A>[,<B>][,..][|<C>...]
    claim <name> box <x0>,<y0> <x1>,<y1> [until <tick>] ["reason"]    its first and last cells
    mark <actor@tick> tiles <x>,<y> ... [until <tick>]
    wire <name> red|green                               a wire net (2.0, circuits)
    net <name>                                          a net of the whole a piece is cut from
    w <net> red|green <key>[.in|.out] <key>[.in|.out]  one circuit wire between two entities
    e <key> <prototype> <x>,<y> [<DIR>] [k=v ...]       one entity: its origin cell (SPEC G11)
                                                        and its direction, N, NNE, NE ... NNW

Every number is a whole cell (SPEC part 2). An entity is an origin cell and a direction (G18),
held as a ``transform.Piece`` in its layout's node: ``lay.xy(e)`` and ``lay.dir(e)`` read the
numbers, ``lay.cells(cat, e)`` the cells it occupies, and a record of another layout read this
way is a ``Mismatch``. The text holds plain numbers; :func:`loads` binds them to the layout's
node and :func:`dumps` reads them out by it. An ``fkp 1`` file holds game centres and is
refused, as is an ``inst`` or ``plot`` line placed ``at`` a corner: an instance and a plot are
placed by their origin (:meth:`Inst.transform`, :meth:`Plot.transform`). A ``size WxH`` line (a
frame or a plot's area as columns and rows, before no-size) is refused with the ``box`` to write.

A key is ``<owner>/<local>``; the owner is an inst path, ``~<net>`` or a cover name. The
canonical form (what :func:`dumps` writes) is the header, ``box``, then the records by kind and
name, then the ``e`` lines in natural key order; comments are dropped, because the .fkp is
tool-written. ``loads(dumps(x)) == x`` and ``dumps(loads(t)) == t`` for canonical ``t``.
A ``k=v`` value with whitespace, a quote, a backslash or ``#`` in it (a Literal's ``config=`` JSON)
is written in shell-style single quotes, and a line is read the shell way, so a quoted ``#`` is
data, not a comment.

Circuits (2.0, drafts\\reactor-1.1\\CIRCUITS-1.1.md §3): a ``wire`` line is a wire net, a ``w``
line one physical wire of it between two entities of the layout (``.in`` / ``.out`` name a
combinator's input or output connectors; without, a red wire takes connector 1 and a green one
2). The entity
lines carry the settings (``if=``, ``logistic=``, ``read=``, ``filter=``, ``signals=``: see
``fkcore.codec``). Copper wires are not recorded: the codec derives them. The ``w`` lines are
canonical with their two ends in natural key order, sorted by net and ends.

A carrier's ``net=`` (2.0, CORE-V2.md "Nets, carriers and the record": a net is one lane) is one
net, ``iron``, on whichever lanes its items fall (every V1 layout reads as before), or a belt's two
lanes, ``iron|copper`` (``iron`` on the left lane looking downstream, ``copper`` on the right),
``iron|`` or ``|copper`` for one lane only, and ``ore+fuel|`` for two nets on one lane. An
inserter, a pipe or a pump has no lanes: ``ore+fuel`` is two nets through one inserter into its
one target. :func:`net_names` and :func:`net_lanes` read it, :func:`pair_net` and :func:`hand_net`
write it; a ``~<net>`` owner may name such a carrier's nets (``~ore|fuel``: the route of two nets
that share a belt).

A **piece** cut from a placed whole (5.0.22: ``stage.settings_of``, a make script's own cut) may
hold a ``~<net>`` owner's row whose net no carrier of the piece carries: a branch onto a lane pair
(``~coal|ore/rb0 net=ore``) whose trunk, the carrier of ``coal``, stands in another piece. A
``net <name>`` line records such a net: the cut found a carrier of it in the whole, so the owner
resolves against the whole, not the piece. A name no line and no carrier gives still fails.

A sealed module's **port tile** is a record of its own (2.0.41, PLAN-GLOBAL phase A):

    port rib.iron at 0,4 dir E lane L items iron-plate
    port both.plate at 19,5 dir E lane LR items iron-plate|iron-plate
    port burn.feed at 6,9 dir N lane LR items iron-ore|coal

``<inst>.<name>`` names the port (the instance path, then the port's name), ``at`` the tile **in
the module's own cells** (about its origin, whatever the parent does with it), ``dir``
the port carrier's direction in that frame, ``lane`` the lane(s) the port occupies (one, or ``LR``
for both lanes) and ``items`` what it carries (``|`` splits a pair's left and right lane, ``,``
several items on one lane). The compile writes it when it chooses the tile, and a recompile reads it
back, so a parent change never moves a port: the tile is kept like a committed route, and the
module's own routes with it. A pinned port (``@w4``) whose record disagrees is a ``port`` line,
and the pin wins.

:func:`invariants` lists what makes a layout malformed: two entities on a tile, an entity outside
the factory's box, an owner that does not resolve, a carrier with no net, a net written with a
comma, more than two lanes, or lanes on a carrier that has none. The writer (:func:`dumps` with
``cat``) refuses a layout that has any. Pure, stdlib only.
"""
from __future__ import annotations

import functools
import re
import shlex
from dataclasses import dataclass, field

from fk.geom import cells as _cells
from fk.geom import transform as _transform
from fk.geom.transform import Mismatch, Node, Piece

__all__ = ["FkpError", "InvariantError", "Entity", "Inst", "Cover", "Plot", "PortRec", "Claim",
           "Mark", "WireNet", "Wire", "Layout", "DIRS", "CARRIER_TYPES", "LANE_TYPES", "COLOURS",
           "natural_key", "net_names", "net_lanes", "pair_net", "hand_net", "map_nets"]

DIRS = ("N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
        "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW")
_DIR = {d: i for i, d in enumerate(DIRS)}


CARRIER_TYPES = frozenset({"transport-belt", "underground-belt", "splitter", "inserter", "pipe",
                           "pipe-to-ground", "pump", "loader", "loader-1x1", "linked-belt"})
#: the colours of a `w` wire: a circuit wire, or (2.1) a copper line between power domains (a
#: pole spanning tree inside a domain stays the codec's, derived)
COLOURS = ("red", "green", "copper")      # copper (2.1): a copper line between power domains
#: the connector a ``w`` end may name: a combinator's input or output side
_PORTS = ("in", "out", "left", "right")   # a combinator's sides; a power switch's (2.1)
#: The carriers with two lanes, whose ``net=`` may name a net per lane (``iron|copper``).
LANE_TYPES = frozenset({"transport-belt", "underground-belt", "splitter", "loader", "loader-1x1",
                        "linked-belt"})
#: 2.1.31: rail pieces overlap where they meet (a curve's ends lie on the straights of a
#: junction), as the game builds them, so a tile two rails share is no clash
RAILS = frozenset({"straight-rail", "curved-rail-a", "curved-rail-b", "half-diagonal-rail",
                   "legacy-straight-rail", "legacy-curved-rail", "elevated-straight-rail",
                   "elevated-curved-rail-a", "elevated-curved-rail-b",
                   "elevated-half-diagonal-rail"})


def rails_share(a, b):
    """Two entity names that may stand on one tile: both rail pieces."""
    return a in RAILS and b in RAILS


# -- a carrier's nets (2.0: a net is one lane) ----------------------------------------------------
def net_names(net):
    """Every net a ``net=`` names, in order and once each: ``iron|copper`` -> [iron, copper]."""
    return list(_net_names(net or ""))


@functools.lru_cache(maxsize=1 << 16)
def _net_names(net):
    out = []
    for part in re.split(r"[|+]", net):
        if part and part not in out:
            out.append(part)
    return tuple(out)


def net_lanes(net):
    """``{"L": [nets], "R": [nets]}`` of a ``net=`` written with lanes (``iron|copper``, ``iron|``),
    None for one written without (``iron``: V1, on whichever lanes its items fall)."""
    if not net or "|" not in net:
        return None
    left, right = net.split("|", 1)
    return {"L": [p for p in left.split("+") if p], "R": [p for p in right.split("+") if p]}


def pair_net(left, right):
    """The ``net=`` of a belt with ``left`` on its left lane and ``right`` on its right."""
    return f"{left}|{right}"


def hand_net(net):
    """The ``net=`` of a carrier without lanes (an inserter) that carries what ``net`` does:
    ``ore|fuel`` -> ``ore+fuel``."""
    return "+".join(net_names(net)) if net else net


def map_nets(net, fn):
    """``net`` with every name turned by ``fn``, its lanes kept: the surface's ``<factory>/<net>``
    of ``ore|fuel`` is ``main/ore|main/fuel``."""
    if not net:
        return net
    return re.sub(r"[^|+]+", lambda m: fn(m.group()), net)


class FkpError(ValueError):
    def __init__(self, where, msg):
        super().__init__(f"{where}: {msg}")
        self.where, self.msg = where, msg


class InvariantError(ValueError):
    def __init__(self, problems):
        super().__init__("refusing to write a malformed layout:\n  " + "\n  ".join(problems))
        self.problems = problems


@dataclass
class Entity:
    """One entity: its key, its prototype, its origin cell and direction (``piece``, in the
    node of the layout it stands in) and its settings. ``Layout.entity`` makes one from plain
    numbers."""
    key: str
    name: str
    piece: Piece
    attrs: dict = field(default_factory=dict)       # recipe, net, ug, ... -> str

    def __post_init__(self):
        if type(self.piece) is not Piece:
            raise Mismatch(f"{self.key}: an entity stands at a Piece (node.piece(x, y, d)), got "
                           f"{self.piece!r}")

    @property
    def node(self):
        return self.piece.node


    def row(self, node):
        """(key, name, x, y, dir, attrs): the record as plain values, read as ``node``'s."""
        x, y = self.piece.xy(node)
        return (self.key, self.name, x, y, self.piece.dir(node), dict(self.attrs))


@dataclass
class Inst:
    """A placed instance. ``(x, y)`` is its origin: the layout's cell its own cell (0, 0)
    stands on; ``rot`` its quarter turns clockwise about that cell (SPEC G8, G9)."""
    path: str
    kind: str
    params: dict
    x: int
    y: int
    rot: int
    sig: str

    def transform(self) -> _transform.Transform:
        """Its own cells -> the layout's: ``transform().cell(cx, cy)``."""
        return _transform.Transform(self.x, self.y, self.rot)


@dataclass
class Cover:
    name: str
    kind: str
    params: dict


@dataclass
class Plot:
    """A placed factory. ``(x, y)`` is its origin: the surface's cell the factory's cell (0, 0)
    stands on; ``rot`` its quarter turns clockwise about that cell (SPEC G8, G17). ``area`` is
    the factory frame the plot holds: a box (x0, y0, x1, y1), first and last cells in the
    factory's own cells about that origin."""
    factory: str
    x: int
    y: int
    rot: int
    area: tuple
    params: dict = field(default_factory=dict)


@dataclass
class PortRec:
    """A sealed module's port tile, recorded (2.0.41, PLAN-GLOBAL phase A): the tile the compile
    chose **in the module's own frame**, its direction there, the lane(s) it occupies and what it
    carries. Kept like a committed route: a recompile reads the tile back, so a parent change never
    moves a port."""
    key: str                                      # "<inst>.<name>"
    x: int
    y: int
    dir: int                                      # the port carrier's direction, own frame
    lane: str                                     # "L" | "R" | "LR"
    items: str                                    # "iron-plate", "iron-ore|coal", "a,b"


@dataclass
class Claim:
    """A claimed box: its first cell (x0, y0) and its last (x1, y1)."""
    name: str
    x0: int
    y0: int
    x1: int
    y1: int
    until: int | None = None
    reason: str = ""


@dataclass
class Mark:
    name: str                                     # actor@tick
    tiles: list                                   # [(x, y)]
    until: int | None = None


@dataclass
class WireNet:
    name: str
    colour: str                                   # "red" | "green"


@dataclass(frozen=True)
class Wire:
    net: str
    colour: str
    a: str                                        # an entity key, maybe with ".in" / ".out"
    b: str


@dataclass(eq=False)
class Layout:
    level: str                                    # "factory" | "surface"
    name: str
    #: a factory's frame, factories only: a box (x0, y0, x1, y1), its first and last cells about
    #: the factory's origin (an instance may stand behind the origin)
    box: tuple | None = None
    insts: dict = field(default_factory=dict)
    covers: dict = field(default_factory=dict)
    plots: dict = field(default_factory=dict)
    claims: dict = field(default_factory=dict)
    marks: dict = field(default_factory=dict)
    entities: dict = field(default_factory=dict)  # key -> Entity
    wirenets: dict = field(default_factory=dict)  # name -> WireNet (2.0, circuits)
    wires: list = field(default_factory=list)     # [Wire], canonical
    ports: dict = field(default_factory=dict)     # "<inst>.<name>" -> PortRec (2.0.41)
    nets: list = field(default_factory=list)      # 5.0.22: nets of the whole a piece is cut from
    #: the layout's coordinate system: every entity's piece is in it. A copy keeps it
    node: Node = None

    def __post_init__(self):
        if self.node is None:
            self.node = Node(self.name)


    # the entities' numbers, read as this layout's
    def entity(self, key, name, x, y, d=None, attrs=None) -> Entity:
        """An entity of this layout from plain numbers: its origin cell and direction. It is
        not added."""
        return Entity(key, name, Piece(x, y, d, self.node), {} if attrs is None else attrs)


    def __eq__(self, other):
        """The same record: every field but the node, the entities by their plain values."""
        if type(other) is not type(self):
            return NotImplemented
        names = ("level", "name", "insts", "covers", "plots", "claims", "marks",
                 "wirenets", "wires", "ports", "nets")
        return (all(getattr(self, n) == getattr(other, n) for n in names)
                and (None if self.box is None else tuple(self.box))
                == (None if other.box is None else tuple(other.box))
                and self.rows() == other.rows())

    __hash__ = None

    def add(self, e: Entity):
        if e.key in self.entities:
            raise FkpError(e.key, "duplicate key")
        self.entities[self._own(e).key] = e
        return e

    def copy(self, **changes):
        """A copy with ``changes`` applied, every record travelling with it: a step that writes a
        new layout (route, hands, tiers, unfold) keeps the port tiles (2.0.41)."""
        fields = dict(level=self.level, name=self.name, box=self.box,
                      insts=dict(self.insts),
                      covers=dict(self.covers), plots=dict(self.plots),
                      claims=dict(self.claims), marks=dict(self.marks),
                      entities=dict(self.entities), wirenets=dict(self.wirenets),
                      wires=list(self.wires), ports=dict(self.ports), nets=list(self.nets),
                      node=self.node)
        fields.update(changes)
        return type(self)(**fields)


# -- formatting -----------------------------------------------------------------------------------


#: The lanes a port record may name: one, or both of a belt end's two (2.0.41).
PORT_LANES = ("L", "R", "LR")


_PLAIN = re.compile(r"[^\s'\"\\#]*")


def natural_key(s):
    return list(_natural_key(s))


@functools.lru_cache(maxsize=1 << 17)
def _natural_key(s):
    # 2.1.28: remembered; route's patches sorted ~700k keys on the 20261030-2352 world
    return tuple(int(t) if t.isdigit() else t for t in re.split(r"(\d+)", s))


# -- parse ----------------------------------------------------------------------------------------


# -- write ----------------------------------------------------------------------------------------


# -- invariants -----------------------------------------------------------------------------------


