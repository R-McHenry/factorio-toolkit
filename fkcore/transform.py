"""transform: where a thing stands in its parent, in integer cells.

The spec is ``assessment-20261209/ORIGIN-SPEC.md``; the cells themselves are ``fkcore.cells``.

- **A ``Transform``** is ``@(x, y, rot r)``: the thing's origin cell on the parent's cell (x, y),
  the thing turned r quarter turns clockwise about that cell. A cell (cx, cy) of the thing lands
  at (x, y) plus (cx, cy) turned.
- **A ``Node``** is a named coordinate system with a parent and a ``Transform`` in it, as in
  Unity's Transform. Nodes are named by instance path (``world/fe_line/s/3``). The transform to
  the root is derived and cached, and the cache is dropped when the node or an ancestor moves.
- **Values carry their node.** ``Cell``, ``Step``, ``Dir``, ``Edge``, ``Box``, ``Cells`` and
  ``Piece`` each hold the node they are in, and ``value.in_(node)`` is the one call that converts
  one. Combining values of two nodes raises ``Mismatch``.

Everything is an integer and exact. A ``Piece`` (an entity record: origin cell and direction)
turns without its size: its cell turns and its direction adds. Its footprint follows through
``cells.footprint``. There is no mirror.

An area (a module's box or shape) is a value in a node, never a coordinate system itself.
"""
from __future__ import annotations

from dataclasses import dataclass

from . import cells as C

__all__ = ["Mismatch", "Transform", "IDENTITY", "Node", "tree", "Cell", "Step", "Dir", "Edge",
           "Box", "Cells", "Piece", "to", "apply"]


class Mismatch(ValueError):
    """Two values of different nodes combined without converting one of them."""


def _whole(v, what):
    if isinstance(v, bool) or v != int(v):
        raise ValueError(f"{what} {v} is not a whole number: a cell is two integers")
    return int(v)


@dataclass(frozen=True)
class Transform:
    """``@(x, y, rot r)``: c -> turn(c, rot) + (x, y)."""
    x: int = 0
    y: int = 0
    rot: int = 0

    def __post_init__(self):
        object.__setattr__(self, "x", _whole(self.x, "x"))
        object.__setattr__(self, "y", _whole(self.y, "y"))
        object.__setattr__(self, "rot", _whole(self.rot, "rot") % 4)

    @classmethod
    def from_hint(cls, hint):
        """(x, y) or (x, y, rot), as the parser keeps ``@(x, y[, rot r])``."""
        rot = hint[2] if len(hint) > 2 and hint[2] is not None else 0
        return cls(hint[0], hint[1], rot)

    def cell(self, cx, cy):
        tx, ty = C.turn(cx, cy, self.rot)
        return tx + self.x, ty + self.y

    def step(self, sx, sy):
        return C.turn(sx, sy, self.rot)

    def dir(self, d):
        return C.turn_dir(d, self.rot)

    def side(self, side):
        return C.turn_side(side, self.rot)

    def edge(self, edge):
        (cx, cy), side = edge
        return self.cell(cx, cy), self.side(side)

    def box(self, b):
        return C.box(*self.cell(b[0], b[1]), *self.cell(b[2], b[3]))

    def then(self, outer: "Transform") -> "Transform":
        """This transform, then ``outer``."""
        x, y = outer.cell(self.x, self.y)
        return Transform(x, y, self.rot + outer.rot)

    def inverse(self) -> "Transform":
        x, y = C.turn(-self.x, -self.y, -self.rot)
        return Transform(x, y, -self.rot)


IDENTITY = Transform()


class Node:
    """A named coordinate system: a parent and a local ``Transform`` in it. The root has none."""

    def __init__(self, name: str, parent: "Node | None" = None, local: Transform | None = None):
        if parent is not None and name in parent.children:
            raise ValueError(f"{parent.path}: a node {name!r} already stands there")
        self.name = name
        self.parent = parent
        self.local = local or IDENTITY
        self.children: dict[str, Node] = {}
        self._world: Transform | None = None
        if parent is not None:
            parent.children[name] = self

    def child(self, name: str, x=0, y=0, rot=0) -> "Node":
        """A node placed at ``@(x, y, rot)`` in this one."""
        return Node(name, self, Transform(x, y, rot))

    @property
    def path(self) -> str:
        return self.name if self.parent is None else f"{self.parent.path}/{self.name}"

    @property
    def root(self) -> "Node":
        n = self
        while n.parent is not None:
            n = n.parent
        return n

    def find(self, path: str) -> "Node":
        """The node at ``path`` below this one (``fe_line/s/3``), or by its full path from the
        root (``world/fe_line/s/3``)."""
        parts = path.split("/")
        n = self
        if parts and parts[0] == self.name and self.parent is None:
            parts = parts[1:]
        for p in parts:
            n = n.children[p]
        return n

    def place(self, x=0, y=0, rot=0):
        """Move this node in its parent; every descendant's cached transform is dropped."""
        self.local = Transform(x, y, rot)
        self._dirty()

    def _dirty(self):
        self._world = None
        for c in self.children.values():
            c._dirty()

    def to_world(self) -> Transform:
        if self._world is None:
            self._world = IDENTITY if self.parent is None else \
                self.local.then(self.parent.to_world())
        return self._world

    def to_node(self, other: "Node") -> Transform:
        """The transform from this node to ``other``: one compose and one inverse."""
        if other.root is not self.root:
            raise Mismatch(f"{self.path} and {other.path} are in different hierarchies")
        if other is self:
            return IDENTITY
        return self.to_world().then(other.to_world().inverse())

    def in_(self, other: "Node") -> Transform:
        """This node's placement as ``other`` sees it."""
        return self.to_node(other)

    def __repr__(self):
        return f"Node({self.path!r})"


def tree(placements: dict, root: Node | None = None) -> Node:
    """A hierarchy from {instance path: (x, y[, rot])}: ``a/b/c`` is placed in ``a/b``, the top
    level in ``root`` (default ``Node("world")``). -> the root."""
    root = root or Node("world")
    for path in sorted(placements, key=lambda p: (p.count("/"), p)):
        parent = root.find(path.rsplit("/", 1)[0]) if "/" in path else root
        Node(path.rsplit("/", 1)[-1], parent, Transform.from_hint(placements[path]))
    return root


# -- values ---------------------------------------------------------------------------------------

def _name(n):
    return "no node" if n is None else n.path


def _same(a, b):
    if a.node is not b.node:
        raise Mismatch(f"{type(a).__name__} in {_name(a.node)} and {type(b).__name__} in "
                       f"{_name(b.node)}: convert one with .in_(node) first")


class _Value:
    node: Node | None

    def in_(self, node: Node):
        """This value in ``node``: the one call that converts."""
        if self.node is None:
            raise Mismatch(f"{self!r} has no node to convert from")
        return to(self, self.node, node)

    def _key(self):
        return tuple(getattr(self, f) for f in self.__dataclass_fields__ if f != "node")

    def __eq__(self, other):
        return type(other) is type(self) and self._key() == other._key() and \
            self.node is other.node

    def __hash__(self):
        return hash((type(self).__name__, self._key(), id(self.node)))


@dataclass(frozen=True, eq=False)
class Cell(_Value):
    x: int
    y: int
    node: Node | None = None

    def __post_init__(self):
        object.__setattr__(self, "x", _whole(self.x, "x"))
        object.__setattr__(self, "y", _whole(self.y, "y"))

    def __sub__(self, other: "Cell") -> "Step":
        _same(self, other)
        return Step(self.x - other.x, self.y - other.y, self.node)

    def __add__(self, s: "Step") -> "Cell":
        _same(self, s)
        return Cell(self.x + s.x, self.y + s.y, self.node)


@dataclass(frozen=True, eq=False)
class Step(_Value):
    """A move between cells or an outward normal: turned, never moved."""
    x: int
    y: int
    node: Node | None = None


@dataclass(frozen=True, eq=False)
class Dir(_Value):
    """The game's 16-way direction."""
    d: int
    node: Node | None = None

    def __post_init__(self):
        object.__setattr__(self, "d", int(self.d) % C.DIR_STEPS)

    def step(self) -> Step:
        return Step(*C.side_step(C.side_of_dir(self.d)), self.node)


@dataclass(frozen=True, eq=False)
class Edge(_Value):
    """A cell and a side of it. ``other()`` is the same edge by its other name; ``same`` says
    whether two names name one edge."""
    x: int
    y: int
    side: str
    node: Node | None = None

    def __post_init__(self):
        if self.side not in C.SIDES:
            raise ValueError(f"side {self.side!r}: one of n, e, s, w")

    def other(self) -> "Edge":
        (x, y), side = C.other_name(((self.x, self.y), self.side))
        return Edge(x, y, side, self.node)

    def same(self, other: "Edge") -> bool:
        _same(self, other)
        return C.same_edge(((self.x, self.y), self.side), ((other.x, other.y), other.side))

    def out(self) -> Step:
        """The step across the edge, out of its cell."""
        return Step(*C.side_step(self.side), self.node)


@dataclass(frozen=True, eq=False)
class Box(_Value):
    """A closed pair of cells: columns x0..x1 and rows y0..y1, both ends included."""
    x0: int
    y0: int
    x1: int
    y1: int
    node: Node | None = None

    def __post_init__(self):
        if self.x0 > self.x1 or self.y0 > self.y1:
            raise ValueError(f"box ({self.x0}, {self.y0}) ({self.x1}, {self.y1}): the first cell "
                             "is the north-west one")

    def tuple(self):
        return self.x0, self.y0, self.x1, self.y1

    def size(self):
        return C.box_size(self.tuple())

    def cells(self) -> set:
        return {Cell(x, y, self.node) for x, y in C.box_cells(self.tuple())}

    def contains(self, c: Cell) -> bool:
        _same(self, c)
        return C.in_box(self.tuple(), (c.x, c.y))

    def union(self, other: "Box") -> "Box":
        _same(self, other)
        return Box(*C.union(self.tuple(), other.tuple()), self.node)


@dataclass(frozen=True, eq=False)
class Cells(_Value):
    """A set of cells: a shape, a footprint that is not a box."""
    cells: frozenset
    node: Node | None = None

    def __post_init__(self):
        object.__setattr__(self, "cells", frozenset((int(x), int(y)) for x, y in self.cells))

    def box(self) -> Box:
        xs = [c[0] for c in self.cells]
        ys = [c[1] for c in self.cells]
        return Box(min(xs), min(ys), max(xs), max(ys), self.node)


@dataclass(frozen=True, eq=False)
class Piece(_Value):
    """An entity record: its origin cell and its direction (None for one that has none; it
    reads as north and a turn gives it one)."""
    x: int
    y: int
    d: int | None = None
    node: Node | None = None

    def footprint(self, size) -> Box:
        return Box(*C.footprint((self.x, self.y), size, self.d), self.node)


# -- the primitive --------------------------------------------------------------------------------

def to(value, src: Node, dst: Node):
    """``value``, given in node ``src``, as node ``dst`` sees it (tagged with ``dst``)."""
    tagged = getattr(value, "node", None)
    if tagged is not None and tagged is not src:
        raise Mismatch(f"{type(value).__name__} is in {tagged.path}, not {src.path}")
    return apply(src.to_node(dst), value, dst)


def apply(t: Transform, value, node=None):
    """One transform applied to a value; the result is tagged ``node``."""
    if isinstance(value, Cell):
        return Cell(*t.cell(value.x, value.y), node)
    if isinstance(value, Step):
        return Step(*t.step(value.x, value.y), node)
    if isinstance(value, Dir):
        return Dir(t.dir(value.d), node)
    if isinstance(value, Edge):
        (x, y), side = t.edge(((value.x, value.y), value.side))
        return Edge(x, y, side, node)
    if isinstance(value, Box):
        return Box(*t.box(value.tuple()), node)
    if isinstance(value, Cells):
        return Cells(frozenset(t.cell(x, y) for x, y in value.cells), node)
    if isinstance(value, Piece):
        d = value.d if value.d is None and not t.rot else t.dir(value.d)
        return Piece(*t.cell(value.x, value.y), d, node)
    if isinstance(value, Transform):
        return value.then(t)
    raise TypeError(f"no transform for {type(value).__name__}")
