# carried: partial, from prototype/fkcore/expand.py
"""The part of fkcore.expand the router uses (partial carry; the rest is not carried)."""
from __future__ import annotations

from fk.geom.transform import Transform
from fk.geom.frame import Frame
from . import hull as hullmod
from .fragments import E, N, S, W, FragmentError
from .templates import CONTACT


_POLYGONS = {}          # shape vertices -> Frame (a polygon rasterises once per process)


def own_frame(obj):
    """The frame of a sealed module instance or of a port's module (41-hull, PLAN-ORGANIC H1-H5),
    in the module's own coordinates. 43-hull: resolved **hull, then territory, then declaration**
    (``fkcore.hull``): the achieved hull in ``out/frames.json`` when the module's inside is as it
    was built, else the territory ``fk layout`` assigned the instance (``out/territories.json``),
    else its ``shape`` polygon as a Frame or its ``box``; None when it declares neither. The
    scope ``fk layout FILE MODULE`` places, and a port, read territory then declaration (a used
    port lies on the hull by construction). ``obj`` is an ``elaborate.Inst``, a ``PortInst`` or a
    box (x0, y0, x1, y1); the overlay needs the Inst bound to its Flat (``hull.bind``, which every
    reader that has the Flat does). The box is the fast path: every rectangle reads as before."""
    if obj is None:
        return None
    if isinstance(obj, tuple):
        return Frame.from_box(*obj)
    res = obj.__dict__.get("_hull") if hasattr(obj, "__dict__") else None
    if res is not None:
        f = res.frame_of(obj)
        if f is not None:
            return f
    return _declared_frame(obj)


def _declared_frame(obj):
    """The declared frame alone: the ``shape`` polygon as a Frame (rasterised once per polygon),
    else the ``box``, else None."""
    if obj is None:
        return None
    if isinstance(obj, tuple):
        return Frame.from_box(*obj)
    shape = getattr(obj, "shape", None)
    if shape:
        key = tuple((int(x), int(y)) for x, y in shape)
        f = _POLYGONS.get(key)
        if f is None:
            f = _POLYGONS[key] = Frame.from_polygon(key)
        return f
    box = getattr(obj, "box", None)
    if box is None:
        return None
    return Frame.from_box(*box)


def belts(flat, key, side):
    """[(net, [items])] for machine ``key``: one entry per distinct net, recipe order first. A
    net of contact items (2.0: heat, ``templates.CONTACT``) is left out: it has no route, so no
    role and no attach point. An input on a net that shares a belt (``lanes``) is on the pair's
    ``A|B``: one belt."""
    hold = flat._in_hold if side == "in" else flat._out_hold
    m = flat.machines[key]
    order = list(m.needs if side == "in" else m.makes)
    lane_of = getattr(flat, "lane_of", {}) if side == "in" else {}
    # 2.0.58: one item may come from several nets (a circuit assembler handed cable by two cable
    # assemblers, each its own net): a role per net, not only the first
    # 2.1.32: the hold indexed by machine once (a scan of it all for every machine was most of a
    # megabase grid's route setup); rebuilt if the hold has changed size since
    memo = flat.__dict__.setdefault("_hold_by_key", {})
    got = memo.get(side)
    if got is None or got[0] is not hold or got[1] != len(hold):
        idx = {}
        for (k, item), nets in hold.items():
            idx.setdefault(k, []).append((item, nets))
        got = memo[side] = (hold, len(hold), idx)
    pairs = [(item, lane_of.get(net, net)) for item, nets in got[2].get(key, ())
             if item not in CONTACT for net in nets]
    pairs.sort(key=lambda p: order.index(p[0]) if p[0] in order else len(order))
    out = []
    for item, net in pairs:
        for b in out:
            if b[0] == net:
                b[1].append(item)
                break
        else:
            out.append((net, [item]))
    return out


_PORT_OUT = {"n": N, "e": E, "s": S, "w": W}


def _port_tile(port, frame, choice=None):
    """(x, y, the outward direction) of a port's tile, in the module's own frame: the recorded or
    chosen tile (``choice``), else ``pos`` along the side (0-based, as the ``port`` check and
    2.0.29's ``@n0L`` count) when the declaration pinned it, else the middle of that side.
    2.0.41: the compile chooses an unpinned port's tile facing its partner
    (``_choose_port_tiles``) and records it; this reads the record back.

    41-hull (H3): ``frame`` is the module's Frame (``own_frame``; a tuple is its box). ``pos``
    counts cells along the side from the area's first column or row. On a box, a pinned port is
    that cell of its edge; on a polygon it is the frame's outermost tile in that column or row
    (``Frame.boundary``), and a column the frame does not reach moves the port to the nearest
    boundary tile of that side (the elaborator's ``port-off-frame`` line says so). The unpinned
    default is the boundary tile nearest the middle of the side."""
    if choice is not None:
        return choice[0], choice[1], choice[2]
    if isinstance(frame, tuple):
        frame = Frame.from_box(*frame)
    side = port.side
    if frame.box is None:
        raise FragmentError(f"port {port.name}: the module's frame is empty")
    x0, y0, x1, y1 = frame.box
    lo, hi = (y0, y1) if side in ("e", "w") else (x0, x1)
    # the column (n, s) or row (e, w) a pin names: counted from the declared area's first one,
    # not the resolved frame's (a hull or a territory need not start where the declaration does)
    decl = getattr(port, "box", None) or frame.box
    dlo, dhi = (decl[1], decl[3]) if side in ("e", "w") else (decl[0], decl[2])
    k = dlo + (port.pos if port.pos is not None else (dhi - dlo + 1) // 2)  # scan: the middle cell
    if frame.is_box:
        if not lo <= k <= hi:
            raise FragmentError(f"port {port.name}: {port.at()} is off the frame (its {side} "
                                f"edge runs {lo}..{hi})")
        return _edge_tile(side, k, frame.box) + (_PORT_OUT[side],)
    tile = frame.boundary_near(side, k)
    if tile is None:
        raise FragmentError(f"port {port.name}: the module's frame is empty")
    return tile[0], tile[1], _PORT_OUT[side]


def _edge_tile(side, k, box):
    """The tile of ``side`` of ``box`` (first and last cells) in column (n, s) or row (e, w)
    ``k``, in its own cells."""
    x0, y0, x1, y1 = box
    if side in ("e", "w"):
        return (x1 if side == "e" else x0, k)
    return (k, y0 if side == "n" else y1)


def record_misfit(port, rec, frame=None):
    """Why a committed port record no longer fits its port's declaration, or None (2.0.42). A pin
    wins over a record, and a record must stand on the declared side's edge of the module's frame
    as it is now: a port moved to another side, or a frame that shrank under it, is chosen again.
    41-hull: ``frame`` is the module's Frame (default: the port's own ``shape`` or ``box``); on a
    polygon the edge is the side's boundary (``Frame.boundary``)."""
    if frame is None:
        frame = own_frame(port)
    if frame is None or frame.box is None:
        return None
    x0, y0, x1, y1 = frame.box
    if port.pos is not None:
        try:
            px, py, _out = _port_tile(port, frame)
        except FragmentError:
            return None
        if (rec.x, rec.y) != (px, py):
            return f"the pin {port.at()} moves it to {px},{py}"
        return None
    if frame.is_box:
        lo, hi = (y0, y1) if port.side in ("e", "w") else (x0, x1)
        k = rec.y if port.side in ("e", "w") else rec.x
        if not lo <= k <= hi or (rec.x, rec.y) != _edge_tile(port.side, k, frame.box):
            return (f"it is not on the {port.side} edge of the box ({x0},{y0}) ({x1},{y1}): the "
                    "port is chosen again")
        return None
    if (int(rec.x), int(rec.y)) not in frame.boundary(port.side):
        return (f"it is not on the {port.side} boundary of the shape ({frame.area} tiles in "
                f"its box ({x0},{y0}) ({x1},{y1})): the port is chosen again")
    return None


def port_edges(flat, lay, cat):
    """{end key: Connector} of the edge ports the call's nets end at (2.0.48: a port is an edge
    of its frame; pass 55, M16: every belt end at an edge port is one, ``fk.router.ends``)."""
    return dict(getattr(flat, "connectors", None) or {})


def module_fields(prototype, mods, cat):
    """The paste's item requests that put ``mods`` ([module, ...], slot by slot) into an entity
    of ``prototype``; {} for none. Written by ``Catalog.module_requests``, the one writer of
    module requests (M38: the module inventory read from the game)."""
    if not mods:
        return {}
    try:
        return {"items": cat.module_requests(prototype, mods)}
    except ValueError as err:
        raise FragmentError(f"{prototype}: modules {list(mods)}: {err}") from None
    # TEST: M38 a row machine's modules are written by Catalog.module_requests (one writer)


#: logistic chests that ask the network for their item: the request has to be in the paste, or
#: the chest asks for nothing (the V1 rehearsal's gear factory got no plates, 2026-10-20)
_REQUESTS = ("requester", "buffer")


#: what an infinity chest keeps of each of its items (``Chest<infinity>``, 47-cleanpaste): a
#: few stacks, refilled by the game every tick
INFINITY_COUNT = 1000


def hint_transform(hint) -> Transform:
    """A hint (x, y, rot) -> the ``Transform`` it stands for: the origin cell and the turn about
    it (SPEC G8, G9). The elaborator holds every hint so."""
    return Transform(_clean(hint[0]), _clean(hint[1]),
                     int(hint[2] or 0) % 4 if len(hint) > 2 else 0)


def literal_frame(inst):
    """A Literal's area (x0, y0, x1, y1), its first and last cells in its file's cells, about the
    file's cell (0, 0), its origin."""
    return tuple(inst.literal[1])


def _module_frame(flat, path, cat, frames=None):
    """(x0, y0, x1, y1), first and last cells: module instance ``path``'s area in its own cells,
    the box the module declares (2.0.28: a port list needs one before anything is placed). An
    undeclared one is the box of every placed child's placed area, stretched to reach the origin:
    its first cell no further than (0, 0), its last no nearer than (-1, -1) (``_cells``: with
    nothing placed, an area of no cells). A child with no ``@(x, y)`` hint (unplaced, or
    ``@patch``: placed in the factory frame), a pinned Literal (its entities stay where the .fkp
    has them) and one whose fragment fails (its note says why) are not in it."""
    if frames is not None and path in frames:
        return frames[path]
    if flat.insts[path].box is not None:      # a module that declares its area (2.0.28: ports)
        box = tuple(int(v) for v in flat.insts[path].box)
        if frames is not None:
            frames[path] = box
        return box
    x0 = y0 = 0
    x1 = y1 = -1
    for child in flat.scopes[path].values():
        hint = child.hints.get("at")
        own = None if hint is None else _own_frame(flat, child.path, cat, frames)
        if own is None or own[2] < own[0] or own[3] < own[1]:
            continue
        bx0, by0, bx1, by1 = hint_transform(hint).box(own)
        x0, y0, x1, y1 = min(x0, bx0), min(y0, by0), max(x1, bx1), max(y1, by1)
    if frames is not None:
        frames[path] = (x0, y0, x1, y1)
    return x0, y0, x1, y1


def _own_frame(flat, path, cat, frames):
    """An instance's area (x0, y0, x1, y1), first and last cells about its origin in its own
    cells, unturned, or None: a declared module's box, an undeclared one's children's, a
    Literal's box in its file, a fragment's box (the hull and the territory live in the same
    cells and turn about the same origin). 43-hull: binds the Flat's frame overlay on the way,
    so ``own_frame(inst)`` resolves it afterwards."""
    if flat.__dict__.get("_hull") is None:
        hullmod.bind(flat)
    inst = flat.insts[path]
    if inst.module is not None:
        return _module_frame(flat, path, cat, frames)
    return None if inst.literal is None else literal_frame(inst)


def _clean(v):
    return int(v) if float(v).is_integer() else v


def _placed_frame(flat, inst, at, hull=True):
    """A module instance's resolved frame (``own_frame``: hull, territory, declaration; with
    ``hull`` False the claim alone: territory, declaration) where ``at`` (a ``Transform``: the
    instance's own cells -> the layout's) puts it. 43-hull: a hull keeps its claim's box
    (``Frame.boxed``: the territory's or the declaration's, placed), so ``frame_of`` and the box
    every rectangle reader takes are the claim's and only the cells are the hull's. None when the
    module declares no frame."""
    res = inst.__dict__.get("_hull")
    own = own_frame(inst) if hull else \
        (res.frame_for(inst.path, hull=False) if res is not None else _declared_frame(inst))
    if own is None:
        return None
    claim = res.frame_for(inst.path, hull=False) if res is not None else None
    shape = own.placed(at)
    if claim is not None and claim is not own and claim != own:
        box = claim.placed(at).box
        if box is not None and shape.box is not None and \
                box[0] <= shape.box[0] and box[1] <= shape.box[1] and \
                shape.box[2] <= box[2] and shape.box[3] <= box[3]:
            shape = shape.boxed(box)
    return shape


def frame_shape_of(flat, lay, path, cat):
    """The Frame of a placed instance in the factory frame (41-hull, PLAN-ORGANIC H4): its own
    frame (a sealed module's ``shape`` or ``box``, a row's fragment box, a Literal's box) where
    the layout's instance record puts it (``Inst.transform``). A box
    costs no tiles; every reader (the router's keep-out, ``crosses-frame`` and ``FRAME``, the
    overlap line, the placer's taken tiles, ``fk explain``) reads this."""
    rec = lay.insts[path]
    inst = flat.insts[path]
    if flat.__dict__.get("_hull") is None:
        hullmod.bind(flat)
    # 43-hull: a hull or a territory is placed as the declared frame is, and a hull keeps its
    # claim's box
    shape = _placed_frame(flat, inst, rec.transform()) if inst.module is not None else None
    if shape is None:
        shape = Frame.from_box(*literal_frame(inst)).placed(rec.transform())
    return shape


def claim_shape_of(flat, lay, path, cat):
    """The Frame a placed sealed module instance claims (43-hull): its territory or its
    declaration, placed as ``frame_shape_of`` places it, never its hull. The unit's own frame in
    the router (``route._route_layout``'s ``sealed``: the compile key's ``width``, ``height`` and
    ``frame`` parts, the store's coordinates, the search box of its own nets) is this, so a key
    is the same wherever the same inside is built (a lab compile, ``fk compile``, the world compile
    before any hull exists); ``frame_shape_of`` (the hull) is what every other net keeps out of."""
    rec = lay.insts[path]
    inst = flat.insts[path]
    if flat.__dict__.get("_hull") is None:
        hullmod.bind(flat)
    shape = _placed_frame(flat, inst, rec.transform(), hull=False) \
        if inst.module is not None else None
    return shape if shape is not None else frame_shape_of(flat, lay, path, cat)


def frame_of(flat, lay, path, cat):
    """(x0, y0, x1, y1), first and last cells: the box of a placed instance's turned frame
    (``frame_shape_of``'s bounding box; the frame itself when it is a box)."""
    return frame_shape_of(flat, lay, path, cat).box


