"""fkcore.hull: the achieved hull and the assigned frame of a sealed module (PLAN-ORGANIC H5,
43-hull).

A sealed module's frame has three sources, each refining the last (PLAN-ORGANIC "A frame has three
sources"): the **declaration** on its module line (``box (x0,y0) (x1,y1)`` or ``shape (x,y) ...``), the
**territory** the world placer assigned its instance (``out/territories.json``, part T: one cell of
row runs per instance, in the scope's frame, with the placement the instance was given), and the
**achieved hull**: what the module actually covers once it has been laid out and routed alone as a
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
reading it is an error that says to build again (``territories.json`` the same, ``fk layout``
again).

The readers (``expand.own_frame``, ``frame_shape_of``, ``planned_shape``) resolve a module
instance's frame **hull, then its claim** (the declaration when the module has one, else the
territory: since 43-territory a cell is the claim plus room, the ground the module's belts may
cross, so a declared module's frame stays its declaration), through a ``Resolver`` bound to the
design's ``Flat`` (``bind``: every module ``Inst`` and ``PortInst`` gets a ``_hull`` attribute;
``own_frame(inst)`` needs no other handle). Three rules keep it honest:

- the hull only refines: it never holds a tile outside the frame the unit was routed in (the
  declaration or the territory on the first build, the hull itself after), so a no-op rebuild
  records the same hull and re-keys nothing;
- a hull is stamped with a fingerprint of the module instance's inside (``inside_sha``: its
  declared frame, its ports, every instance and net in it, with their parameters and hints); a
  module whose inside changed drops its hull and is read as its declared or assigned frame
  again, so the ratchet never binds a module the designer is changing;
- ``fk layout FILE MODULE`` (module mode) lays the inside out in the declared or assigned frame,
  never the hull (``laying_out``: the scope being laid out skips the hull); a port's frame is the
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

__all__ = ["frames_path", "bind", "declared", "record", "FORM"]

_FILES = {}                   # abs path -> (mtime, size, data): frames.json / territories.json once
FORM = 2                      # the files' form: boxes and runs are first and last cells
LINES = 12                    # the report names at most this many new or changed hulls


def frames_path(design):
    """``out/frames.json`` beside design file ``design``."""
    return os.path.join(os.path.dirname(os.path.abspath(design)), "out", "frames.json")


def _read_json(path):
    """A JSON file read once per change (mtime and size), {} when missing or unreadable."""
    try:
        st = os.stat(path)
    except OSError:
        _FILES.pop(path, None)
        return {}
    got = _FILES.get(path)
    if got is not None and got[0] == st.st_mtime_ns and got[1] == st.st_size:
        return got[2]
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        data = {}
    if not isinstance(data, dict):
        data = {}
    _FILES[path] = (st.st_mtime_ns, st.st_size, data)
    return data


def _read_form(path, again):
    """A frames or territories file read once per change; {} when there is none. One written
    before ``FORM`` is a ValueError that says how to get it again."""
    data = _read_json(path)
    if data and data.get("form") != FORM:
        raise ValueError(f"{path}: its boxes and runs leave their last column and row out (it "
                         f"was written before they were first and last cells): delete it and "
                         f"{again}")
    return data


def _design_of(flat):
    """The design file ``flat`` was read from, or None: no path, or a path that is no file (text
    parsed under a made-up name such as ``t.fk``). 5.0: such a Flat has no ``out`` folder: it
    used to read and write ``out/frames.json`` under the process's working directory, so one
    build's hulls were read by any later build that named an instance alike (the tests' ``ga``:
    a hull from routes laid by another router or other hands, and ``seal_checks`` then said the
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
        self.laying = None              # the scope `fk layout FILE MODULE` lays out: no hull
        self._sha = {}
        self._hull = {}
        self._cell = {}
        self._frames = None             # the files, read once per Flat: the overlay a build
        self._territory = None          # reads is fixed for its life (the hulls it records are
                                        # the next build's, never a later step's of this one)
        # SPEC U1: once the route step runs on this Flat, a unit's hull is what that route laid
        # ({path: Frame in its own frame}, set by ``route._route_layout`` as each unit lands),
        # never out/frames.json: the file is a record of a build, not an input to the next one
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


def laid_hull(flat, lay, cat, u, ents, sealed):
    """SPEC U1: the hull unit ``u`` achieves with what stands of it in ``ents`` (its own machines
    and the carriers of its nets and of every unsealed scope inside it, closed under the 1-tile
    neighbourhood, grown by its ``gap``, clipped to its claim), in its own unturned frame; None
    for a module that declares no frame. ``record`` writes the same figure."""
    from . import centres as fkpmod
    from .expand import claim_shape_of
    inst = flat.insts.get(u)
    rec = lay.insts.get(u)
    if inst is None or rec is None or inst.module is None or inst.box is None:
        return None
    tiles = set()
    for e in ents:
        owner = e.owner or ""
        if owner.startswith("~"):
            v = _unit_of(owner[1:], sealed)
        else:
            v = owner
            while v and v not in sealed:
                v = v.rsplit("/", 1)[0] if "/" in v else ""
        if v == u or v.startswith(u + "/"):
            for t in fkpmod.tiles_of(cat, e):
                tiles.add((int(t[0]), int(t[1])))
    routed_in = claim_shape_of(flat, lay, u, cat)
    gap = int((inst.hints or {}).get("gap", 0) or 0)
    hull_abs = Frame.from_tiles(tiles).grow(1 + gap).overlap(routed_in)
    return hull_abs.unplaced(rec.transform())


# -- recording ------------------------------------------------------------------------------------
def _unit_of(net, sealed):
    """The innermost sealed module instance net ``net`` is written in, "" for none."""
    parts = net.split("/")[:-1]
    found = ""
    for i in range(1, len(parts) + 1):
        pre = "/".join(parts[:i])
        if pre in sealed:
            found = pre
    return found


def record(flat, lay, cat, layout, sealed, compiled, own_all, failed, store, cinfo=None):
    """Write every sealed unit's achieved hull to ``out/frames.json`` beside the design: the one
    call ``route._route_layout`` makes once the units are laid. ``layout`` is the routed layout,
    ``sealed`` {unit path: (x0, y0, x1, y1, tiles)} the units' claimed frames, ``compiled``
    {unit path: key} the units compiled this build, ``cinfo`` the router's record of every
    sealed unit (twins included), ``own_all`` {unit: its nets}, ``failed`` {net: why}. Nothing
    is written without a ``store`` (a build; a bare ``route_layout`` call records nothing).

    The hull is not in the compile key: the unit's own frame there is its claim
    (``expand.claim_shape_of``), so a key is the same wherever the same inside is built and a
    rebuild that reads the hull stores nothing new. A unit with a failed net, with a net of its
    own the build did not lay (held by the player, skipped), or whose module declares no frame
    keeps the hull it has. -> the report lines: one per hull that is new or changed (at most
    ``LINES``), then one summary line."""
    if not store or (not cinfo and not compiled):
        return []
    design = _design_of(flat)
    if design is None:
        return []
    from . import centres as fkpmod
    from .expand import claim_shape_of
    res = bind(flat)
    res.frames()                       # the overlay this build read, fixed before the file moves
    path = frames_path(design)
    old = _read_form(path, "build again")
    hulls = dict(old.get("hulls") or {}) if isinstance(old.get("hulls"), dict) else {}
    units = sorted(set(cinfo or {}) | set(compiled), key=lambda u: (-u.count("/"), u))
    cinfo = cinfo if cinfo is not None else {}
    # every entity by the unit it belongs to: the unit's own machines, and the carriers of its
    # nets and of the nets of every unsealed scope inside it (a nested sealed unit's are its own)
    tiles_of = {}
    nets_laid = {}                      # unit -> the nets whose carriers stand in it
    for e in layout.entities.values():
        owner = e.owner
        if owner.startswith("~"):
            u = _unit_of(owner[1:], sealed)
            if u:
                nets_laid.setdefault(u, set()).add(owner[1:])
        else:
            u = owner
            while u and u not in sealed:
                u = u.rsplit("/", 1)[0] if "/" in u else ""
        if not u:
            continue
        tiles_of.setdefault(u, []).append(e)
    when = time.strftime("%Y-%m-%dT%H:%M:%S")
    lines, changed, done = [], 0, 0
    for u in units:
        inst = flat.insts.get(u)
        rec = lay.insts.get(u)
        if inst is None or rec is None or inst.module is None or inst.box is None:
            continue
        mine = list(own_all.get(u, ()))
        if any(n in failed for n in mine):
            continue
        if any(n not in mine for n in nets_laid.get(u, ())):
            continue                    # a net of its own the build did not lay: held, skipped
        ref = tuple(int(v) for v in inst.box)
        # the frame the unit's own nets were searched in: its claim (territory or declaration);
        # the hull is clipped to it and never holds a tile outside it
        routed_in = claim_shape_of(flat, lay, u, cat)
        src = res.source(u, hull=False)
        ents = [e for v, es in tiles_of.items() if v == u or v.startswith(u + "/") for e in es]
        tiles = set()
        for e in ents:
            for t in fkpmod.tiles_of(cat, e):
                tiles.add((int(t[0]), int(t[1])))
        gap = int((inst.hints or {}).get("gap", 0) or 0)
        hull_abs = Frame.from_tiles(tiles).grow(1 + gap).overlap(routed_in)
        at = rec.transform()
        own = hull_abs.unplaced(at)
        frame_own = routed_in.unplaced(at)
        decl = declared(inst)
        entry = {"module": inst.module, "inside": res.sha(u),
                 "origin": [at.x, at.y, at.rot],
                 "box": list(own.box) if own.box else None, "area": own.area,
                 "runs": [list(r) for r in own.runs()],
                 "frame": {"source": src, "area": routed_in.area,
                           "runs": [list(r) for r in frame_own.runs()]},
                 "declared": {"area": decl.area if decl is not None else None, "box": list(ref)},
                 "build": {"factory": flat.name,
                           "key": compiled.get(u) or (cinfo.get(u) or {}).get("key"),
                           "when": when}}
        was = hulls.get(u)
        same = isinstance(was, dict) and was.get("runs") == entry["runs"] \
            and was.get("inside") == entry["inside"]
        hulls[u] = entry
        done += 1
        if not same:
            changed += 1
            free = routed_in.area - own.area
            pct = (own.area * 100 // routed_in.area) if routed_in.area else 0
            if changed <= LINES:
                lines.append(f"hull      {u}: {own.area} of the {routed_in.area} tiles of its {src} "
                             f"frame ({pct} %), {free} left free")
    if not done:
        return []
    if changed > LINES:
        lines.append(f"hull      ... and {changed - LINES} more (out/frames.json has every one)")
    data = {"design": os.path.basename(design), "form": FORM, "hulls": hulls}
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = f"{path}.{os.getpid()}.tmp"
        with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(data, fh, indent=1)
        os.replace(tmp, path)
    except OSError as exc:
        return [f"hull      out/frames.json not written: {exc}"]
    _FILES.pop(path, None)
    lines.append(f"hull      {done} sealed module{'s' if done != 1 else ''} in out/frames.json: "
                 + (f"{changed} new or changed" if changed else "unchanged"))
    return lines
