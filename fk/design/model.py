"""The design as data: what ``elaborate`` returns and every later step reads (B8: the netlist).

Everything here is a frozen value (B13, B19). A script changes a design by building a new one
(``fk.design.edit``); what it changes is the player's (B12, S1).

**Paths** (M3). An instance's path is its name after the names of the instances it stands
inside, joined with ``/``: ``mall/gears/s/3``. A port's is ``<instance path>.<port>``; a port of
the top level is ``.<port>``. A net's is ``<instance path>/<net>`` for a net written inside a
module and ``<net>`` at the top level. A Stack's cell k is ``<stack path>/<k>``. Paths are
stable across compiles: they come from names in the source, never from positions or counts.

**Coordinate systems** (G21, G24). ``Design.root`` is the design's own system; every instance
has a child ``Node`` named by its path. An instance's area and a port's edge or cells are values
in the instance's node; the entities of ``Design.layout`` are in the layout's own node, which is
the design's. What a thing belongs to is not its system.

**The flat design** (J7). ``Design.layout`` holds every entity of every Literal, placed.
``Design.resolved(port)`` gives a port's cells or edge in the design's system. The judge and the
router read those; module boundaries change nothing they find except where a unit is asked for,
and at a Literal behind ports, which the judge reads at the ports (``fk.judge.flat.shut``).

**Free data** (M30). ``data`` fields are handed to the make script and given no meaning. They
are left out of every content key (``fk.compile.content``), so a change to ``data`` alone changes
no step's result (U2).
"""
from __future__ import annotations

from dataclasses import dataclass, field

from ..geom import Node, Transform, Edge, Box, Cells
from ..report import Result, Frozen

__all__ = ["NOKEY", "Instance", "Port", "Connection", "Net", "PowerNet", "Signal", "WireEnd",
           "WireNet", "Setting", "Seed", "Design", "DRIVER", "CONSUMER", "EDGE", "CELL", "WIRE",
           "POWER", "MODULE", "STACK", "LITERAL", "RailPort", "Track"]

#: field metadata: left out of content keys (M30, U2)
NOKEY = {"key": False}
_EMPTY = Frozen({})

DRIVER, CONSUMER = "driver", "consumer"            # N1
EDGE, CELL, WIRE, POWER = "edge", "cell", "wire", "power"   # the four kinds of port (M16-M19)
MODULE, STACK, LITERAL = "module", "stack", "literal"       # the three kinds of instance (M6)


@dataclass(frozen=True)
class Instance:
    """One instance (M5): a kind, its parameters, its origin cell and its turn."""
    path: str
    kind: str                       # MODULE | STACK | LITERAL
    of: str                         # the module's name; a Stack's cell module; a Literal's file
    params: tuple = ()              # ((name, value), ...) as they came to (M12)
    parent: str | None = None       # the path of the instance it stands inside; None at the top
    at: Transform = Transform()     # @(x, y, rot r) in the parent (G8)
    area: object = None             # Box or Cells in the instance's own node (G25); None: unstated
    line: int = 0
    file: str = field(default="", metadata=NOKEY)   # where it was written: in no content key (U1)
    data: object = field(default=_EMPTY, metadata=NOKEY, compare=False)
    buffer: bool = False            # M32: a buffer, at whose ports the flow is cut


@dataclass(frozen=True)
class Port:
    """Where a module meets what is outside it (M14, M16-M20).

    - ``EDGE``: ``edge`` is the edge of one of the module's cells (G13), or None with ``side``
      (and maybe ``lane``) for an unpinned port (G14), whose edge the router chooses.
    - ``CELL``: ``cells`` is a set of the module's cells; an inserter outside takes from one or
      drops into one (M17).
    - ``WIRE``: ``entity`` and ``connector`` name a connector of the module's Literal (M18).
    - ``POWER``: every module has one, written or not (M19); a switch has two, each a copper
      connector on a named entity.

    ``way`` is the port's own word, ``in`` or ``out`` (G15). ``items`` is what it carries: one
    tuple of items for each lane it names. ``rate`` is the port's own ask in items per second
    (A5, M20): written, or taken from the machine the port stands on (``machine`` is that
    entity's key in ``Design.layout``), or None.
    """
    path: str
    kind: str
    instance: str = ""
    name: str = ""
    way: str | None = None
    items: tuple = ()
    edge: Edge | None = None
    side: str | None = None
    lane: str | None = None
    cells: Cells | None = None
    entity: str | None = None
    connector: str | None = None
    rate: float | None = None
    rate_written: bool = False
    machine: str | None = None
    fluid: bool = False
    line: int = 0
    data: object = field(default=_EMPTY, metadata=NOKEY, compare=False)


@dataclass(frozen=True)
class Connection:
    """One place where a net meets a port (N1): a driver or a consumer, its items and what was
    written about its ask (A5, A6). The figure itself is the ask table's (A3), not this."""
    port: str                       # a port path
    role: str                       # DRIVER | CONSUMER
    items: tuple = ()
    rate: float | None = None       # rate= as written, items per second; None: by policy (A6)
    intermittent: bool = False      # A6, M25
    duty: float | None = None       # A2
    line: int = 0


@dataclass(frozen=True)
class Net:
    """A named set of connections that items or fluid must travel between (N1, M23).

    A net written inside a module joins that module's own ports from the inside and its
    children's ports from the outside; ``scope`` is that module instance's path ("" at the top).
    Nets that meet at a port are joined into one net for the judge (J7); ``joined`` names the
    whole, and is the net's own path when it meets nothing.
    """
    path: str
    scope: str = ""
    connections: tuple = ()         # (Connection, ...)
    reach: str | None = None        # N3; None: every driver reaches every consumer
    hold: bool = False              # S5
    limited: bool = False           # M24
    fluid: bool = False             # N5
    joined: str = ""
    owner: str = "source"           # "source" | "script" (B12)
    line: int = 0
    data: object = field(default=_EMPTY, metadata=NOKEY, compare=False)
    limit: str | None = None        # N8: the text of `limited "TEXT"`
    sushi: bool = False             # N7: the joined net has more than one item

    def drivers(self):
        return tuple(c for c in self.connections if c.role == DRIVER)

    def consumers(self):
        return tuple(c for c in self.connections if c.role == CONSUMER)


@dataclass(frozen=True)
class PowerNet:
    """A power net id and the power ports in it (M26). Two things are electrically apart exactly
    when their ids differ. ``switch`` is the switch port the net was written to reach, if any."""
    id: int
    name: str
    ports: tuple = ()               # power port paths
    switch: str | None = None


@dataclass(frozen=True)
class Signal:
    """A signal of the design and the game signal it came to (Y1, Y2)."""
    name: str
    game: str | None = None         # None until assigned
    pinned: bool = False
    scope: str = ""
    line: int = 0


@dataclass(frozen=True)
class WireEnd:
    """One end of a wire, resolved (Y4): an entity key of ``Design.layout`` and its connector."""
    entity: str
    connector: str = ""
    via: str | None = None          # the wire port path it was reached through (M18)


@dataclass(frozen=True)
class WireNet:
    """One wire network of one colour (Y3), after wires that meet at wire ports are joined."""
    path: str
    colour: str                     # "red" | "green"
    drivers: tuple = ()             # (WireEnd, ...)
    readers: tuple = ()
    line: int = 0


@dataclass(frozen=True)
class Setting:
    """``set ENTITY: field = value`` after parameters and signal names are put in (M28, Y8, R4).
    It is already on the entity in ``Design.layout``; this is the record of where it came from."""
    entity: str                     # an entity key
    field: str
    value: object
    line: int = 0


@dataclass(frozen=True)
class RailPort:
    """Where the track crosses the edge of a module (RL5). ``tracks`` is ((lane, way, (Edge, Edge)),
    ...): a track is two tiles wide, so it crosses the edges of two cells; ``way`` is ``in``,
    ``out`` or ``both``. ``fk.rail.ports`` gives the points and headings. Or the end of a track at a
    train stop of the module (RL9): ``stop`` is that entity's key, and the edge is the one the
    front of a stopped train stands at."""
    path: str
    instance: str = ""
    name: str = ""
    tracks: tuple = ()
    stop: str = ""
    line: int = 0
    file: str = field(default="", metadata=NOKEY)


@dataclass(frozen=True)
class Track:
    """One line of a train net (RL6): a train can drive between any two of ``ports`` or, where ``to``
    names some of them, from each of ``start`` to each of those. ``net`` is the net's path, the
    same for every line of the name; ``joined`` is its network, named by the outermost net (RL7).
    ``made``: joined where two rail ports meet, with no line written."""
    net: str
    scope: str = ""
    ports: tuple = ()               # rail port paths
    wait: bool = False              # RL11
    made: bool = False
    joined: str = ""
    start: tuple = ()               # the ports before the arrow of a line that is one way
    to: tuple = ()                  # and those after it; one port on both sides is a way back
    line: int = 0
    file: str = field(default="", metadata=NOKEY)

    @property
    def ways(self) -> tuple:
        """((from, to), ...): the ways the line asks for."""
        if self.to:
            return tuple((p, q) for p in self.start for q in self.to)
        return tuple((p, q) for p in self.ports for q in self.ports if p != q)

    def __str__(self):
        name = lambda ps: ", ".join(p.lstrip(".") for p in ps)                                          # noqa: E731
        return f"track {self.net}: " + (f"{name(self.start)} -> {name(self.to)}" if self.to else name(self.ports))


@dataclass(frozen=True)
class Seed:
    """A route piece the player owns, from a ``seed`` line or a script call (S4)."""
    net: str
    name: str                       # the entity's prototype name
    piece: object                   # geom.Piece in the design's node
    attrs: tuple = ()               # ((key, value), ...)
    line: int = 0


@dataclass(frozen=True)
class Design(Result):
    """The elaborated design: the netlist of B8.

    ``layout`` is a ``fk.layout.Layout`` holding the player's entities (every Literal's, placed;
    S3) and one ``inst`` record for each instance. ``values`` is the parameter report (M12).
    ``power`` maps every power port path to its net id (M26). ``unroute`` lists the nets whose
    routes are to be discarded (S4).
    """
    name: str = ""
    root: Node | None = field(default=None, compare=False)
    instances: object = _EMPTY      # path -> Instance
    ports: object = _EMPTY          # path -> Port
    nets: object = _EMPTY           # path -> Net
    power_nets: tuple = ()          # (PowerNet, ...)
    power: object = _EMPTY          # power port path -> net id
    signals: object = _EMPTY        # name -> Signal
    wires: object = _EMPTY          # path -> WireNet
    settings: tuple = ()            # (Setting, ...)
    seeds: tuple = ()               # (Seed, ...)
    unroute: tuple = ()             # net paths
    layout: object = None           # fk.layout.Layout
    values: tuple = ()              # (fk.lang.expr.Value, ...)
    #: ((path, sha), ...): the source it was read from. Provenance, in no content key: the
    #: design's content is its fields, so an edit that changes no field (data, a comment)
    #: re-runs no step (U2, U3, M30; NOTES)
    files: tuple = field(default=(), metadata=NOKEY, compare=False)
    area: object = None             # the top level's own area (M13), in the root; None: unstated
    #: path -> the free data written there ("" is the file's own; M30); in no content key
    data: object = field(default=_EMPTY, metadata=NOKEY, compare=False)
    rail_ports: object = _EMPTY     # path -> RailPort (RL5)
    tracks: tuple = ()              # (Track, ...): the lines of the train nets (RL6)

    # -- reading -----------------------------------------------------------------------------

    def node(self, path: str) -> Node:
        """The coordinate system of an instance ("" is the design's own)."""
        return self.root if not path else self.root.find(f"{self.root.name}/{path}")

    def children(self, path: str) -> tuple:
        """The instances that stand directly inside ``path``."""
        want = path or None
        return tuple(i for i in self.instances.values() if i.parent == want)

    def inside(self, path: str) -> tuple:
        """Every instance at or below ``path``."""
        if not path:
            return tuple(self.instances.values())
        return tuple(i for p, i in self.instances.items() if p == path or p.startswith(path + "/"))

    def resolved(self, port: str):
        """A port's edge or cells in the design's own system (J7): ``Edge``, ``Cells`` or None
        for an unpinned edge port that has no chosen edge yet."""
        p = self.ports[port]
        v = p.edge if p.kind == EDGE else p.cells if p.kind == CELL else None
        return None if v is None else v.in_(self.root)

    def buffer_of(self, port: str) -> str | None:
        """The path of the buffer a port is a port of (M32), or None."""
        p = self.ports.get(port)
        inst = self.instances.get(p.instance) if p is not None and p.instance else None
        return inst.path if inst is not None and inst.buffer else None

    def net_of(self, port: str):
        """The nets a port is a connection of."""
        return tuple(n for n in self.nets.values() if any(c.port == port for c in n.connections))

# TEST: M3 the same source gives the same paths on every compile; a path never holds a position
# TEST: M14 no net, wire or power net of a design reaches inside a module except through a port
# TEST: M30 two designs that differ only in data have the same content key
# TEST: M32 Design.buffer_of names the buffer of each of its ports and None for any other port
# TEST: N1 every connection of every net is a port and states role and items
# TEST: G24 a port's edge is in its instance's node; an entity's piece is in the layout's node
