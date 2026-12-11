"""fkcore.centres: the router's side of the layout record, and the one way across.

The router and the judge code it calls (``ROUTER_SIDE``) hold an entity by its game centre and a
box with its last column and row left out, as they did before cells. They keep that behind this
module: a layout is turned into theirs with :func:`enter` on the way in and back with
:func:`leave` on the way out, and nothing else converts.

A router-side module imports this in place of ``fkp`` (``from . import centres as fkpmod``): the
names are ``fkp``'s, with ``Entity``, ``Layout``, ``tiles_of`` and ``extent`` the centre forms.
The two records don't mix: a cell ``fkp.Entity`` has no ``x``, and a centre ``Entity`` has no
``piece``, so one handed to the wrong side fails where it is read.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from . import fkp as _fkp
from .fkp import *                                                    # noqa: F401,F403
from .fkp import (FkpError, InvariantError, CARRIER_TYPES, LANE_TYPES, RAILS, COLOURS, DIRS,
                  machine_pump, rails_share, Inst, Cover, Plot, PortRec, Mark, WireNet, Wire)

#: the modules that hold centres: the router (zone 3) and the judge code it calls
ROUTER_SIDE = ("route", "lanesearch", "steiner", "unitroute", "fluid_route", "ribbons", "lanejob",
               "lanenative", "connect", "lanes", "routed", "arms", "pairs", "handopts", "hands",
               "tiers", "hull", "m2m", "flowcut", "maxflow")


@dataclass
class Entity:
    """An entity by its game centre."""
    key: str
    name: str
    x: float
    y: float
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
    """A layout whose entities are centre :class:`Entity` rows."""

    def extent(self):
        """(x0, y0, x1, y1): tiles x0..x1-1 and y0..y1-1; None without a size."""
        if self.size is None:
            return None
        return (self.low[0], self.low[1], self.size[0], self.size[1])

    def _own(self, e):
        if not isinstance(e, Entity):
            raise _fkp.Mismatch(f"{getattr(e, 'key', e)!r}: the router's side takes centre "
                                "entities; centres.enter converts a layout")
        return e

    def __eq__(self, other):
        if not isinstance(other, Layout):
            return NotImplemented
        names = ("level", "name", "size", "insts", "covers", "plots", "claims", "marks",
                 "wirenets", "wires", "ports", "nets", "entities")
        return (all(getattr(self, n) == getattr(other, n) for n in names)
                and tuple(self.low) == tuple(other.low))

    __hash__ = None

    def entity(self, *a, **k):
        raise TypeError("a centre layout's rows are centres.Entity(key, name, x, y, dir, attrs)")

    put = xy = dir = cells = rows = entity


def tiles_of(cat, e: Entity):
    return cat.tiles(e.name, float(e.x), float(e.y), e.dir if e.dir is not None else 0)


def extent(lay, margin=0):
    """A layout's frame, its last column and row left out, grown by ``margin`` on the sides the
    frame reaches behind the origin and on the east and south."""
    size = getattr(lay, "size", None)
    if not size:
        return None
    x0, y0 = getattr(lay, "low", (0, 0)) or (0, 0)
    return (x0 - (margin if x0 < 0 else 0), y0 - (margin if y0 < 0 else 0),
            size[0] + margin, size[1] + margin)


# -- the way across --------------------------------------------------------------------------------

def entity_in(cat, e, node) -> Entity:
    """A cell entity, read as ``node``'s -> the centre row."""
    cell, d = e.piece.xy(node), e.piece.dir(node)
    x, y = cat.centre_of(e.name, cell, d)
    return Entity(e.key, e.name, _plain(x), _plain(y), d, dict(e.attrs))


def entity_out(cat, e: Entity, node):
    """A centre row -> the cell entity in ``node``."""
    x, y = cat.origin_of(e.name, e.x, e.y, e.dir)
    return _fkp.Entity(e.key, e.name, node.piece(x, y, e.dir), dict(e.attrs))


def _plain(v):
    """A centre as the router's rows hold it: a whole number as an int."""
    return int(v) if v == int(v) else v


def enter(lay, cat) -> Layout:
    """A cell layout -> the router's: every entity by its centre, every claim half-open. The
    frame, instances, ports and the other records are the same numbers on both sides."""
    if isinstance(lay, Layout):
        raise _fkp.Mismatch(f"{lay.name}: already a centre layout")
    out = Layout(lay.level, lay.name, node=lay.node)
    _carry(lay, out)
    out.claims = {k: Claim(c.name, c.x0, c.y0, c.x1 + 1, c.y1 + 1, c.until, c.reason)
                  for k, c in lay.claims.items()}
    out.entities = {k: entity_in(cat, e, lay.node) for k, e in lay.entities.items()}
    return out


def leave(lay: Layout, cat, node=None):
    """The router's layout -> a cell layout in ``node`` (default: the node it came in with)."""
    if not isinstance(lay, Layout):
        raise _fkp.Mismatch(f"{getattr(lay, 'name', lay)!r}: not a centre layout")
    node = lay.node if node is None else node
    out = _fkp.Layout(lay.level, lay.name, node=node)
    _carry(lay, out)
    out.claims = {k: _fkp.Claim(c.name, c.x0, c.y0, c.x1 - 1, c.y1 - 1, c.until, c.reason)
                  for k, c in lay.claims.items()}
    out.entities = {k: entity_out(cat, e, node) for k, e in lay.entities.items()}
    return out


def _carry(src, dst):
    dst.size, dst.low = src.size, tuple(src.low)
    dst.insts, dst.covers, dst.plots = dict(src.insts), dict(src.covers), dict(src.plots)
    dst.marks, dst.wirenets = dict(src.marks), dict(src.wirenets)
    dst.wires, dst.ports, dst.nets = list(src.wires), dict(src.ports), list(src.nets)
