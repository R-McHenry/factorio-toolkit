"""fkcore.hull: the achieved hull and the assigned frame of a sealed module (PLAN-ORGANIC H5,
43-hull).

A sealed module's frame has three sources, each refining the last (PLAN-ORGANIC "A frame has three
sources"): the **declaration** on its module line (``box (x0,y0) (x1,y1)`` or ``shape (x,y) ...``), the
**territory** the world placer assigned its instance (``out/territories.json``, part T: one cell of
row runs per instance, in the scope's frame, with the placement the instance was given), and the
**achieved hull**: what the module actually covers once it has been placed and routed alone as a
compile unit (its entities and carriers, closed under the 1-tile neighbourhood, grown by its
``gap``, clipped to the frame it was built in). The hull is recorded here, in ``out/frames.json``
beside the design, one entry per module instance path, in the module's own unturned coordinates::

    {"design": "shape.fk", "form": 2, "hulls": {"m": {"module": "Mod",
        "inside": "<sha of the inside>",
        "origin": [x, y, rot], "box": [x0, y0, x1, y1], "area": 183, "runs": [[y, x0, x1], ...],
        "frame": {"source": "declared" | "territory" | "hull", "area": 240, "runs": [...]},
        "declared": {"area": 240, "box": [x0, y0, x1, y1]},
        "build": {"factory": "shape", "key": "<unit key>", "when": "2026-11-09T..."}}}}

``box`` is the hull's first and last cells and a run is a row and its first and last columns
(SPEC G3); ``origin`` is the instance's placement in the layout (``fkp.Inst``). ``"form": 2``
says so: a file without it holds boxes and runs with the last column and row left out, and
reading it is an error that says to compile again (``territories.json`` the same, ``fk layout``
again).

The readers (``expand.own_frame``, ``frame_shape_of``, ``planned_shape``) resolve a module
instance's frame **hull, then its claim** (the declaration when the module has one, else the
territory: since 43-territory a cell is the claim plus room, the ground the module's belts may
cross, so a declared module's frame stays its declaration), through a ``Resolver`` bound to the
design's ``Flat`` (``bind``: every module ``Inst`` and ``PortInst`` gets a ``_hull`` attribute;
``own_frame(inst)`` needs no other handle). Three rules keep it honest:

- the hull only refines: it never holds a tile outside the frame the unit was routed in (the
  declaration or the territory on the first compile, the hull itself after), so a no-op recompile
  records the same hull and re-keys nothing;
- a hull is stamped with a fingerprint of the module instance's inside (``inside_sha``: its
  declared frame, its ports, every instance and net in it, with their parameters and hints); a
  module whose inside changed drops its hull and is read as its declared or assigned frame
  again, so the ratchet never binds a module the designer is changing;
- ``fk layout FILE MODULE`` (module mode) places the inside out in the declared or assigned frame,
  never the hull (``placing_out``: the scope being placed skips the hull); a port's frame is the
  assigned or declared one too (a used port lies on the hull by construction: its carrier stands
  on the frame's edge tile).

A territory is read only while the instance stands where the placer put it (its hint, origin and
turn, equals the cell's ``at``); a hand-moved instance is read as its declaration. Stdlib only.
"""
from __future__ import annotations

import hashlib
import json
import os
import time

from fk.geom.frame import Frame

__all__ = ["bind", "declared", "FORM"]

_FILES = {}                   # abs path -> (mtime, size, data): frames.json / territories.json once
FORM = 2                      # the files' form: boxes and runs are first and last cells
LINES = 12                    # the report names at most this many new or changed hulls




def _design_of(flat):
    """The design file ``flat`` was read from, or None: no path, or a path that is no file (text
    parsed under a made-up name such as ``t.fk``). 5.0: such a Flat has no ``out`` folder: it
    used to read and write ``out/frames.json`` under the process's working directory, so one
    compile's hulls were read by any later compile that named an instance alike (the tests' ``ga``:
    a hull from routes placed by another router or other hands, and ``seal_checks`` then said the
    new routes cross the frame)."""
    path = getattr(flat, "path", None)
    if not path:
        return None
    path = os.path.abspath(path)
    return path if os.path.isfile(path) else None


# -- the fingerprint ------------------------------------------------------------------------------


def declared(inst):
    """The declared frame of a module instance or a port's module (``shape`` as a Frame, else the
    ``box``), None when it declares neither: the last source."""
    from .expand import _declared_frame
    return _declared_frame(inst)


# -- the resolver -----------------------------------------------------------------------------------
class Resolver:
    """One design's frame overlay: the hulls of ``out/frames.json`` and the cells of
    ``out/territories.json`` beside it, resolved per module instance path in the module's own
    unturned coordinates. Bound to the Flat (``flat._hull``) and to each module Inst and PortInst
    (``_hull``), so ``expand.own_frame(inst)`` finds it."""

    def __init__(self, flat):
        self.flat = flat
        self.design = _design_of(flat)
        self.placing = None              # the scope `fk layout FILE MODULE` places: no hull
        self._sha = {}
        self._hull = {}
        self._cell = {}
        self._frames = None             # the files, read once per Flat: the overlay a compile
        self._territory = None          # reads is fixed for its life (the hulls it records are
                                        # the next compile's, never a later step's of this one)
        # SPEC U1: once the route step runs on this Flat, a unit's hull is what that route placed
        # ({path: Frame in its own frame}, set by ``route._route_layout`` as each unit lands),
        # never out/frames.json: the file is a record of a compile, not an input to the next one
        self.built = None

    # -- the files


    # -- the sources


def bind(flat):
    """Bind ``flat``'s Resolver to it and to every module instance and port in it (``_hull``):
    the frame readers call this; it costs one pass over the instances once per Flat."""
    res = flat.__dict__.get("_hull")
    if res is None:
        res = Resolver(flat)
        flat.__dict__["_hull"] = res
    for inst in flat.insts.values():
        if inst.module is not None and inst.__dict__.get("_hull") is not res:
            inst.__dict__["_hull"] = res
    for port in getattr(flat, "ports", {}).values():
        if port.__dict__.get("_hull") is not res:
            port.__dict__["_hull"] = res
    return res



# -- recording ------------------------------------------------------------------------------------
