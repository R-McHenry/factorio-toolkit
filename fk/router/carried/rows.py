"""The router's rows: the layout record as the carried router holds it, in whole cells.

An entity is a row :class:`Entity` (key, name, origin cell, direction, attrs), the cell the cell
side's ``Piece`` gives in the layout's node (G11). A box the router holds (a claim, a search box,
a layout's extent, a :class:`Frame`'s boxes) leaves its last column and row out (half-open, the
kernel's form too); :func:`box_in` and :func:`box_out` convert one, :func:`frame_in` and
:func:`frame_out` a frame. :func:`enter` turns a cell layout (``fkp.Layout``) into the router's
on the way in and :func:`leave` turns it back: a copy of the rows and the claims' boxes. A layout
posed in rows already (``fk.router.problem.pose``) goes in as :func:`copied`.

A router-side module imports this in place of ``fkp`` (``from . import rows as fkpmod``): the
names are ``fkp``'s, with ``Entity``, ``Layout``, ``tiles_of`` and ``extent`` the router's forms.
The two records don't mix: a cell ``fkp.Entity`` has no ``cell``, and a row has no ``piece``.

The router ordered and measured by game centres before it held cells; where an order or a
distance still depends on that, :func:`centre_key` (and :func:`centre_tile`, :func:`turned`)
works the old centre out of the cell, so every old order stays (U4). Nothing else reads a centre.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from fk.geom import cells as _cells
from . import fkp as _fkp
from fk.geom import frame as _frame
from .fkp import *
from .fkp import FkpError, InvariantError, CARRIER_TYPES, LANE_TYPES, RAILS, COLOURS, DIRS, rails_share, Cover, Plot, PortRec, Mark, WireNet, Wire

@dataclass
class Entity:
    """An entity by its origin cell (G11) and its direction."""
    key: str
    name: str
    cell: tuple
    dir: int | None = None
    attrs: dict = field(default_factory=dict)

    @property
    def owner(self):
        return self.key.rsplit("/", 1)[0] if "/" in self.key else ""

    @property
    def net(self):
        return self.attrs.get("net")


@dataclass
class Claim:
    """A claimed box, its last column and row left out."""
    name: str
    x0: int
    y0: int
    x1: int
    y1: int
    until: int | None = None
    reason: str = ""


@dataclass(eq=False)
class Layout(_fkp.Layout):
    """A layout whose entities are router :class:`Entity` rows."""

    def extent(self):
        """(x0, y0, x1, y1): tiles x0..x1-1 and y0..y1-1, the frame's box with its last column
        and row left out (the router's form); None without one."""
        if self.box is None:
            return None
        b = self.box
        return (b[0], b[1], b[2] + 1, b[3] + 1)

    def _own(self, e):
        if not isinstance(e, Entity):
            raise _fkp.Mismatch(f"{getattr(e, 'key', e)!r}: the router's side takes its own "
                                "rows; rows.enter converts a layout")
        return e

    def __eq__(self, other):
        if not isinstance(other, Layout):
            return NotImplemented
        names = ("level", "name", "insts", "covers", "plots", "claims", "marks",
                 "wirenets", "wires", "ports", "nets", "entities")
        return (all(getattr(self, n) == getattr(other, n) for n in names)
                and (None if self.box is None else tuple(self.box))
                == (None if other.box is None else tuple(other.box)))

    __hash__ = None

    def entity(self, *a, **k):
        raise TypeError("a router layout's rows are rows.Entity(key, name, cell, dir, attrs)")

    put = xy = dir = cells = rows = entity


def tiles_of(cat, e: Entity):
    return cat.cells(e.name, e.cell, e.dir if e.dir is not None else 0)


# -- rows, and the old centre where an order depends on it ----------------------------------------

def at(cat, key, name, cell, d=None, attrs=None) -> Entity:
    """A row at its origin ``cell``."""
    return Entity(key, name, (int(cell[0]), int(cell[1])), d, {} if attrs is None else attrs)


_CENTRE = {}


def centre_key(cat, e) -> tuple:
    """The (x, y) the router's rows held before cells: its game centre (G7), worked out from its
    cell, size and direction. Kept only where the old code sorted, keyed or measured by it, so
    every old order stays (U4)."""
    k = (e.name, e.cell, e.dir)
    got = _CENTRE.get(k)
    if got is None:
        x, y = cat.centre_of(e.name, e.cell, e.dir)
        got = _CENTRE[k] = (_plain(x), _plain(y))
    return got


def centre_tile(cat, e) -> tuple:
    """The cell under a row's centre (``floor`` of :func:`centre_key`): its origin for an odd
    size, the cell east or south of the middle line for an even one, whichever way it faces."""
    import math
    x, y = centre_key(cat, e)
    return (math.floor(x), math.floor(y))


def turned(cat, e, d, attrs=None) -> Entity:
    """``e`` facing ``d`` about its centre, as the router turned a row before cells (a row's
    centre stayed where it was): the same cell for a one-cell or an odd-sized entity."""
    x, y = centre_key(cat, e)
    return Entity(e.key, e.name, cat.origin_of(e.name, x, y, d), d,
                  dict(e.attrs) if attrs is None else attrs)


def from_centre(cat, key, name, x, y, d=None, attrs=None) -> Entity:
    """A row from a game centre (the compile store's form, which holds centres)."""
    return Entity(key, name, cat.origin_of(name, x, y, d), d, {} if attrs is None else attrs)


def extent(lay, margin=0):
    """A layout's frame, its last column and row left out, grown by ``margin`` on the sides the
    frame reaches behind the origin and on the east and south."""
    box = getattr(lay, "box", None)
    if not box:
        return None
    x0, y0, x1, y1 = box
    return (x0 - (margin if x0 < 0 else 0), y0 - (margin if y0 < 0 else 0),
            x1 + 1 + margin, y1 + 1 + margin)


# -- the way across --------------------------------------------------------------------------------

def entity_in(cat, e, node) -> Entity:
    """A cell entity, read as ``node``'s -> the router's row."""
    x, y = e.piece.xy(node)
    return Entity(e.key, e.name, (x, y), e.piece.dir(node), dict(e.attrs))


def entity_out(cat, e: Entity, node):
    """A router's row -> the cell entity in ``node``."""
    return _fkp.Entity(e.key, e.name, node.piece(e.cell[0], e.cell[1], e.dir), dict(e.attrs))


def _plain(v):
    """An old centre as the router's rows held it: a whole number as an int."""
    return int(v) if v == int(v) else v


def enter(lay, cat, flat=None) -> Layout:
    """A cell layout -> the router's: every entity a row at its origin cell, every claim
    half-open. The instances, the frame, the ports and the other records are the cell side's own
    (``flat`` is no longer read)."""
    if isinstance(lay, Layout):
        raise _fkp.Mismatch(f"{lay.name}: already a router layout")
    out = Layout(lay.level, lay.name, node=lay.node)
    _carry(lay, out)
    out.claims = {k: Claim(c.name, c.x0, c.y0, c.x1 + 1, c.y1 + 1, c.until, c.reason)
                  for k, c in lay.claims.items()}
    out.entities = {k: entity_in(cat, e, lay.node) for k, e in lay.entities.items()}
    return out


def copied(lay: Layout) -> Layout:
    """A copy of a router layout for one search: rows of its own (each with its own attrs) and
    every record, so what the search changes stays in the copy (as a layout entered was)."""
    if not isinstance(lay, Layout):
        raise _fkp.Mismatch(f"{getattr(lay, 'name', lay)!r}: not a router layout")
    out = Layout(lay.level, lay.name, node=lay.node)
    _carry(lay, out)
    out.claims = {k: Claim(c.name, c.x0, c.y0, c.x1, c.y1, c.until, c.reason)
                  for k, c in lay.claims.items()}
    out.entities = {k: row_copy(e) for k, e in lay.entities.items()}
    return out


def row_copy(e: Entity) -> Entity:
    """A row with attrs of its own."""
    return Entity(e.key, e.name, e.cell, e.dir, dict(e.attrs))


def leave(lay: Layout, cat, node=None):
    """The router's layout -> a cell layout in ``node`` (default: the node it came in with)."""
    if not isinstance(lay, Layout):
        raise _fkp.Mismatch(f"{getattr(lay, 'name', lay)!r}: not a router layout")
    node = lay.node if node is None else node
    out = _fkp.Layout(lay.level, lay.name, node=node)
    _carry(lay, out)
    out.claims = {k: _fkp.Claim(c.name, c.x0, c.y0, c.x1 - 1, c.y1 - 1, c.until, c.reason)
                  for k, c in lay.claims.items()}
    out.entities = {k: entity_out(cat, e, node) for k, e in lay.entities.items()}
    return out


def _carry(src, dst):
    dst.box = None if src.box is None else tuple(src.box)
    dst.insts, dst.covers, dst.plots = dict(src.insts), dict(src.covers), dict(src.plots)
    dst.marks, dst.wirenets = dict(src.marks), dict(src.wirenets)
    dst.wires, dst.ports, dst.nets = list(src.wires), dict(src.ports), list(src.nets)


# -- frames ----------------------------------------------------------------------------------------

def box_in(b):
    """A box of first and last cells -> the router's, its last column and row left out; None
    stays None."""
    return None if b is None else _cells.half_open(tuple(b))


def box_out(b):
    """The router's box -> its first and last cells; None stays None."""
    return None if b is None else (b[0], b[1], b[2] - 1, b[3] - 1)


def _runs_out(runs):
    return [(y, a, b - 1) for y, a, b in runs]


class Frame:
    """A frame as the router reads one: the cells of a ``frame.Frame``, with every box (``box``
    and each box a method takes) and every run leaving its last column out, and a box its last
    row. :func:`frame_in` makes one and :func:`frame_out` gives the cell side's back."""

    __slots__ = ("_f",)

    def __init__(self, f):
        if not isinstance(f, _frame.Frame):
            raise _fkp.Mismatch(f"{f!r}: the router's frame is a view of a frame.Frame; "
                                "rows.frame_in converts one")
        self._f = f

    # construction, in the router's numbers
    @classmethod
    def from_box(cls, x0, y0, x1, y1):
        """``from_box(x0, y0, x1, y1)``, its last column and row left out (the router's form)."""
        return cls(_frame.Frame.from_box(x0, y0, x1 - 1, y1 - 1))

    @classmethod
    def from_runs(cls, runs):
        return cls(_frame.Frame.from_runs(_runs_out(runs)))

    @classmethod
    def from_tiles(cls, tiles):
        return cls(_frame.Frame.from_tiles(tiles))

    # the boxes
    @property
    def box(self):
        return box_in(self._f.box)

    def boxed(self, box):
        return Frame(self._f.boxed(box_out(box)))

    def overlaps_box(self, box):
        return self._f.overlaps_box(box_out(box))

    def complement(self, box):
        return Frame(self._f.complement(box_out(box)))

    def clip(self, box):
        return Frame(self._f.clip(box_out(box)))

    def rows_text(self, box=None):
        return self._f.rows_text(box_out(box))

    def runs(self):
        return [(y, a, b + 1) for y, a, b in self._f.runs()]

    # the cells, the same on both sides
    is_box = property(lambda self: self._f.is_box)
    area = property(lambda self: self._f.area)
    size = property(lambda self: self._f.size)

    def __len__(self):
        return len(self._f)

    def __bool__(self):
        return bool(self._f)

    def __iter__(self):
        return iter(self._f)

    def __contains__(self, tile):
        return tile in self._f

    def __eq__(self, other):
        return isinstance(other, Frame) and self._f == other._f

    def __hash__(self):
        return hash(self._f)

    def __repr__(self):
        return f"rows.{self._f!r}"

    def __str__(self):
        return str(self._f)

    def contains(self, x, y):
        return self._f.contains(x, y)

    def tiles(self):
        return self._f.tiles()

    def boundary(self, side):
        return self._f.boundary(side)

    def boundary_at(self, side, k):
        return self._f.boundary_at(side, k)

    def boundary_near(self, side, k):
        return self._f.boundary_near(side, k)

    def nearest_boundary(self, cell, side=None):
        return self._f.nearest_boundary(cell, side)

    def _other(self, other):
        if not isinstance(other, Frame):
            raise _fkp.Mismatch(f"{other!r}: a cell-side frame met the router's; "
                                "rows.frame_in converts one")
        return other._f

    def overlap(self, other):
        return Frame(self._f.overlap(self._other(other)))

    def minus(self, other):
        return Frame(self._f.minus(self._other(other)))

    def union(self, other):
        return Frame(self._f.union(self._other(other)))

    def __or__(self, other):
        return self.union(other) if isinstance(other, Frame) else NotImplemented

    def __and__(self, other):
        return self.overlap(other) if isinstance(other, Frame) else NotImplemented

    def __sub__(self, other):
        return self.minus(other) if isinstance(other, Frame) else NotImplemented

    def moved(self, dx, dy):
        return Frame(self._f.moved(dx, dy))

    def grow(self, n):
        return Frame(self._f.grow(n))

    def shrink(self, n):
        return Frame(self._f.shrink(n))


def frame_in(f):
    """A cell-side frame -> the router's view of it; None stays None."""
    return None if f is None else Frame(f)


def frame_out(f):
    """The router's frame -> the cell side's; None stays None."""
    if f is None:
        return None
    if not isinstance(f, Frame):
        raise _fkp.Mismatch(f"{f!r}: not the router's frame")
    return f._f


def regions_in(regions):
    """``route``'s ``regions`` [(mode, frame, label, patterns)] with each frame the router's."""
    return None if regions is None else [(mode, frame_in(f), *rest) for mode, f, *rest in regions]


def frame_shape_of(flat, lay, path, cat):
    """``expand.frame_shape_of`` for the router: the frame of a placed instance."""
    from . import expand
    return Frame(expand.frame_shape_of(flat, lay, path, cat))


def claim_shape_of(flat, lay, path, cat):
    """``expand.claim_shape_of`` for the router: the frame a placed sealed module claims."""
    from . import expand
    return Frame(expand.claim_shape_of(flat, lay, path, cat))


def frame_of(flat, lay, path, cat):
    """``expand.frame_of`` for the router: (x0, y0, x1, y1), the last column and row left out."""
    from . import expand
    return box_in(expand.frame_of(flat, lay, path, cat))
