"""transform: where a thing stands in its parent, in integer cells.

The spec is ``SPEC.md`` part 2; the cells themselves are ``fkcore.cells``.

- **A ``Transform``** is ``@(x, y, rot r)``: the thing's origin cell on the parent's cell (x, y),
  the thing turned r quarter turns clockwise about that cell. A cell (cx, cy) of the thing lands
  at (x, y) plus (cx, cy) turned.
- **A ``Node``** is a named coordinate system with a parent and a ``Transform`` in it, as in
  Unity's Transform. Nodes are named by instance path (``world/fe_line/s/3``). The transform to
  the root is derived and cached. ``place`` is the one way a node moves, and it drops the cache
  of the node and everything below it.
- **Values carry their node** (G21). ``Cell``, ``Step``, ``Dir``, ``Edge``, ``Box``, ``Cells``
  and ``Piece`` are each in one node, always: ``node.cell(x, y)`` and its siblings bind plain
  numbers to a node. ``value.in_(node)`` is the one call that converts. Combining values of two
  nodes raises ``Mismatch``.
- **A position and a move are different kinds** (G20). ``Cell - Cell`` is a ``Step`` and
  ``Cell + Step`` is a ``Cell``; ``Cell + Cell`` raises ``KindError``.
- **Numbers are read by naming the node** (G22): ``cell.xy(node)``, ``box.tuple(node)``,
  ``piece.dir(node)``. Naming another node raises ``Mismatch``. A value has no public
  components and does not unpack or index.
- **Whole numbers only** (G23). A fraction raises ``ValueError``; nothing is rounded.

Everything is an integer and exact. A ``Piece`` (an entity record: origin cell and direction)
turns without its size: its cell turns and its direction adds. Its footprint follows through
``cells.footprint``. There is no mirror.

An area (a module's box or shape) is a value in a node, never a coordinate system itself.
"""
from __future__ import annotations

from dataclasses import dataclass

from . import cells as C

__all__ = ["Mismatch", "KindError", "Transform", "IDENTITY", "Node", "tree", "Cell", "Step",
           "Dir", "Edge", "Box", "Cells", "Piece"]


class Mismatch(ValueError):
    """Two values of different nodes combined, or a value read as another node's, without
    converting it."""


class KindError(TypeError):
    """An operation between kinds of value that has no meaning: a cell plus a cell."""


def _whole(v, what):
    if type(v) is int:
        return v
    if isinstance(v, bool) or not isinstance(v, (int, float)) or v != v or v != int(v):
        raise ValueError(f"{what} {v!r} is not a whole number: a cell is two integers")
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
        self._local = local or IDENTITY
        self.children: dict[str, Node] = {}
        self._world: Transform | None = None
        if parent is not None:
            parent.children[name] = self

    def child(self, name: str, x=0, y=0, rot=0) -> "Node":
        """A node placed at ``@(x, y, rot)`` in this one."""
        return Node(name, self, Transform(x, y, rot))

    @property
    def local(self) -> Transform:
        """Where this node stands in its parent. ``place`` changes it."""
        return self._local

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
        self._local = Transform(x, y, rot)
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

    # plain numbers bound to this node
    def cell(self, x, y) -> "Cell":
        return Cell(x, y, self)

    def step(self, x, y) -> "Step":
        return Step(x, y, self)

    def dir(self, d) -> "Dir":
        return Dir(d, self)

    def edge(self, x, y, side) -> "Edge":
        return Edge(x, y, side, self)

    def box(self, x0, y0, x1, y1) -> "Box":
        return Box(x0, y0, x1, y1, self)

    def cells(self, cells) -> "Cells":
        return Cells(cells, self)

    def piece(self, x, y, d=None) -> "Piece":
        return Piece(x, y, d, self)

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

def _node(node, kind):
    if not isinstance(node, Node):
        raise Mismatch(f"a {kind} is in a node, got {node!r}: bind it with node.{kind.lower()}(...)")
    return node


def _same(a, b, doing):
    if a._node is not b._node:
        raise Mismatch(f"{doing}: {type(a).__name__} in {a._node.path} and {type(b).__name__} in "
                       f"{b._node.path}; convert one with .in_(node) first")


def _kind(v, kind, doing):
    if type(v) is not kind:
        raise KindError(f"{doing} takes a {kind.__name__}, got a {type(v).__name__}")


class _Value:
    """A value in one node. Immutable; its numbers are read by naming the node."""
    __slots__ = ("_node",)
    _fields: tuple = ()

    def __setattr__(self, *_):
        raise AttributeError(f"a {type(self).__name__} is immutable")

    def _set(self, node, **fields):
        object.__setattr__(self, "_node", _node(node, type(self).__name__))
        for k, v in fields.items():
            object.__setattr__(self, k, v)

    @property
    def node(self) -> "Node":
        return self._node

    def _read(self, node):
        if node is not self._node:
            raise Mismatch(f"{self!r} read as a value of {getattr(node, 'path', node)!r}; "
                           "convert it with .in_(node) first")

    def in_(self, node: "Node"):
        """This value in ``node``: the one call that converts."""
        _node(node, type(self).__name__)
        if node is self._node:
            return self
        return self._apply(self._node.to_node(node), node)

    def _key(self):
        return tuple(getattr(self, f) for f in self._fields)

    def __eq__(self, other):
        return type(other) is type(self) and self._key() == other._key() and \
            self._node is other._node

    def __hash__(self):
        return hash((type(self).__name__, self._key(), id(self._node)))

    def __reduce__(self):
        """Saved and loaded with its node: values of one node saved together load into one."""
        return type(self), (*self._key(), self._node)

    def __repr__(self):
        body = ", ".join(repr(v) for v in self._key())
        return f"{type(self).__name__}({body}, {self._node.path})"

    def __iter__(self):
        raise TypeError(f"a {type(self).__name__} does not unpack; read it by naming its node")

    def __getitem__(self, _):
        raise TypeError(f"a {type(self).__name__} does not index; read it by naming its node")


class Cell(_Value):
    """A position."""
    __slots__ = ("_x", "_y")
    _fields = ("_x", "_y")

    def __init__(self, x, y, node):
        self._set(node, _x=_whole(x, "x"), _y=_whole(y, "y"))

    def xy(self, node: "Node"):
        """(x, y), for a reader that says which node it expects."""
        self._read(node)
        return self._x, self._y

    def _apply(self, t, node):
        return Cell(*t.cell(self._x, self._y), node)

    def __sub__(self, other):
        if type(other) is Step:
            _same(self, other, "cell - step")
            return Cell(self._x - other._x, self._y - other._y, self._node)
        _kind(other, Cell, "cell - ...")
        _same(self, other, "cell - cell")
        return Step(self._x - other._x, self._y - other._y, self._node)

    def __add__(self, s):
        if type(s) is Cell:
            raise KindError("a cell plus a cell has no meaning; add a Step")
        _kind(s, Step, "cell + ...")
        _same(self, s, "cell + step")
        return Cell(self._x + s._x, self._y + s._y, self._node)


class Step(_Value):
    """A move between cells or an outward normal: turned, never moved."""
    __slots__ = ("_x", "_y")
    _fields = ("_x", "_y")

    def __init__(self, x, y, node):
        self._set(node, _x=_whole(x, "x"), _y=_whole(y, "y"))

    def xy(self, node: "Node"):
        self._read(node)
        return self._x, self._y

    def _apply(self, t, node):
        return Step(*t.step(self._x, self._y), node)

    def __add__(self, other):
        _kind(other, Step, "step + ...")
        _same(self, other, "step + step")
        return Step(self._x + other._x, self._y + other._y, self._node)

    def __sub__(self, other):
        _kind(other, Step, "step - ...")
        _same(self, other, "step - step")
        return Step(self._x - other._x, self._y - other._y, self._node)

    def __neg__(self):
        return Step(-self._x, -self._y, self._node)

    def __mul__(self, n):
        n = _whole(n, "a step's multiple")
        return Step(self._x * n, self._y * n, self._node)

    __rmul__ = __mul__


class Dir(_Value):
    """The game's 16-way direction."""
    __slots__ = ("_d",)
    _fields = ("_d",)

    def __init__(self, d, node):
        self._set(node, _d=_whole(d, "direction") % C.DIR_STEPS)

    def d(self, node: "Node") -> int:
        self._read(node)
        return self._d

    def _apply(self, t, node):
        return Dir(t.dir(self._d), node)

    def step(self) -> Step:
        return Step(*C.side_step(C.side_of_dir(self._d)), self._node)


class Edge(_Value):
    """A cell and a side of it. ``other()`` is the same edge by its other name; ``same`` says
    whether two names name one edge."""
    __slots__ = ("_x", "_y", "_side")
    _fields = ("_x", "_y", "_side")

    def __init__(self, x, y, side, node):
        if side not in tuple(C.SIDES):
            raise ValueError(f"side {side!r}: one of n, e, s, w")
        self._set(node, _x=_whole(x, "x"), _y=_whole(y, "y"), _side=side)

    def at(self, node: "Node"):
        """((x, y), side)."""
        self._read(node)
        return (self._x, self._y), self._side

    def _name(self):
        return (self._x, self._y), self._side

    def _apply(self, t, node):
        (x, y), side = t.edge(self._name())
        return Edge(x, y, side, node)

    def cell(self) -> Cell:
        return Cell(self._x, self._y, self._node)

    def other(self) -> "Edge":
        (x, y), side = C.other_name(self._name())
        return Edge(x, y, side, self._node)

    def same(self, other: "Edge") -> bool:
        _kind(other, Edge, "edge.same")
        _same(self, other, "edge.same")
        return C.same_edge(self._name(), other._name())

    def out(self) -> Step:
        """The step across the edge, out of its cell."""
        return Step(*C.side_step(self._side), self._node)


class Box(_Value):
    """A closed pair of cells: columns x0..x1 and rows y0..y1, both ends included."""
    __slots__ = ("_b",)
    _fields = ("_b",)

    def __reduce__(self):
        return Box, (*self._b, self._node)

    def __init__(self, x0, y0, x1, y1, node):
        b = tuple(_whole(v, n) for v, n in zip((x0, y0, x1, y1), ("x0", "y0", "x1", "y1")))
        if b[0] > b[2] or b[1] > b[3]:
            raise ValueError(f"box ({b[0]}, {b[1]}) ({b[2]}, {b[3]}): the first cell is the "
                             "north-west one")
        self._set(node, _b=b)

    def tuple(self, node: "Node"):
        """(x0, y0, x1, y1), first and last cells."""
        self._read(node)
        return self._b

    def _apply(self, t, node):
        return Box(*t.box(self._b), node)

    def size(self):
        """(columns, rows): a count, the same in every node but for a quarter turn."""
        return C.box_size(self._b)

    def cells(self) -> set:
        return {Cell(x, y, self._node) for x, y in C.box_cells(self._b)}

    def contains(self, c: Cell) -> bool:
        _kind(c, Cell, "box.contains")
        _same(self, c, "box.contains")
        return C.in_box(self._b, (c._x, c._y))

    def union(self, other: "Box") -> "Box":
        _kind(other, Box, "box.union")
        _same(self, other, "box.union")
        return Box(*C.union(self._b, other._b), self._node)


class Cells(_Value):
    """A set of cells: a shape, a footprint that is not a box."""
    __slots__ = ("_cells",)
    _fields = ("_cells",)

    def __init__(self, cells, node):
        self._set(node, _cells=frozenset((_whole(x, "x"), _whole(y, "y")) for x, y in cells))

    def cells(self, node: "Node") -> frozenset:
        """The (x, y) pairs."""
        self._read(node)
        return self._cells

    def _apply(self, t, node):
        return Cells((t.cell(x, y) for x, y in self._cells), node)

    def __len__(self):
        return len(self._cells)

    def contains(self, c: Cell) -> bool:
        _kind(c, Cell, "cells.contains")
        _same(self, c, "cells.contains")
        return (c._x, c._y) in self._cells

    def box(self) -> Box:
        if not self._cells:
            raise ValueError("an empty set of cells has no box")
        xs = [c[0] for c in self._cells]
        ys = [c[1] for c in self._cells]
        return Box(min(xs), min(ys), max(xs), max(ys), self._node)


class Piece(_Value):
    """An entity record: its origin cell and its direction (None for one that has none; it
    reads as north and a turn gives it one)."""
    __slots__ = ("_x", "_y", "_d")
    _fields = ("_x", "_y", "_d")

    def __init__(self, x, y, d, node):
        d = None if d is None else _whole(d, "direction") % C.DIR_STEPS
        self._set(node, _x=_whole(x, "x"), _y=_whole(y, "y"), _d=d)

    def xy(self, node: "Node"):
        """The origin cell's (x, y)."""
        self._read(node)
        return self._x, self._y

    def dir(self, node: "Node"):
        self._read(node)
        return self._d

    def _apply(self, t, node):
        d = self._d if self._d is None and not t.rot else t.dir(self._d)
        return Piece(*t.cell(self._x, self._y), d, node)

    def cell(self) -> Cell:
        return Cell(self._x, self._y, self._node)

    def footprint(self, size) -> Box:
        return Box(*C.footprint((self._x, self._y), size, self._d), self._node)
