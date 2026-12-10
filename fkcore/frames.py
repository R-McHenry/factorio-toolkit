"""frames: one coordinate system for the whole toolkit (assessment-20261208/ISOTROPY-AUDIT.md).

It is the foundation the isotropy migration starts from, with its acceptance test in
tests/test_frames.py. Its first callers fix the audit's rules 4 to 6 (tests/test_rot_bugs.py):
``compose.turn`` and its inverse ``compose.unturn`` (``expand._unturn``), an entity's footprint
turned whole in ``expand._put``, and ``elaborate._beacons`` placing machines by the hint frames.

**The model** is a scene graph, as in Unity's Transform or Godot's Node2D:

- a ``Frame`` has a parent and a local placement, ``@(x, y, rot r)``: its origin at (x, y) in the
  parent, turned r quarter turns clockwise;
- its transform to the root is derived and cached, and the cache is dropped when the frame or an
  ancestor is moved;
- the calls come in pairs, ``local_to_world`` and ``world_to_local``, and any frame converts to
  any frame of the same hierarchy with one inverse and one compose;
- frames are named by instance path (``world/fe_line/s/3``).

**Values carry their frame.** ``Point``, ``Tile``, ``Vec``, ``Dir``, ``Box``, ``Polygon`` and
``Footprint`` each hold the frame they are in. ``value.in_(frame)`` is the one call that converts
one. Combining two values of different frames (a point minus a point, a box containing a tile)
raises ``FrameMismatch``: it is never a silent wrong answer. ``frame.in_(other)`` gives a frame's
placement as ``other`` sees it. Underneath is the two-frame primitive ``to(value, src, dst)``.

**Exact.** Only the four quarter turns exist, so every transform is an integer matrix and an
integer move. Points are whole or half tiles (entity centres), so the arithmetic is exact and
equality is safe. There is no mirror (settled with Rory, 12-08): rotations only. The rotation is
kept as a 2x2 integer matrix (``_ROT``), so a flip could be added later as more matrices without
changing the API; nothing builds or tests one now.

**Conventions,** each fixed in this one place:

- the map's axes are the game's: x east, y south;
- a quarter turn clockwise maps (x, y) to (-y, x);
- directions are 16-way, the game's: north 0, east 4, south 8, west 12 (``N``, ``E``, ``S``,
  ``W``), and ``Dir.vec()`` and ``Dir.of_vec()`` map them to unit vectors;
- a footprint is w x h facing north and h x w facing east or west; its centre is on a half tile
  along an odd side and on a whole tile along an even one.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

DIR_STEPS = 16                       # the game's directions in a full turn
QUARTER = DIR_STEPS // 4
N, E, S, W = 0, QUARTER, 2 * QUARTER, 3 * QUARTER
_VEC = {N: (0, -1), E: (1, 0), S: (0, 1), W: (-1, 0)}
_ROT = ((1, 0, 0, 1), (0, -1, 1, 0), (-1, 0, 0, -1), (0, 1, -1, 0))   # rows (a, b), (c, d)


class FrameMismatch(ValueError):
    """Two values of different frames combined without converting one of them."""


# -- the rigid transform -------------------------------------------------------------------------

@dataclass(frozen=True)
class Rigid:
    """p -> R(rot) p + (x, y): ``rot`` quarter turns clockwise, then the move."""
    rot: int = 0
    x: float = 0
    y: float = 0

    def __post_init__(self):
        object.__setattr__(self, "rot", int(self.rot) % 4)

    def point(self, px, py):
        a, b, c, d = _ROT[self.rot]
        return a * px + b * py + self.x, c * px + d * py + self.y

    def vec(self, vx, vy):
        a, b, c, d = _ROT[self.rot]
        return a * vx + b * vy, c * vx + d * vy

    def dir(self, d):
        return (int(d) + QUARTER * self.rot) % DIR_STEPS

    def then(self, outer: "Rigid") -> "Rigid":
        """This transform, then ``outer``."""
        x, y = outer.point(self.x, self.y)
        return Rigid(self.rot + outer.rot, x, y)

    def inverse(self) -> "Rigid":
        inv = Rigid(-self.rot)
        x, y = inv.vec(self.x, self.y)
        return Rigid(-self.rot, -x, -y)


IDENTITY = Rigid()


# -- frames ---------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Placement:
    """A frame's local transform in its parent: ``@(x, y, rot r)``. Any x and y, negative too."""
    x: float = 0
    y: float = 0
    rot: int = 0

    def __post_init__(self):
        object.__setattr__(self, "rot", int(self.rot) % 4)

    @classmethod
    def from_hint(cls, hint):
        """(x, y) or (x, y, rot), as the parser keeps ``@(x, y[, rot r])``."""
        rot = hint[2] if len(hint) > 2 and hint[2] is not None else 0
        return cls(hint[0], hint[1], rot)

    def rigid(self) -> Rigid:
        return Rigid(self.rot, self.x, self.y)


class Frame:
    """A named coordinate system: a parent and a local ``Placement`` in it. The root has no
    parent. The transform to the root is cached and dropped when this frame or an ancestor moves
    (``place``)."""

    def __init__(self, name: str, parent: "Frame | None" = None, placement: Placement | None = None):
        if parent is not None and name in parent.children:
            raise ValueError(f"{parent.path}: a frame {name!r} already stands there")
        self.name = name
        self.parent = parent
        self.local = placement or Placement()
        self.children: dict[str, Frame] = {}
        self._world: Rigid | None = None
        if parent is not None:
            parent.children[name] = self

    # the tree ------------------------------------------------------------------------------
    def child(self, name: str, x=0, y=0, rot=0) -> "Frame":
        """A frame placed at ``@(x, y, rot)`` in this one."""
        return Frame(name, self, Placement(x, y, rot))

    @property
    def path(self) -> str:
        return self.name if self.parent is None else f"{self.parent.path}/{self.name}"

    @property
    def root(self) -> "Frame":
        f = self
        while f.parent is not None:
            f = f.parent
        return f

    def find(self, path: str) -> "Frame":
        """The frame at ``path`` below this one (``fe_line/s/3``), or this one's root's full path
        (``world/fe_line/s/3``)."""
        parts = path.split("/")
        f = self
        if parts and parts[0] == self.name and self.parent is None:
            parts = parts[1:]
        for p in parts:
            f = f.children[p]
        return f

    def place(self, x=0, y=0, rot=0):
        """Move this frame in its parent; every descendant's cached transform is dropped."""
        self.local = Placement(x, y, rot)
        self._dirty()

    def _dirty(self):
        self._world = None
        for c in self.children.values():
            c._dirty()

    # transforms -----------------------------------------------------------------------------
    def to_world(self) -> Rigid:
        """This frame's transform to its root's, cached."""
        if self._world is None:
            if self.parent is None:
                self._world = IDENTITY
            else:
                self._world = self.local.rigid().then(self.parent.to_world())
        return self._world

    def to_frame(self, other: "Frame") -> Rigid:
        """The transform from this frame to ``other``: one compose and one inverse."""
        if other.root is not self.root:
            raise FrameMismatch(f"{self.path} and {other.path} are in different hierarchies")
        if other is self:
            return IDENTITY
        return self.to_world().then(other.to_world().inverse())

    def local_to_world(self, value):
        return to(value, self, self.root)

    def world_to_local(self, value):
        return to(value, self.root, self)

    def in_(self, other: "Frame") -> Placement:
        """This frame's placement as ``other`` sees it: the frame as a value in another frame."""
        r = self.to_frame(other)
        return Placement(r.x, r.y, r.rot)

    def __repr__(self):
        return f"Frame({self.path!r})"


def tree(placements: dict, root: Frame | None = None) -> Frame:
    """A hierarchy from {instance path: (x, y[, rot])}: ``a/b/c`` is placed in ``a/b``, the top
    level in ``root`` (default ``Frame("world")``). -> the root."""
    root = root or Frame("world")
    for path in sorted(placements, key=lambda p: (p.count("/"), p)):
        parent = root.find(path.rsplit("/", 1)[0]) if "/" in path else root
        Frame(path.rsplit("/", 1)[-1], parent, Placement.from_hint(placements[path]))
    return root


def from_flat(flat, root: Frame | None = None) -> Frame:
    """The frames of an elaborated ``Flat``'s instance tree: each instance's frame from its hint
    as written (``hints["origin"]`` where ``expand.origin_hints`` keeps it, else ``hints["at"]``),
    in its parent instance's frame. An instance with no hint (unplaced, ``@patch``) has no frame,
    nor have its descendants. -> the root (``world``)."""
    hints = {}
    for path, inst in flat.insts.items():
        h = (inst.hints or {}).get("written") or (inst.hints or {}).get("origin") \
            or (inst.hints or {}).get("at")
        if h is not None:
            hints[path] = h
    keep = {p: h for p, h in hints.items()
            if all("/".join(p.split("/")[:i]) in hints for i in range(1, p.count("/") + 1))}
    return tree(keep, root)


# -- values ---------------------------------------------------------------------------------------

def _same(a, b):
    if a.frame is not b.frame:
        raise FrameMismatch(f"{type(a).__name__} in {_name(a.frame)} and {type(b).__name__} in "
                            f"{_name(b.frame)}: convert one with .in_(frame) first")


def _name(f):
    return "no frame" if f is None else f.path


class _Value:
    frame: Frame | None

    def in_(self, frame: Frame):
        """This value in ``frame``: the one call that converts."""
        if self.frame is None:
            raise FrameMismatch(f"{self!r} has no frame to convert from")
        return to(self, self.frame, frame)


@dataclass(frozen=True, eq=False)
class Point(_Value):
    """A position: an entity's centre, a box's corner."""
    x: float
    y: float
    frame: Frame | None = None

    def __sub__(self, other: "Point") -> "Vec":
        _same(self, other)
        return Vec(self.x - other.x, self.y - other.y, self.frame)

    def __add__(self, v: "Vec") -> "Point":
        _same(self, v)
        return Point(self.x + v.x, self.y + v.y, self.frame)

    def __eq__(self, other):
        return isinstance(other, Point) and (self.x, self.y, self.frame) == (other.x, other.y, other.frame)

    def __hash__(self):
        return hash((self.x, self.y, id(self.frame)))


@dataclass(frozen=True, eq=False)
class Tile(_Value):
    """A whole tile by its index: top-left corner (x, y), centre (x + 1/2, y + 1/2)."""
    x: int
    y: int
    frame: Frame | None = None

    def centre(self) -> Point:
        return Point(self.x + 0.5, self.y + 0.5, self.frame)

    def __eq__(self, other):
        return isinstance(other, Tile) and (self.x, self.y, self.frame) == (other.x, other.y, other.frame)

    def __hash__(self):
        return hash((self.x, self.y, id(self.frame)))


@dataclass(frozen=True, eq=False)
class Vec(_Value):
    """A step or an outward normal: turned, never moved."""
    x: float
    y: float
    frame: Frame | None = None

    def __eq__(self, other):
        return isinstance(other, Vec) and (self.x, self.y, self.frame) == (other.x, other.y, other.frame)

    def __hash__(self):
        return hash((self.x, self.y, id(self.frame)))


@dataclass(frozen=True, eq=False)
class Dir(_Value):
    """The game's 16-way direction."""
    d: int
    frame: Frame | None = None

    def vec(self) -> Vec:
        if self.d % QUARTER:
            raise ValueError(f"direction {self.d} is between the compass points")
        return Vec(*_VEC[self.d % DIR_STEPS], self.frame)

    @classmethod
    def of_vec(cls, v: Vec) -> "Dir":
        for d, xy in _VEC.items():
            if xy == (v.x, v.y):
                return cls(d, v.frame)
        raise ValueError(f"no compass direction for ({v.x}, {v.y})")

    def __eq__(self, other):
        return isinstance(other, Dir) and (self.d % DIR_STEPS, self.frame) == (other.d % DIR_STEPS, other.frame)

    def __hash__(self):
        return hash((self.d % DIR_STEPS, id(self.frame)))


@dataclass(frozen=True, eq=False)
class Box(_Value):
    """A half-open box of points, (x0, y0) .. (x1, y1), in any quadrant."""
    x0: float
    y0: float
    x1: float
    y1: float
    frame: Frame | None = None

    def __post_init__(self):
        if self.x0 > self.x1 or self.y0 > self.y1:
            raise ValueError(f"box ({self.x0}, {self.y0}) .. ({self.x1}, {self.y1}) is inside out")

    def tiles(self) -> set:
        return {Tile(x, y, self.frame) for x in range(math.floor(self.x0), math.ceil(self.x1))
                for y in range(math.floor(self.y0), math.ceil(self.y1))}

    def contains(self, t: "Tile") -> bool:
        _same(self, t)
        return self.x0 <= t.x < self.x1 and self.y0 <= t.y < self.y1

    def union(self, other: "Box") -> "Box":
        _same(self, other)
        return Box(min(self.x0, other.x0), min(self.y0, other.y0), max(self.x1, other.x1),
                   max(self.y1, other.y1), self.frame)

    def area(self):
        return (self.x1 - self.x0) * (self.y1 - self.y0)

    def __eq__(self, other):
        return isinstance(other, Box) and (self.x0, self.y0, self.x1, self.y1, self.frame) == \
            (other.x0, other.y0, other.x1, other.y1, other.frame)

    def __hash__(self):
        return hash((self.x0, self.y0, self.x1, self.y1, id(self.frame)))


@dataclass(frozen=True, eq=False)
class Polygon(_Value):
    """A closed polygon of whole-tile corners, in any quadrant: a frame's ``shape``."""
    points: tuple
    frame: Frame | None = None

    def box(self) -> Box:
        xs = [p[0] for p in self.points]
        ys = [p[1] for p in self.points]
        return Box(min(xs), min(ys), max(xs), max(ys), self.frame)

    def __eq__(self, other):
        return isinstance(other, Polygon) and (tuple(self.points), self.frame) == \
            (tuple(other.points), other.frame)

    def __hash__(self):
        return hash((tuple(self.points), id(self.frame)))


@dataclass(frozen=True, eq=False)
class Footprint(_Value):
    """An entity as the game places it: its centre, its size (w, h) facing north, its 16-way
    direction. Facing east or west it covers h x w."""
    x: float
    y: float
    w: int
    h: int
    dir: int = N
    frame: Frame | None = None

    def size(self):
        return (self.h, self.w) if (self.dir // QUARTER) % 2 else (self.w, self.h)

    def box(self) -> Box:
        w, h = self.size()
        return Box(self.x - w / 2, self.y - h / 2, self.x + w / 2, self.y + h / 2, self.frame)

    def tiles(self) -> set:
        return self.box().tiles()

    def centred(self) -> bool:
        """The game's centring: a half tile along an odd side, a whole tile along an even one."""
        w, h = self.size()
        return all((c % 1 == 0.5) == (s % 2 == 1) for c, s in ((self.x, w), (self.y, h)))

    @classmethod
    def at_tile(cls, tile: Tile, w, h, d=N) -> "Footprint":
        """The footprint whose top-left tile is ``tile`` as it stands (how a single machine's
        hint reads today)."""
        sw, sh = (h, w) if (d // QUARTER) % 2 else (w, h)
        return cls(tile.x + sw / 2, tile.y + sh / 2, w, h, d, tile.frame)

    def __eq__(self, other):
        return isinstance(other, Footprint) and \
            (self.x, self.y, self.w, self.h, self.dir % DIR_STEPS, self.frame) == \
            (other.x, other.y, other.w, other.h, other.dir % DIR_STEPS, other.frame)

    def __hash__(self):
        return hash((self.x, self.y, self.w, self.h, self.dir % DIR_STEPS, id(self.frame)))


# -- the primitive --------------------------------------------------------------------------------

def to(value, src: Frame, dst: Frame):
    """``value``, given in frame ``src``, as frame ``dst`` sees it (tagged with ``dst``). A value
    already tagged with another frame than ``src`` is a ``FrameMismatch``."""
    tagged = getattr(value, "frame", None)
    if tagged is not None and tagged is not src:
        raise FrameMismatch(f"{type(value).__name__} is in {tagged.path}, not {src.path}")
    return apply(src.to_frame(dst), value, dst)


def apply(r: Rigid, value, frame=None):
    """One rigid transform applied to a value; the result is tagged ``frame``."""
    if isinstance(value, Point):
        return Point(*r.point(value.x, value.y), frame)
    if isinstance(value, Tile):
        x, y = r.point(value.x + 0.5, value.y + 0.5)
        return Tile(math.floor(x), math.floor(y), frame)
    if isinstance(value, Vec):
        return Vec(*r.vec(value.x, value.y), frame)
    if isinstance(value, Dir):
        return Dir(r.dir(value.d), frame)
    if isinstance(value, Box):
        ax, ay = r.point(value.x0, value.y0)
        bx, by = r.point(value.x1, value.y1)
        return Box(min(ax, bx), min(ay, by), max(ax, bx), max(ay, by), frame)
    if isinstance(value, Polygon):
        return Polygon(tuple(r.point(x, y) for x, y in value.points), frame)
    if isinstance(value, Footprint):
        x, y = r.point(value.x, value.y)
        return Footprint(x, y, value.w, value.h, r.dir(value.dir), frame)
    if isinstance(value, Placement):
        w = value.rigid().then(r)
        return Placement(w.x, w.y, w.rot)
    raise TypeError(f"no transform for {type(value).__name__}")


__all__ = ["DIR_STEPS", "N", "E", "S", "W", "FrameMismatch", "Rigid", "Placement", "Frame", "tree",
           "from_flat", "Point", "Tile", "Vec", "Dir", "Box", "Polygon", "Footprint", "to", "apply"]
