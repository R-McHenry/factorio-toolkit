"""fkcore.expand: template instances -> the factory's .fkp (visible expansion), explain, unfold.

``expand_factory`` writes every placed instance's Fragment into one factory layout under the
instance's keys (``red/m0``, ``red/f0``, ``red/in1b3``): from then on they are data, not code. A
role is bound to the net its machines' endpoints sit on, which gives every carrier its ``net=``.
Placement in V1 is manual: an instance's ``@(x, y, rot r)`` hint is the top-left of its turned
frame, relative to its sub-module's own hint; a sub-module instance's ``rot`` turns its whole
contents inside the module's frame, the way a plot turns a factory (``_origin``). A MinerRow with
``@patch(resource)`` and no ``@(x, y)`` is placed on its ore by ``fkcore.placer`` (given the
terrain in the factory frame, ``ground``), after every pinned instance, so it keeps clear of them.
Unplaced instances are listed, never guessed; the routes between attach points are the router's
(the next step), so a factory expanded here has its template segments and none of the nets' own
carriers yet.

A sealed module's ports (2.0.28–2.0.41) are carriers on its frame's edge: a port's tile is the
declaration's pinned ``@side[pos]``, a committed record (``flat.port_records``: the ``.fkp``'s
``port`` lines, in the module's own frame), or — 2.0.41, PLAN-GLOBAL phase A — the tile of its
declared side **facing its partner**, chosen after every instance is placed and recorded in the
layout (``lay.ports``). An ``X | X`` port is the whole belt end, so its carrier says ``net=A|A``.
A rebuild lays the same tiles, so a parent change (a move, a turn) moves neither a port nor the
module's inside routes.

Two nets that share a belt (``lanes A | B``, 2.0) are one input belt: a consumer on either of them
gets one role bound to the pair's ``A|B``, so its belt carries both lanes (and its inserters
``A+B``: each takes from both lanes what its machine accepts). A template's own belt of two nets is
a role written ``in1|in2``: its carriers carry the two roles' nets, in1's on the left lane
(``SmelterArray``'s feed belts, where the template side-loads ore and fuel).

``explain`` prints one instance both ways: the template line and the plain entities, nets and
attach points it stands for. ``unfold`` replaces the template line with ``Literal`` and keeps every
.fkp key and line, so the world does not change; the Literal's machines are read back from its
entities. Pure, stdlib only.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass

from . import arms as armsmod
from . import avail as availmod
from . import cells
from . import fkp as fkpmod
from . import quality as _quality
from . import placer
from .codec import config_text
from .compose import frame_turn, place_piece, turn_cell
from .transform import Transform
from .frame import Frame
from . import hull as hullmod
from .fragments import E, N, S, W, FEnt, Fragment, FragmentError, Role, _finish, fragment
from .templates import CONTACT, SINGLE
from .terrain import fmt_amount

__all__ = ["belts", "fragment_of", "expand_factory", "explain", "explain_net", "unfold",
           "attach_points", "frame_of", "frame_shape_of", "planned_frame", "planned_shape",
           "frame_overlaps", "own_frame"]

#: 2.1: the core kinds that are one machine each (``templates.SINGLE``); an instance is single when
#: its kind resolves to one of them (``Assembler`` is a ``Machine``)
_SINGLE = SINGLE
_NO_DIRECTION = ("infinity-pipe",)          # fluid prototypes the game never turns
_H = {0: 0, 4: 1, 8: 2, 12: 3}
_DX = (0, 1, 0, -1)
_DY = (-1, 0, 1, 0)


def _core(inst):
    """The core kind an instance is built as (2.1, ``elaborate.core_of``)."""
    return getattr(inst, "core", None) or inst.kind


_POLYGONS = {}          # shape vertices -> Frame (a polygon rasterises once per process)


def own_frame(obj):
    """The frame of a sealed module instance or of a port's module (41-hull, PLAN-ORGANIC H1-H5),
    in the module's own coordinates. 43-hull: resolved **hull, then territory, then declaration**
    (``fkcore.hull``): the achieved hull in ``out/frames.json`` when the module's inside is as it
    was built, else the territory ``fk layout`` assigned the instance (``out/territories.json``),
    else its ``shape`` polygon as a Frame or its ``size`` box; None when it declares neither. The
    scope ``fk layout FILE MODULE`` lays out, and a port, read territory then declaration (a used
    port lies on the hull by construction). ``obj`` is an ``elaborate.Inst``, a ``PortInst`` or a
    (w, h) pair; the overlay needs the Inst bound to its Flat (``hull.bind``, which every reader
    that has the Flat does). The box is the fast path: every rectangle reads as before."""
    if obj is None:
        return None
    if isinstance(obj, tuple):
        return Frame.from_size(int(obj[0]), int(obj[1]))
    res = obj.__dict__.get("_hull") if hasattr(obj, "__dict__") else None
    if res is not None:
        f = res.frame_of(obj)
        if f is not None:
            return f
    return _declared_frame(obj)


def _declared_frame(obj):
    """The declared frame alone: the ``shape`` polygon as a Frame (rasterised once per polygon),
    else the ``size`` box, else None."""
    if obj is None:
        return None
    if isinstance(obj, tuple):
        return Frame.from_size(int(obj[0]), int(obj[1]))
    shape = getattr(obj, "shape", None)
    if shape:
        key = tuple((int(x), int(y)) for x, y in shape)
        f = _POLYGONS.get(key)
        if f is None:
            f = _POLYGONS[key] = Frame.from_polygon(key)
        return f
    size = getattr(obj, "size", None)
    if size is None:
        return None
    return Frame.from_size(int(size[0]), int(size[1]))


def _params(inst):
    """An instance's parameters with its kinds' defaults (2.1, ``elaborate.params_of``)."""
    kp = getattr(inst, "kparams", None)
    return inst.params if kp is None else kp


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
_PORT_IN = {N: S, E: W, S: N, W: E}
_LEFT = {N: W, E: N, S: E, W: S}          # the lane on the left of a belt heading d
_STEP = {N: (0, -1), E: (1, 0), S: (0, 1), W: (-1, 0)}


def _own2(t, x2, y2):
    """A centre in doubled integers (``cells.centre2``) in the layout's cells -> the same in
    the own cells of an instance placed by ``t`` (a ``Transform``): the centre of a cell goes
    where the cell goes."""
    x, y = cells.turn(x2 - 1 - 2 * t.x, y2 - 1 - 2 * t.y, -t.rot)
    return x + 1, y + 1


def _port_tile(port, frame, choice=None):
    """(x, y, the outward direction) of a port's tile, in the module's own frame: the recorded or
    chosen tile (``choice``), else ``pos`` along the side (0-based, as the ``port`` check and
    2.0.29's ``@n0L`` count) when the declaration pinned it, else the middle of that side.
    2.0.41: the build chooses an unpinned port's tile facing its partner
    (``_choose_port_tiles``) and records it; this reads the record back.

    41-hull (H3): ``frame`` is the module's Frame (``own_frame``; a (w, h) pair is its box).
    On a box, ``@n12`` is tile 12 of the north edge as always; on a polygon it is the frame's
    outermost tile in column 12 (``Frame.boundary``), and a column the frame does not reach
    moves the port to the nearest boundary tile of that side (the elaborator's
    ``port-off-frame`` line says so). The unpinned default is the boundary tile nearest the
    middle of the side."""
    if choice is not None:
        return choice[0], choice[1], choice[2]
    if isinstance(frame, tuple):
        frame = Frame.from_size(int(frame[0]), int(frame[1]))
    side = port.side
    w, h = frame.box[2] + 1, frame.box[3] + 1        # its columns and rows from the origin
    along = h if side in ("e", "w") else w
    k = port.pos if port.pos is not None else along // 2  # scan: the middle cell, whole
    if frame.is_box and frame.box[0] == 0 and frame.box[1] == 0:
        if not 0 <= k < along:
            raise FragmentError(f"port {port.name}: {port.at()} is off the frame (its {side} "
                                f"edge runs 0..{along - 1})")
        return _edge_tile(side, k, w, h) + (_PORT_OUT[side],)
    tile = frame.boundary_near(side, k)
    if tile is None:
        raise FragmentError(f"port {port.name}: the module's frame is empty")
    return tile[0], tile[1], _PORT_OUT[side]


def _edge_tile(side, k, w, h):
    """The tile ``k`` along ``side`` of a ``w`` x ``h`` frame, in its own frame."""
    if side in ("e", "w"):
        return (w - 1 if side == "e" else 0, k)
    return (k, 0 if side == "n" else h - 1)


def record_misfit(port, rec, frame=None):
    """Why a committed port record no longer fits its port's declaration, or None (2.0.42). A pin
    wins over a record, and a record must stand on the declared side's edge of the module's frame
    as it is now: a port moved to another side, or a frame that shrank under it, is chosen again.
    41-hull: ``frame`` is the module's Frame (default: the port's own ``shape`` or ``size``); on a
    polygon the edge is the side's boundary (``Frame.boundary``)."""
    if frame is None:
        frame = own_frame(port)
    if frame is None:
        return None
    w, h = frame.box[2] + 1, frame.box[3] + 1        # its columns and rows from the origin
    if port.pos is not None:
        try:
            px, py, _out = _port_tile(port, frame)
        except FragmentError:
            return None
        if (rec.x, rec.y) != (px, py):
            return f"the pin {port.at()} moves it to {px},{py}"
        return None
    if frame.is_box and frame.box[0] == 0 and frame.box[1] == 0:
        along = h if port.side in ("e", "w") else w
        k = rec.y if port.side in ("e", "w") else rec.x
        if not 0 <= k < along or (rec.x, rec.y) != _edge_tile(port.side, k, w, h):
            return f"it is not on the {port.side} edge of the {w}x{h} frame: the port is chosen again"
        return None
    if (int(rec.x), int(rec.y)) not in frame.boundary(port.side):
        return (f"it is not on the {port.side} boundary of the shape ({frame.area} tiles in "
                f"{w}x{h}): the port is chosen again")
    return None


def _port_belt(port, out):
    """The direction of a port carrier: into the module for an ``in`` port, out for an ``out``."""
    return _PORT_IN[out] if port.dir == "in" else out


def _port_out(port, belt):
    """The outward direction a port carrier's ``belt`` direction means: ``_port_belt``'s inverse
    (``_PORT_IN`` is its own inverse)."""
    return _PORT_IN[belt] if port.dir == "in" else belt


def ports_of(flat, path):
    """The port keys an instance ``path`` has, sorted (its own ports, not a child's)."""
    # 2.1.32: the keys indexed by their instance once (a scan of every port for every module was
    # most of a megabase grid's fragments); rebuilt when the ports change
    memo = flat.__dict__.get("_ports_by_inst")
    if memo is None or memo[0] != len(flat.ports) or memo[1] is not flat.ports:
        idx = {}
        for k in flat.ports:
            if "/" in k:
                idx.setdefault(k.rsplit("/", 1)[0], []).append(k)
        memo = flat.__dict__["_ports_by_inst"] = (len(flat.ports), flat.ports,
                                                   {p: sorted(ks) for p, ks in idx.items()})
    return list(memo[2].get(path, ()))


def _port_choice(flat, key):
    """The recorded tile of port ``key`` in its module's own frame, from ``flat.port_records``
    (the committed .fkp's ``port`` lines): (x, y, out, lane), or None. The record is already in
    that frame, so a parent change (a move, a turn) does not touch it."""
    if key in flat.port_tiles:
        return flat.port_tiles[key]
    rec = flat.port_records.get(key)
    if rec is None:
        return None
    port = flat.ports[key]
    if record_misfit(port, rec) is not None:      # the source moved it: chosen again, recorded anew
        return None
    choice = (int(rec.x), int(rec.y), _port_out(port, rec.dir % 16), rec.lane)
    flat.port_tiles[key] = choice
    return choice


def _point_of(flat, lay, key, cat):
    """Where a netlist endpoint stands in the factory frame, its centre in doubled integers
    (``cells.centre2``): its entity's, or for a port (2.0.48: an edge, no entity of its own) the
    cell's just inside its edge."""
    if key in flat.ports:
        if cat is None:
            return None
        # 2.1.28: only the port's own module (port_edges of every module, for each partner, was
        # ~30 s of the 20261030-2352 world's place step)
        edge = _module_edges(flat, lay, key.rsplit("/", 1)[0], cat, {}).get(key)
        return None if edge is None else cells.centre2(edge.inside)
    e = lay.entities.get(key)
    if e is None or cat is None:
        return None
    return cells.centre2(lay.xy(e), cat.size(e.name), lay.dir(e))


def _partner_points(flat, lay, key, cat=None):
    """The factory centres (doubled, ``_point_of``) of the other ends of the nets that name port
    ``key``: what the port faces, and so which tile of its side the build chooses. The
    **outside** nets come first (the
    parent's end is the partner a plot's port lines up with; the module's own route bends inside
    its frame), the inside ones only when no outside end is placed."""
    outside, inside = [], []
    scope = flat.ports[key].scope
    for item in flat.ports[key].all_items:
        for hold in (getattr(flat, "_in_hold", {}), getattr(flat, "_out_hold", {})):
            for net in hold.get((key, item), ()):
                n = flat.nets.get(net)
                if n is None:
                    continue
                mine = flat.nets[net].scope == scope
                for k, _it in list(n.drivers) + list(n.consumers):
                    if k == key:
                        continue
                    pt = _point_of(flat, lay, k, cat)
                    if pt is not None:
                        (inside if mine else outside).append(pt)
    return outside or inside


def _side_tiles(port, frame, taken):
    """The free tiles along a port's side, in a fixed order: what the build may choose from.
    41-hull: the side's boundary of the module's Frame (a box's edge, a polygon's outermost
    tiles per column or row)."""
    if isinstance(frame, tuple):
        frame = Frame.from_size(int(frame[0]), int(frame[1]))
    return [t for t in frame.boundary(port.side) if t not in taken]


def _lane_facing(belt, center, targets):
    """The lane of a one-lane port that faces its partner: L when the partner lies on the left of
    the belt's travel, R when it lies on the right (as ``fkcore.lanes`` names the lanes).
    ``center`` and ``targets`` are points in doubled integers."""
    if not targets:
        return "L"
    tx = sum(t[0] for t in targets) / len(targets)
    ty = sum(t[1] for t in targets) / len(targets)
    lx, ly = _STEP[_LEFT[belt]]
    return "L" if (tx - center[0]) * lx + (ty - center[1]) * ly > 0 else "R"


def _port_items_text(port):
    """A port's items as its record writes them: ``iron-plate``, ``iron-plate|iron-plate``."""
    left = ",".join(port.items)
    if port.right is None:
        return left
    return f"{left}|{','.join(port.right)}"


def _choose_port_tiles(flat, lay, cat=None):
    """Choose the tile of every port the declaration does not pin and no record holds, **facing its
    partner** (2.0.41, PLAN-GLOBAL phase A): the tile of the declared side nearest the other end's
    attach point, and for a one-lane port the lane on the partner's side. A recorded tile is kept as
    it is; a pinned one is kept too (a record that disagrees is a ``port`` line). Fills
    ``flat.port_tiles`` (the module's own frame), so what is laid is what the record will keep
    (2.0.48: a port is an edge, with no carrier to move; its attach points follow the choice)."""
    tiles = getattr(flat, "port_tiles", None)
    if tiles is None:
        return
    for path in sorted(lay.insts, key=fkpmod.natural_key):
        inst = flat.insts.get(path)
        if inst is None or inst.module is None or inst.size is None or path not in lay.insts:
            continue
        frame = own_frame(inst)
        at = lay.insts[path].transform()
        mine = ports_of(flat, path)
        used = set()                            # the tiles a record or a pin already holds
        for key in mine:
            if key not in tiles:
                _port_choice(flat, key)
            if key in tiles:
                used.add((tiles[key][0], tiles[key][1]))
        for key in mine:
            if key in tiles:                    # recorded, or chosen above
                continue
            port = flat.ports[key]
            x, y, out = _port_tile(port, frame)
            own = [_own2(at, tx, ty) for tx, ty in _partner_points(flat, lay, key, cat)]
            if port.pos is None:
                cands = _side_tiles(port, frame, used) or _side_tiles(port, frame, set())
                if own:
                    x, y = min(cands, key=lambda t: (_dist(t, own), t[1], t[0]))
                elif (x, y) in used:            # the middle is another port's: step aside
                    x, y = cands[0]
                out = _PORT_OUT[port.side]
            belt = _port_belt(port, out)
            if port.right is not None:
                lane = "LR"
            elif port.lane is not None:
                lane = port.lane
            else:
                lane = _lane_facing(belt, cells.centre2((x, y)), own)
            tiles[key] = (x, y, out, lane)
            used.add((x, y))


def _dist(tile, points):
    """The squared distance from a cell's centre to the nearest of ``points``, in doubled
    integers (four times the distance squared)."""
    cx, cy = cells.centre2(tile)
    return min((cx - x) ** 2 + (cy - y) ** 2 for x, y in points)


def _port_records(flat, lay):
    """Every placed port as its ``.fkp`` record (2.0.41): the tile **in the module's own frame**,
    the carrier's direction there, the lane(s) and the items. A rebuild reads the tile back
    (``flat.port_records``), so a parent change never moves a port."""
    recs = {}
    for path, rec in lay.insts.items():
        inst = flat.insts.get(path)
        if inst is None or inst.module is None or inst.size is None:
            continue
        frame = own_frame(inst)
        for key in ports_of(flat, path):
            port = flat.ports[key]
            try:
                x, y, out = _port_tile(port, frame, _port_choice(flat, key))
            except FragmentError:
                continue
            belt = _port_belt(port, out)
            choice = flat.port_tiles.get(key)
            lane = (choice[3] if choice else None) or port.lane \
                or ("LR" if port.right is not None else "L")
            key_rec = fkpmod.port_record_key(key)
            recs[key_rec] = fkpmod.PortRec(key_rec, int(x), int(y), int(belt), lane,
                                           _port_items_text(port))
    return recs


@dataclass
class PortEdge:
    """Where a port crosses its module's frame (2.0.48): the tile just ``inside`` the edge and the
    one just ``outside`` it, in the factory frame, and the crossing as the items go, ``src`` ->
    ``dst`` (outside -> inside for an ``in`` port, inside -> outside for an ``out`` one).
    ``fluid`` (2.1): the fluid of a fluid port, whose pipe crosses the edge there; None for a
    belt's port."""
    inside: tuple
    outside: tuple
    src: tuple
    dst: tuple
    fluid: str | None = None


def port_edges(flat, lay, cat):
    """{port key: PortEdge} of every placed sealed module's ports (2.0.48, Rory 2026-10-26: "our
    boundaries should be along an edge so that a port occupies zero area"). A port is no entity:
    the module's own route reaches the tile inside the edge and the parent's the tile outside it,
    and the belt crosses the edge between them."""
    out = {}
    for path in lay.insts:
        _module_edges(flat, lay, path, cat, out)
    return out


def _module_edges(flat, lay, path, cat, out):
    """``port_edges`` of the one placed module ``path``, added to ``out``: -> ``out``."""
    inst = flat.insts.get(path)
    if path in lay.insts and inst is not None and inst.module is not None \
            and inst.size is not None:
        try:
            points = attach_points(flat, lay, path, cat)
        except FragmentError:
            return out
        for role, _side, _net, (x, y, d) in points:
            key = f"{path}/{role}"
            port = flat.ports.get(key)
            if port is None or d is None:
                continue
            dx, dy = _STEP[d]
            here = (x, y)                     # the inside role's virtual belt: outside
            ahead = (here[0] + dx, here[1] + dy)
            behind = (here[0] - dx, here[1] - dy)
            fluid = port.items[0] if len(port.items) == 1 and port.right is None \
                and cat is not None and cat.is_fluid(port.items[0]) else None
            if port.dir == "in":
                out[key] = PortEdge(ahead, here, here, ahead, fluid)
            else:
                out[key] = PortEdge(behind, here, behind, here, fluid)
    return out


def _module_fragment(flat, path, cat):
    """A sealed module's ports as the router meets them: two roles per port and no entity
    (2.0.48: a port is an edge of the frame, occupying no tile). The inside role, bound to the
    module's own net, is attached at the tile just **outside** the edge, as the virtual belt that
    feeds it (an ``in`` port's driver) or that it feeds (an ``out`` port's consumer); the outside
    role, bound to the parent's net, at the tile just **inside**, the same way round. So the
    module's route reaches the inside tile, the parent's the outside one, and the belt crosses the
    edge between them; two ports that meet on one edge (a stack's cells) need nothing laid.

    The tile comes from the .fkp's port record when there is one (``_port_choice``, 2.0.41:
    recorded tiles are in the module's own frame, so a parent move keeps them). 2.0.36-2.0.47 laid
    a carrier belt on the edge tile itself: a port took a tile of the module and one each side."""
    inst = flat.insts[path]
    w, h = inst.size
    frame = own_frame(inst)
    ents, roles, binding, seen = [], {}, {}, {}
    for key in ports_of(flat, path):
        port = flat.ports[key]
        item = port.items[0] if port.items else None
        choice = _port_choice(flat, key)
        x, y, out = _port_tile(port, frame, choice)
        if (x, y) in seen and choice is None and port.pos is None:
            # 2.1.19 (the live run's LabArea, ~4480k): three `@e` ports all took the middle of
            # the side here and the module was left unplaced. An unpinned port's tile is chosen
            # after placing (_choose_port_tiles); until then it takes the free tile nearest the
            # middle
            free = _side_tiles(port, frame, set(seen))
            if free:
                mid = (w if port.side in ("n", "s") else h) // 2  # scan: the middle cell
                x, y = min(free, key=lambda t: (abs((t[0] if port.side in ("n", "s") else t[1])
                                                    - mid), t))
        if (x, y) in seen:
            raise FragmentError(f"{path}: ports {seen[(x, y)]} and {port.name} share the tile "
                                f"{x},{y}: give one a position along the side")
        seen[(x, y)] = port.name
        belt = _port_belt(port, out)          # the way the items cross the edge
        ox, oy = x + _STEP[out][0], y + _STEP[out][1]
        inside_role, outside_role = port.name, port.name + "!"
        # 2.1.31: a paired port's nets are looked up by each of its items, so a net on its right
        # lane alone binds it too (a line's far end whose left lane runs out there: the PU bay's
        # red | processing-unit belt, whose units leave and whose red circuits end)
        def held(hold):
            for it in list(port.items or [None]) + list(port.right or []):
                got = hold.get((key, it), [])
                if got:
                    return got
            return []
        if port.dir == "in":
            inner, outer = held(flat._out_hold), held(flat._in_hold)
            inside_side, outside_side = "out", "in"
        else:
            inner, outer = held(flat._in_hold), held(flat._out_hold)
            inside_side, outside_side = "in", "out"
        roles[inside_role] = Role(inside_role, inside_side, [item] if item else [], [key],
                                  [(ox, oy, belt)])
        roles[outside_role] = Role(outside_role, outside_side, [item] if item else [], [key],
                                   [(x, y, belt)])
        # 2.0.48: a paired port's lanes are a ``lanes A | B`` pair on one side: its role is the
        # pair's (both lanes come in, or go out, on the one belt across the edge). A one-item
        # port that drives one lane of a pair drives that lane's own net, as a machine does
        # (2.1.3: bound to the pair, the route took it for a belt already paired and failed)
        lane_of = getattr(flat, "lane_of", {})
        paired = port.right is not None and not port.both
        for role, nets, side in ((inside_role, inner, inside_side),
                                 (outside_role, outer, outside_side)):
            net = (nets or [None])[0]
            binding[role] = lane_of.get(net, net) if paired or side == "in" else net
    params = {k: v for k, v in inst.params.items() if k not in ("duty", "dnp")}
    return _finish(Fragment(inst.kind, params, ents, roles, (w, h))), binding


def fragment_of(flat, path, cat):
    """(Fragment, {role: net}) for template instance ``path``."""
    inst = flat.insts[path]
    if inst.kind == "Bus":
        return _bus_fragment(flat, path)
    if inst.module is not None:
        return _module_fragment(flat, path, cat)
    keys = inst.machines
    ins, outs = belts(flat, keys[0], "in"), belts(flat, keys[0], "out")
    for k in keys[1:]:
        if belts(flat, k, "in") != ins or belts(flat, k, "out") != outs:
            raise FragmentError(f"{path}: its machines sit on different nets, so no single row "
                                "belt can serve them")
    m0 = flat.machines[keys[0]]
    kind = _core(inst)
    if kind in _SINGLE:
        frag = _single(flat, keys, cat, ins, outs)
    else:
        params = {k: v for k, v in _params(inst).items() if k not in ("duty", "dnp")}
        if params.get("inserter") is not None:
            params["inserter"] = _hand_param(path, params["inserter"], cat)
        elif kind != "SmelterArray":
            # 2.0.15 (Rory, 2026-10-25): a row laid without inserter= comes in on the lowest hand
            # the network can build, and the hands step raises the connectors the flow needs more
            # of. A SmelterArray keeps its own plain default (Rory's stack).
            params["inserter"] = availmod.choose("hand", "any", need=_row_hands(inst))[0]
        if kind in ("SmelterRow", "SmelterArray"):
            params["_recipe"] = m0.recipe
            fuel = [i for i in m0.needs if i not in cat.recipe_rates(m0.recipe, 1)[0]]
            params["_fuel"] = fuel[0] if fuel else None
        if kind == "SmelterArray":
            params["_per"] = _array_column(cat, m0)
        frag = fragment(kind, params, [b[1] for b in ins], [b[1] for b in outs])
        if kind == "MinerRow" and _row_belt_leaves(flat, path, frag):
            frag = _drills_only(frag)
        _row_modules(frag, flat, path, cat)
    binding = {}
    names_in = [r for r in frag.roles if frag.roles[r].side == "in"]
    names_out = [r for r in frag.roles if frag.roles[r].side == "out"]
    for name, (net, _items) in zip(names_in, ins):
        binding[name] = net
    for name, (net, _items) in zip(names_out, outs):
        binding[name] = net
    return frag, binding


def _port_carriers(flat, path, ents):
    """3.0, Literal ports: {carrier group net: the net its port is on}. A port's whole group of
    touching pipes (or belts) carries the net that names the port, so the router keeps every
    other net off it, as off any net's pipe."""
    ports = getattr(flat, "_lit_ports", {}).get(path)
    if not ports:
        return {}
    group = {e.key: e.attrs.get("net") for e in ents}
    out = {}
    for key, _side in ports.values():
        nets = {n for hold in (getattr(flat, "_out_hold", {}), getattr(flat, "_in_hold", {}))
                for (k, _i), ns in hold.items() if k == key for n in ns}
        if len(nets) == 1 and group.get(key):
            out[group[key]] = nets.pop()
    return out


def _row_belt_leaves(flat, path, frag):
    """3.0 (drills in cells): True when a MinerRow's own out belt would run out of the frame its
    module declares (``size WxH``): a drill in a cell, where the cell's through-belt is the
    drills' belt. A row anywhere else keeps its belt."""
    if "/" not in path:
        return False
    parent = flat.insts.get(path.rsplit("/", 1)[0])
    hint = flat.insts[path].hints.get("at")
    if parent is None or parent.size is None or hint is None:
        return False
    w, h = parent.size
    for ax, ay, ad in frag.roles["out"].attach:
        rot = int(hint[2]) % 4
        x, y = turn_cell(ax, ay, rot, frag.size)
        hd = cells.quarters(cells.turn_dir(ad, rot))
        tx = x + hint[0] + (0, 1, 0, -1)[hd]
        ty = y + hint[1] + (-1, 0, 1, 0)[hd]
        if not (0 <= tx < w and 0 <= ty < h):
            return True
    return False


def _drills_only(frag):
    """A MinerRow without its belt: its drills drive the out net by dropping on their drop tiles,
    and the router lays the belt over them (``lanesearch.LaneJob.mines``)."""
    ents = [e for e in frag.entities if e.role != "out"]
    out = frag.roles["out"]
    roles = dict(frag.roles, out=Role("out", "out", out.items, out.machines, [(0, 0, None)]))
    return _finish(Fragment(frag.kind, dict(frag.params), ents, roles, frag.size))


#: the module inventory of each machine kind, as the paste's ``items`` names it (2.0)
_MODULE_INVENTORY = {"assembling-machine": 4, "furnace": 4, "mining-drill": 2, "lab": 3,
                     "beacon": 1}


def _module_fields(m, cat):
    """``modules=`` (``templates.with_modules``) as the paste's item requests: robots bring the
    modules and put them in the machine's slots (Codex's lab run, 2026-10-28)."""
    mods = m.extra.get("modules")
    if not mods:
        return {}
    inv = _MODULE_INVENTORY.get(cat.kind(m.prototype), 4)
    per = {}
    for slot, name in enumerate(mods):
        per.setdefault(name, []).append({"inventory": inv, "stack": slot, "count": 1})
    return {"items": [{"id": {"name": _quality.base(name), "quality": _quality.quality_of(name)},
                       "items": {"in_inventory": spots}} for name, spots in per.items()]}


def _row_modules(frag, flat, path, cat):
    """A row's machines get their modules' requests, as a single machine's do (``_machine_attrs``)."""
    for e in frag.entities:
        m = flat.machines.get(f"{path}/{e.local}")
        if e.role is None and m is not None:
            fields = _module_fields(m, cat)
            if fields:
                e.attrs["config"] = config_text(fields)


def _row_hands(inst):
    """How many short hands a row instance lays, at least: one per machine, which is what the
    availability choice must be able to build (two for a two-handed row, but the row's machine count
    is the number that matters for stock)."""
    return max(len(inst.machines), 1)


def _hand_param(path, want, cat):
    """A row's ``inserter=``: the prototype it names, checked, or the one ``any`` picks now
    (``fkcore.avail``: the best hand the network can build, else the best it can make)."""
    got, _note = availmod.choose("hand", want)
    if not cat.has_entity(got):
        raise FragmentError(f"{path}: inserter={want}: no prototype {got!r} in the catalog")
    if cat.kind(got) != "inserter":
        raise FragmentError(f"{path}: inserter={want}: {got} is a {cat.kind(got)}, not an inserter "
                            "(inserter, fast-inserter, long-handed-inserter, bulk-inserter, ... "
                            "or any)")
    return str(got)


def _array_column(cat, m):
    """How many of machine ``m`` one SmelterArray column holds: as many as one yellow lane of
    their main ingredient feeds (24 stone furnaces on ore: 7.5/s at 0.3125 each, Rory's stack)."""
    from .lanes import lane_rate
    main = [r for i, r in m.needs.items() if i in cat.recipe_rates(m.recipe, 1)[0]]
    if not main or max(main) <= 0:
        return 24
    return max(1, int(lane_rate(cat, "transport-belt") / max(main) + 1e-9))


def _bus_fragment(flat, path):
    """A Bus: its ports' sides turned by its own rot (they are compass sides of the frame its
    hint is written in: the factory's, or its module's, which turns them with everything in it),
    a stub for each port a net names, bound to that net; its belts and splitters on its own net
    (``elaborate._bus_nets``)."""
    inst = flat.insts[path]
    item = inst.params.get("item")
    binding, used = {"pool": path}, set()
    for key in inst.machines:
        port = flat.machines[key].extra["port"]
        hold = flat._in_hold if port == "load" else flat._out_hold
        nets = [n for n in hold.get((key, item), ()) if n != path]
        if nets:
            local = key.rsplit("/", 1)[1]
            binding[local] = nets[0]
            used.add(local)
    params = {k: v for k, v in inst.params.items() if k not in ("duty", "dnp")}
    params.update(_rot=int((inst.hints.get("at") or (0, 0, 0))[2]), _used=used,
                  _mouths=sorted(local for local in used if local.startswith("in")))
    return fragment("Bus", params, [], []), binding


def _rot_of(flat, path):
    """An instance's absolute rot: its own and every enclosing module's (0 where unplaced)."""
    parts = path.split("/")
    rot = 0
    for i in range(len(parts), 0, -1):
        hint = flat.insts["/".join(parts[:i])].hints.get("at")
        if hint is not None:
            rot += int(hint[2])
    return rot % 4


def _single(flat, keys, cat, ins, outs):
    m = flat.machines[keys[0]]
    w, h = cat.size(m.prototype)
    local = keys[0].rsplit("/", 1)[1]
    attrs = _machine_attrs(m)
    fields = _module_fields(m, cat)
    if fields:
        attrs["config"] = config_text(fields)
    # facing north, its frame's first cell is its footprint's: the origin is that far in
    nb = cells.north_box((w, h))
    at = (-nb[0], -nb[1])
    ents = [FEnt(local, m.prototype, at, _facing(m, cat), None, attrs)]
    roles = {}
    for i, (_net, items) in enumerate(ins):
        roles[f"in{i + 1}"] = Role(f"in{i + 1}", "in", items, [local], [at + (None,)])
    for i, (_net, items) in enumerate(outs):
        name = "out" if i == 0 else f"out{i + 1}"
        roles[name] = Role(name, "out", items, [local], [at + (None,)])
    return _finish(Fragment(flat.insts[keys[0].rsplit("/", 1)[0]].kind, {}, ents, roles, (w, h)))


def _facing(m, cat):
    """N for a machine on a fluid net (its pipe connections turn with it, so ``rot`` in the hint
    turns it); None, as before, for every other single machine."""
    fluid = any(cat.is_fluid(i) for i in list(m.needs) + list(m.makes))
    if fluid and cat.has_fluid_boxes(m.prototype) and m.prototype not in _NO_DIRECTION:
        return 0
    return None


def _machine_attrs(m):
    attrs = {}
    if m.recipe:
        # 4.1: the recipe's quality rides on its key, the machine's own on quality=
        attrs["recipe"] = _quality.key(m.recipe, m.extra.get("recipe_quality"))
    if m.extra.get("quality"):
        attrs["quality"] = m.extra["quality"]
    for k in ("resource", "role", "fuel", "fluid"):
        if k in m.extra:
            attrs[k] = m.extra[k]
    if m.drain is not None:
        attrs["rate"] = _num(m.drain)
    if m.makes and not m.recipe and not m.source and "resource" not in m.extra:
        attrs["rate"] = _num(next(iter(m.makes.values())))
    if m.source and "item" not in attrs and m.makes and not m.extra.get("buffer"):
        attrs["item"] = next(iter(m.makes))
    if m.takes is not None and m.sink and len(m.takes) == 1:
        attrs["item"] = next(iter(m.takes))
    fields = {}
    if m.extra.get("role") in _REQUESTS and m.makes:
        item = next(iter(m.makes))
        attrs["item"] = item
        fields.update(_request_fields(list(m.makes), m.extra.get("request"), m.makes[item],
                                      m.extra.get("max")))
        if m.extra.get("trash"):
            fields["request_filters"]["trash_not_requested"] = True
    elif m.extra.get("role") == "infinity" and m.makes:
        # 47-cleanpaste: an infinity chest holds its items at a count (the game's
        # infinity_settings), where things are free
        items = list(m.makes)
        attrs["item"] = items[0]
        fields["infinity_settings"] = {
            "remove_unfiltered_items": True,
            "filters": [{"index": k + 1, "name": _quality.base(it),
                         "quality": _quality.quality_of(it), "count": INFINITY_COUNT,
                         "mode": "exactly"} for k, it in enumerate(items)]}
    if m.extra.get("limit") is not None:
        fields["bar"] = int(m.extra["limit"])    # the chest's inventory bar: its usable slots
    if fields:
        attrs["config"] = config_text(fields)
    return attrs


#: logistic chests that ask the network for their item: the request has to be in the paste, or
#: the chest asks for nothing (the V1 rehearsal's gear factory got no plates, 2026-10-20)
_REQUESTS = ("requester", "buffer")
#: what an infinity chest keeps of each of its items (``Chest<infinity>``, 47-cleanpaste): a
#: few stacks, refilled by the game every tick
INFINITY_COUNT = 1000


def _request_fields(item, request, rate, most=None):
    """The game's ``request_filters`` for one item, or a list of them (``item="a,b"``): each at
    the same count, ``request=`` if given, else a minute of the chest's ``rate`` (at least 10),
    else 100; ``most`` (2.0, ``max=``) is each filter's upper bound, ``max_count``, which the
    count is clamped to (the game refuses a request with count > max_count)."""
    if request is not None:
        count = int(request)
    elif rate is not None and not math.isinf(rate):
        count = max(10, math.ceil(rate * 60))  # scan: an item count
    else:
        count = 100
    items = item if isinstance(item, list) else [item]
    top = {} if most is None else {"max_count": int(most)}
    if top:
        count = min(count, top["max_count"])
    return {"request_filters": {"sections": [{"index": 1, "filters": [
        dict({"index": k + 1, "name": _quality.base(it), "quality": _quality.quality_of(it),
              "comparator": "=", "count": count}, **top)
        for k, it in enumerate(items)]}]}}


def _request_config(item, request, rate):
    """``_request_fields`` as the ``config`` attr the codec writes."""
    return config_text(_request_fields(item, request, rate))


def _param_text(v):
    if v is True:
        return "true"
    if isinstance(v, list):
        return "|".join(str(x) for x in v)
    if isinstance(v, float):
        return _num(v)
    return str(v)


def _num(v):
    """A real number (a rate, a parameter) as the text writes it: a whole one without a point."""
    v = float(v)
    return str(int(v)) if v == int(v) else repr(v)


def _cells(b):
    """A frame's box (x0, y0, x1, y1, first and last cells) as its first cell and its columns
    and rows. An unsized module with nothing placed in it has a frame of no cells, written with
    its last cell one before its first: (0, 0, -1, -1)."""
    return b[0], b[1], b[2] - b[0] + 1, b[3] - b[1] + 1


def _turned(t, b):
    """The box ``b`` (first and last cells) where ``t`` (a ``Transform``) puts it. A box of no
    cells (``_cells``) keeps none and lands where its first cell would."""
    x0, y0, w, h = _cells(b)
    rot = t.rot
    if rot == 0:
        fx, fy = t.x + x0, t.y + y0
    elif rot == 1:
        fx, fy = t.x - (y0 + h - 1), t.y + x0
    elif rot == 2:
        fx, fy = t.x - (x0 + w - 1), t.y - (y0 + h - 1)
    else:
        fx, fy = t.x + y0, t.y - (x0 + w - 1)
    if rot % 2:
        w, h = h, w
    return fx, fy, fx + w - 1, fy + h - 1


def hint_transform(hint) -> Transform:
    """A hint (x, y, rot) as the elaborator holds one (``lang.cell_hint``: the grid corner a
    turn is about) -> the ``Transform`` it stands for: the origin cell and the turn about it."""
    from . import lang
    x, y, rot = lang.hint_cell(hint[0], hint[1], int(hint[2] or 0) % 4 if len(hint) > 2 else 0)
    return Transform(x, y, rot)


def transform_hint(t):
    """The inverse of ``hint_transform``: -> (x, y, rot) as the elaborator holds a hint."""
    from . import lang
    return lang.cell_hint(t.x, t.y, t.rot)


def corner_hint(hint, frame):
    """An origin hint (x, y, rot) of an instance whose own frame is ``frame`` (x0, y0, x1, y1,
    first and last cells, unturned) -> the corner hint the layout tools place by: the first cell
    of the frame where ``hint_transform(hint)`` puts it, less the frame's own (x0, y0), which
    ``_turn_box`` adds back."""
    rot = int(hint[2]) % 4
    if not rot:
        return hint
    b = _turned(hint_transform(hint), frame)
    return _clean(b[0] - frame[0]), _clean(b[1] - frame[1]), hint[2]


def origin_hint(hint, frame):
    """The inverse of ``corner_hint``: a corner hint -> the origin hint that places the same."""
    x, y, rot = hint
    rot = int(rot) % 4
    if not rot:
        return hint
    b = _turned(hint_transform((0, 0, rot)), frame)
    return _clean(x + frame[0] - b[0]), _clean(y + frame[1] - b[1]), hint[2]


def corner_transform(at, size) -> Transform:
    """The ``Transform`` of an instance the layout tools place by its corner: ``at`` (x, y,
    rot), the first cell of its turned frame, and ``size`` (w, h), its own frame from (0, 0).
    Its own cell (0, 0) lands on the transform's (x, y): what an ``fkp.Inst`` records."""
    x, y, rot = at
    rot = int(rot) % 4
    lx, ly = _turned(Transform(0, 0, rot), (0, 0, int(size[0]) - 1, int(size[1]) - 1))[:2]
    return Transform(x - lx, y - ly, rot)


def designer_hint(flat, path, hint):
    """An origin hint (x, y, rot) of instance ``path`` as the elaborator laid it -> as the
    designer writes it (5.1, ``box``): a box module's inside stands shifted by its frame's corner
    (``elaborate._shifted``), and its own origin by that corner turned (``_shift_hint``)."""
    x, y, rot = hint
    parent = path.rpartition("/")[0]
    up = flat.insts.get(parent)
    if up is not None and (up.hints or {}).get("box"):
        x, y = x + up.hints["box"][0], y + up.hints["box"][1]
    own = (flat.insts[path].hints or {}).get("box")
    if own:
        dx, dy = cells.turn(own[0], own[1], int(rot))
        x, y = x - dx, y - dy
    return _clean(x), _clean(y), rot


def cell_of_hint(flat, cat, path, hint):
    """The ``@(x, y, rot r)`` to write for instance ``path`` whose origin hint, as the layout code
    holds it, is ``hint``: its origin cell (``lang.cell_hint`` and ``elaborate._machine_hint``,
    undone)."""
    from . import lang
    x, y, rot = lang.hint_cell(*hint)
    inst = flat.insts.get(path)
    if inst is not None and is_single(inst) and len(inst.machines) == 1:
        nb = cells.north_box(cat.size(flat.machines[inst.machines[0]].prototype))
        dx, dy = cells.turn(nb[0], nb[1], int(rot))
        x, y = x - dx, y - dy
    return _clean(x), _clean(y), rot


def module_sizes(flat):
    """{instance path: (w, h)}: every sealed module instance's declared frame, its columns and
    rows."""
    return {p: (int(i.size[0]), int(i.size[1])) for p, i in flat.insts.items()
            if i.module is not None and i.size is not None}


def literal_frame(inst):
    """A Literal's frame (x0, y0, x1, y1), its first and last cells in its file's coordinates."""
    _ents, (w, h), (fx, fy) = inst.literal[:3]
    return fx, fy, fx + w - 1, fy + h - 1


def is_single(inst):
    """A single machine: a Chest, a Pump, an inserter: one entity, no frame to grow."""
    return inst.module is None and inst.kind != "Literal" and _core(inst) in _SINGLE


def origin_hints(flat, cat, final=True):
    """Every turned instance's ``@(x, y, rot r)`` read as its origin,
    turned into the corner hint the layout code places by, innermost first (an instance's frame
    is its children's, placed). The hint as written stays in ``hints["origin"]``; an instance
    that has one is done. A turned instance waits while a turned instance inside it waits.
    ``final`` False (elaboration's early pass, before the nets are resolved): an instance whose
    frame isn't known yet waits for the final pass. -> notes, one per turned instance the final
    pass can't place by its origin (its hint is left as written)."""
    notes = []
    frames, waiting = {}, []
    for path in sorted(flat.insts, key=lambda p: (-p.count("/"), p)):
        inst = flat.insts[path]
        hint = (inst.hints or {}).get("at")
        if hint is None or "origin" in inst.hints:
            continue
        if inst.kind == "Literal" and inst.literal is not None:
            # a Literal's origin is its file's (0, 0) (a box cut's too), not its top-left tile:
            # a blueprint that grows west or north keeps every entity where it was
            frame = literal_frame(inst)
            x, y, rot = corner_hint(hint, frame)
            inst.hints = dict(inst.hints, at=(_clean(x + frame[0]), _clean(y + frame[1]), rot),
                              origin=hint)
            continue
        if not int(hint[2]) % 4:
            continue
        if any(w.startswith(path + "/") for w in waiting):
            waiting.append(path)
            if final:
                notes.append(f"{path}: @({hint[0]}, {hint[1]}, rot {hint[2]}) is placed by its "
                             "corner, not its origin: a turned piece inside it is")
            continue
        try:
            frame = _own_frame(flat, path, cat, frames)
        except Exception as exc:             # noqa: BLE001 - a frame the layout can't know yet
            frame, why = None, str(exc)
        else:
            why = "its frame isn't known"
        if frame is None:
            waiting.append(path)
            if final:
                notes.append(f"{path}: @({hint[0]}, {hint[1]}, rot {hint[2]}) is placed by its "
                             f"corner, not its origin: {why}")
            continue
        inst.hints = dict(inst.hints, at=corner_hint(hint, frame), origin=hint)
    return notes


def _origin(flat, path, cat=None, size=(0, 0), frames=None):
    """Absolute (x, y, rot) of an instance, None when it has no ``@(x, y)`` hint. ``size`` is
    its own frame (w, h), unturned.

    A module instance ``@(x, y, rot r)`` turns its whole contents r quarter turns clockwise inside
    its frame (``_module_frame``), the way a plot turns a factory: a child's turned frame lands
    where turning the module's frame puts it, then moves by (x, y), and the child's rot adds the
    module's. Under unturned modules only the hints add up, so ``size`` and ``cat`` (for the
    module frames; ``frames`` caches them) matter only under a turned one."""
    hint = flat.insts[path].hints.get("at")
    if hint is None:
        return None
    rot = int(hint[2]) % 4
    w, h = size if rot % 2 == 0 else size[::-1]
    box = (hint[0], hint[1], hint[0] + w - 1, hint[1] + h - 1)
    parts = path.split("/")
    for i in range(len(parts) - 1, 0, -1):            # the innermost module first
        mod = "/".join(parts[:i])
        mx, my, mr = flat.insts[mod].hints.get("at") or (0, 0, 0)
        mr = int(mr) % 4
        if mr:
            box = _turn_box(box, mr, _module_frame(flat, mod, cat, frames))
        box = (box[0] + mx, box[1] + my, box[2] + mx, box[3] + my)
        rot += mr
    return _clean(box[0]), _clean(box[1]), rot % 4


def _turn_box(box, rot, frame):
    """``box`` (x0, y0, x1, y1, first and last cells) inside ``frame`` (the same) turned ``rot``
    quarter turns clockwise, the turned frame's first cell on the frame's own."""
    about = hint_transform((0, 0, rot))
    t = _turned(about, frame)
    return _turned(Transform(about.x + frame[0] - t[0], about.y + frame[1] - t[1], rot), box)


def _module_frame(flat, path, cat, frames=None):
    """(x0, y0, x1, y1), first and last cells: module instance ``path``'s frame in its own
    coordinates, or the frame the module declares with ``size WxH`` (2.0.28: a port list needs a
    frame before anything is placed). An undeclared one is the box of every placed child's
    turned frame, stretched to reach the origin: its first cell no further than (0, 0), its last
    no nearer than (-1, -1) (``_cells``: with nothing placed, a frame of no cells). A child with no ``@(x, y)``
    hint (unplaced, or
    ``@patch``: placed in the factory frame), a pinned Literal (its entities stay where the
    .fkp has them) and one whose fragment fails (its note says why) are not in it."""
    if frames is not None and path in frames:
        return frames[path]
    if flat.insts[path].size is not None:      # a module that declares its frame (2.0.28: ports)
        w, h = flat.insts[path].size
        if frames is not None:
            frames[path] = (0, 0, w - 1, h - 1)
        return 0, 0, w - 1, h - 1
    x0 = y0 = 0
    x1 = y1 = -1
    for child in flat.scopes[path].values():
        hint = child.hints.get("at")
        own = None if hint is None else _own_frame(flat, child.path, cat, frames)
        if own is None:
            continue
        w, h = _cells(own)[2:]
        if int(hint[2]) % 2:
            w, h = h, w
        bx, by = hint[0] + own[0], hint[1] + own[1]
        x0, y0, x1, y1 = min(x0, bx), min(y0, by), max(x1, bx + w - 1), max(y1, by + h - 1)
    if frames is not None:
        frames[path] = (x0, y0, x1, y1)
    return x0, y0, x1, y1


def _own_frame(flat, path, cat, frames):
    """An instance's unturned frame (x0, y0, x1, y1), first and last cells in its own
    coordinates, or None: the reference box the layout tools turn it in (a declared module's
    ``(0, 0, W - 1, H - 1)``; the hull and the
    territory live inside the same coordinates and turn about the same origin). 43-hull: binds
    the Flat's frame overlay on the way, so ``own_frame(inst)`` resolves it afterwards."""
    if flat.__dict__.get("_hull") is None:
        hullmod.bind(flat)
    inst = flat.insts[path]
    if inst.module is not None:
        return _module_frame(flat, path, cat, frames)
    if inst.kind == "Literal":
        return None if inst.literal is None else \
            (0, 0, inst.literal[1][0] - 1, inst.literal[1][1] - 1)
    try:
        frag, _binding = fragment_of(flat, path, cat)
    except FragmentError:
        return None
    return (0, 0, frag.size[0] - 1, frag.size[1] - 1)


def own_size(flat, path, cat):
    """(w, h): the columns and rows of a placed instance's own frame from (0, 0), the box the
    layout tools turn it in; None when it has none (``_own_frame``)."""
    own = _own_frame(flat, path, cat, flat.__dict__.setdefault("_own_frames", {}))
    return None if own is None else _cells(own)[2:]


def expand_factory(flat, cat, previous=None, ground=None, log=None, checks=None):
    """-> (factory Layout, notes). ``previous`` supplies a Literal's pinned entities. ``ground``
    (a ``terrain.FrameGround``: blocked tiles, ore and the plot, in the factory frame) places the
    ``@patch`` rows; ``log`` (a list) gets one line per row placed that way, and ``checks`` (a
    list) a ``(code, path, msg)`` per check line they raise (``mixed-patch``, M1)."""
    lay = fkpmod.Layout("factory", flat.name)
    notes = []
    xmax = ymax = 0
    xmin = ymin = 0                             # 5.1: the extent reaches behind the origin too
    on_patch = []
    frames = {}                                 # module path -> its frame, for turned modules
    for path, inst in flat.insts.items():
        if inst.module is not None:
            # 2.0.36: a sealed module's ports are carriers and attach points, so the router meets it
            # at its frame's tiles; its children are placed on their own below (frame_of knows the
            # module's frame either way).
            if inst.size is None:
                continue
            at = corner_transform(_origin(flat, path, cat, inst.size, frames) or (0, 0, 0),
                                  inst.size)
            try:
                frag, binding = _module_fragment(flat, path, cat)
            except FragmentError as exc:
                notes.append(f"{path}: {exc}")
                continue
            for e in _put(lay, path, inst, frag, binding, at, notes, cat):
                xmax, ymax = _grow(cat, lay, e, xmax, ymax)
            # 2.0.48: a port lays nothing, so the frame itself counts toward the layout's size
            # (the layout's size is a count: one past the frame's last cell)
            fx0, fy0, fx1, fy1 = frame_of(flat, lay, path, cat)
            xmax, ymax = max(xmax, fx1 + 1), max(ymax, fy1 + 1)
            xmin, ymin = min(xmin, fx0), min(ymin, fy0)
            continue
        if inst.kind == "Literal" and inst.literal is not None:
            # imported from a file: placed by its hint like any fragment, keys from the import
            ents, size, _file_corner, sig = inst.literal
            at = corner_transform(_origin(flat, path, cat, size, frames) or (0, 0, 0), size)
            params = {k: _param_text(v) for k, v in inst.params.items()}
            lay.insts[path] = fkpmod.Inst(path, "Literal", params, at.x, at.y, at.rot, sig)
            carry = _port_carriers(flat, path, ents)
            for e in ents:
                # a Literal's entities stand in its own frame (their own node)
                (x, y), d = place_piece(cat, e.name, e.xy(e.node), e.d(e.node), at)
                attrs = dict(armsmod.turned(e.attrs, at.rot))
                if attrs.get("net") in carry:
                    attrs["net"] = carry[attrs["net"]]
                placed = lay.put(e.key, e.name, x, y, d, attrs)
                xmax, ymax = _grow(cat, lay, placed, xmax, ymax)
            continue
        if inst.kind == "Literal":
            if previous is None or path not in previous.insts:
                notes.append(f"{path}: a Literal needs its entities from the previous .fkp")
                continue
            lay.insts[path] = previous.insts[path]
            for key, e in previous.entities.items():
                if e.owner == path:
                    x, y = previous.xy(e)
                    placed = lay.put(e.key, e.name, x, y, previous.dir(e), dict(e.attrs))
                    xmax, ymax = _grow(cat, lay, placed, xmax, ymax)
            continue
        if "at" not in inst.hints and "patch" in inst.hints:
            on_patch.append(path)
            continue
        if "at" not in inst.hints:
            notes.append(f"{path}: unplaced (no @(x, y) hint)")
            continue
        try:
            frag, binding = fragment_of(flat, path, cat)
        except FragmentError as exc:
            notes.append(str(exc) if str(exc).startswith(path) else f"{path}: {exc}")
            continue
        at = corner_transform(_origin(flat, path, cat, frag.size, frames), frag.size)
        for e in _put(lay, path, inst, frag, binding, at, notes, cat):
            xmax, ymax = _grow(cat, lay, e, xmax, ymax)
    for path in on_patch:
        at, line, frag, binding, more = _on_patch(flat, lay, path, cat, ground)
        if at is None:
            notes.append(line)
            continue
        if log is not None:
            log.append(line)
        if checks is not None and more.get("check"):
            checks.append(more["check"])
        for e in _put(lay, path, flat.insts[path], frag, binding, at, notes, cat,
                      skip=more.get("skip", ()), extra=more.get("attrs")):
            xmax, ymax = _grow(cat, lay, e, xmax, ymax)
    # 2.0.41 (PLAN-GLOBAL phase A): every port's tile, chosen facing its partner where neither a
    # pin nor a committed record holds it, and recorded in the .fkp under the port's own key
    _choose_port_tiles(flat, lay, cat)
    lay.ports = _port_records(flat, lay)
    for e in lay.entities.values():
        for tx, ty in lay.cells(cat, e):
            xmin, ymin = min(xmin, tx), min(ymin, ty)
    lay.size = (xmax, ymax)
    lay.low = (int(xmin), int(ymin))           # 5.1 (ISOTROPY-AUDIT rule 1): the extent box
    return lay, notes


def role_net(binding, role):
    """The ``net=`` of a carrier that works ``role``: its net, or for a template's belt of two
    nets (``in1|in2``) both, in1's on the left lane; None when a role has none."""
    if "|" not in role:
        return binding.get(role)
    nets = [binding.get(r) for r in role.split("|")]
    return None if None in nets else fkpmod.pair_net(*nets)


def _put(lay, path, inst, frag, binding, at, notes, cat=None, skip=(), extra=None):
    """Write one fragment into ``lay`` under its keys, placed by ``at`` (a ``Transform``: its
    own cells -> the layout's); -> the entities added. A carrier
    without lanes (an inserter) on a belt of two nets carries both (``ore+fuel``). ``skip``:
    locals left out (a drill on a mixed patch, M1); ``extra``: {local: attrs} set on top."""
    rot = at.rot
    params = {k: _param_text(v) for k, v in inst.params.items()}
    lay.insts[path] = fkpmod.Inst(path, inst.kind, params, at.x, at.y, rot, frag.sig)
    added = []
    for fe in frag.entities:
        if fe.local in skip:
            continue
        (x, y), d = place_piece(cat, fe.name, fe.cell, fe.d, at)
        attrs = dict(armsmod.turned(fe.attrs, rot))
        if extra and fe.local in extra:
            attrs.update(extra[fe.local])
        if fe.role is not None:
            net = role_net(binding, fe.role)
            if net is None:
                notes.append(f"{path}/{fe.local}: role {fe.role} has no net (no-feed/no-taker)")
                continue
            if "|" in net and cat is not None and cat.has_entity(fe.name) \
                    and cat.kind(fe.name) not in fkpmod.LANE_TYPES:
                net = fkpmod.hand_net(net)
            attrs["net"] = net
        added.append(lay.put(f"{path}/{fe.local}", fe.name, x, y, d, attrs))
    return added


def _taken(flat, lay, cat):
    """Tiles a row placed now must keep clear of: every entity, every placed instance's frame
    and the tiles its routes start or end on."""
    taken = set()
    for e in lay.entities.values():
        taken |= lay.cells(cat, e)
    for path, rec in lay.insts.items():
        if rec.kind == "Literal" or path not in flat.insts:
            continue
        taken |= frame_shape_of(flat, lay, path, cat).tiles()  # scan: a Frame's cells
        for _role, side, _net, (x, y, d) in attach_points(flat, lay, path, cat):
            if d is None:
                continue
            k, sign = _H[int(d)], (1 if side == "out" else -1)
            taken.add((x + sign * _DX[k], y + sign * _DY[k]))
    return taken


def _patch_span(res, ore, where):
    xs, ys = [t[0] for t in ore], [t[1] for t in ore]
    w, h = max(xs) - min(xs) + 1, max(ys) - min(ys) + 1
    return f"the {res} in {where} spans {w}x{h}, long axis {'E-W' if w >= h else 'N-S'}"


def _drill_of(frag, cat):
    return next((fe.name for fe in frag.entities if cat.kind(fe.name) == "mining-drill"), None)


def _row_maker(flat, inst, frag):
    outs = [b[1] for b in belts(flat, inst.machines[0], "out")]

    def make(k):
        return fragment("MinerRow", dict(frag.params, n=k), [], outs)
    return make


def _on_patch(flat, lay, path, cat, ground):
    """(at, report line, fragment, binding, more) for a ``@patch`` row; at (a ``Transform``, the
    row's placement: ``placer.Spot.transform``) is None when it can't be placed, and the line
    says why (and how many drills would fit: n is never changed).
    ``more`` (PLAN-ORGANIC M1, a mixed patch with no clean spot): ``skip``, the drills left out
    (their mining area reaches another resource and the drill has no resource filter);
    ``attrs``, {local: {resource_filter}} for a drill that has one; ``check``, the
    ``("mixed-patch", path, msg)`` line."""
    inst = flat.insts[path]
    res = inst.hints["patch"]
    if _core(inst) != "MinerRow":
        return None, f"{path}: @patch places MinerRow rows only; give it an @(x, y) hint", \
            None, None, {}
    mines = _params(inst).get("resource")
    if mines != res:
        return None, f"{path}: @patch({res}), but the row mines {mines}", None, None, {}
    if ground is None:
        return None, (f"{path}: @patch({res}) needs the terrain (read_terrain <name>) and the "
                      "factory's plot"), None, None, {}
    try:
        frag, binding = fragment_of(flat, path, cat)
    except FragmentError as exc:
        return None, f"{path}: {exc}", None, None, {}
    n = int(_params(inst)["n"])
    ore = ground.ore.get(res, {})
    where = "the plot" + (f" (patch {ground.patch})" if ground.patch else "")
    if not ore:
        return None, f"{path}: @patch({res}): no {res} inside {where}", None, None, {}
    taken = _taken(flat, lay, cat)
    drill = _drill_of(frag, cat)
    other = placer.others(drill, res, ground.ore)
    spot = placer.place_on_patch(frag, cat, ore, ground.blocked, taken, ground.box, other)
    span = _patch_span(res, ore, where)
    if spot is None:
        k, alt = placer.largest_fit(_row_maker(flat, inst, frag), n, cat, ore, ground.blocked,
                                    taken, ground.box, other)
        line = (f"{path}: @patch({res}): no spot in {where} puts all {n} drills on {res} with "
                f"no row entity on blocked or taken ground ({span}); "
                + (f"n={k} would fit, origin {alt.x},{alt.y} rot {alt.rot}; n stays {n}" if k
                   else "not even one drill fits"))
        return None, line, None, None, {}
    line = (f"{path}: @patch({res}) origin {spot.x},{spot.y} rot {spot.rot}, the row runs "
            f"{'E-W' if spot.rot % 2 == 0 else 'N-S'} ({span}): {spot.drills}/{n} drills on "
            f"{res}, {spot.under} ore tiles under them ({fmt_amount(spot.under_amount)}), "
            f"{spot.reach} in their mining areas ({fmt_amount(spot.reach_amount)})")
    more = {}
    if spot.mixed:
        locals_ = [fe.local for fe in frag.entities if cat.kind(fe.name) == "mining-drill"]
        touched = [locals_[i] for i, _r in spot.mixed]
        hit = sorted({r for _i, r in spot.mixed})
        slots = placer.filter_slots(drill)
        head = (f"{len(touched)} of {n} drills' mining areas reach {', '.join(hit)} "
                f"({', '.join(touched)}) origin {spot.x},{spot.y} rot {spot.rot}, the spot where the "
                "fewest do; ")
        if slots:
            more["attrs"] = {loc: {"resource_filter": res} for loc in touched}
            tail = (f"{drill} has {slots} resource filter slot{'s' if slots != 1 else ''}: theirs "
                    f"is set to {res}, so they mine nothing else")
            line += f"; {len(touched)} filtered to {res} (mixed-patch)"
        else:
            more["skip"] = frozenset(touched)
            tail = (f"{drill} has no resource filter slots in facts.json, so they are left "
                    f"out: {n - len(touched)} of {n} drills placed")
            line += f"; {len(touched)} left out (mixed-patch)"
        more["check"] = ("mixed-patch", path, head + tail)
    return spot.transform(), line, frag, binding, more


def patch_cover(flat, path, cat, ground, lo, hi):
    """(k, Spot, text) for an ``n=auto`` ``@patch`` MinerRow (PLAN-ORGANIC M2): the most drills
    ``lo..hi`` whose row has a clean spot on its patch (``placer.cover``: bodies on the resource,
    mining areas off every other one, clear of blocked ground and of the other instances' planned
    frames); the text is the size step's line. (0, None, why) when the patch gives no count (no
    terrain, no ore, not even ``lo`` fits clean) and the row is sized by rates as before; (0,
    None, None) for a row ``place`` will refuse anyway (not a MinerRow, another resource)."""
    inst = flat.insts[path]
    res = inst.hints.get("patch")
    if _core(inst) != "MinerRow" or _params(inst).get("resource") != res:
        return 0, None, None
    if ground is None:
        return 0, None, f"@patch({res}) and no terrain: the patch gives no count; n sized by rates"
    ore = ground.ore.get(res, {})
    where = "the plot" + (f" (patch {ground.patch})" if ground.patch else "")
    if not ore:
        return 0, None, f"@patch({res}): no {res} inside {where}; n sized by rates"
    try:
        frag, _binding = fragment_of(flat, path, cat)
    except FragmentError as exc:
        return 0, None, f"{exc}; n sized by rates"
    taken, cache = set(), {}
    for other_path in flat.insts:
        if other_path == path:
            continue
        box = planned_frame(flat, other_path, cat, cache)
        if box is not None:
            taken |= set(cells.box_cells(box))
    other = placer.others(_drill_of(frag, cat), res, ground.ore)
    k, spot = placer.cover(_row_maker(flat, inst, frag), lo, hi, cat, ore, ground.blocked, taken,
                           ground.box, other)
    span = _patch_span(res, ore, where)
    if not k:
        return 0, None, (f"@patch({res}): not even n={lo} has a spot in {where} with every drill "
                         f"on {res} and no mining area on another resource ({span}); n sized by "
                         "rates")
    text = (f"@patch({res}): {span}; {k} drills stand on it with their mining areas off other "
            f"resources, the row {'E-W' if spot.rot % 2 == 0 else 'N-S'} origin {spot.x},{spot.y} "
            f"rot {spot.rot}, {spot.reach} ore tiles in reach ({fmt_amount(spot.reach_amount)})")
    return k, spot, text


def _grow(cat, lay, e, xmax, ymax):
    """(xmax, ymax) grown to hold entity ``e`` of ``lay``: the frame's size, its column and row
    counts from the origin."""
    for tx, ty in lay.cells(cat, e):
        xmax, ymax = max(xmax, tx + 1), max(ymax, ty + 1)
    return xmax, ymax


def _clean(v):
    return int(v) if float(v).is_integer() else v


def attach_points(flat, lay, path, cat):
    """[(role, side, net, (x, y, dir))] of a placed instance, in the factory frame: (x, y) the
    cell the route meets (whole numbers), dir the way its carrier runs; dir None: the machine
    itself, (x, y) no cell the route reads. It reads the layout's instance records only, so a
    centre layout (``centres.enter``) gives the same answer."""
    at = lay.insts[path].transform()
    frag, binding = fragment_of(flat, path, cat)
    out = []
    for name, role in frag.roles.items():
        net = binding.get(name)
        for ax, ay, ad in role.attach:
            x, y = at.cell(ax, ay)
            d = None if ad is None else at.dir(ad)
            out.append((name, role.side, net, (x, y, d)))
    return out


def planned_shape(flat, path, cat, frames=None):
    """The Frame instance ``path``'s turned frame lands on in the factory frame by its ``@(x, y)``
    hint, before anything is placed (41-hull; ``planned_frame`` is its box). None without a hint
    (an ``@patch`` row, an unplaced one), for a module or a pinned Literal, and when its fragment
    fails. ``frames`` caches the module frames, as for ``_origin``."""
    inst = flat.insts[path]
    if "at" not in inst.hints:
        return None
    own = _own_frame(flat, path, cat, frames)
    if own is None:
        return None
    size = _cells(own)[2:]
    at = corner_transform(_origin(flat, path, cat, size, frames), size)
    if inst.module is not None:
        # 43-hull (H5): a module's frame as the parent sees it, hull then territory then the
        # declaration, where the instance's placement puts it (a hull or a territory may not
        # fill the declared box, or may exceed it)
        return _placed_frame(flat, inst, at)
    return Frame.from_size(int(size[0]), int(size[1])).placed(at)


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


def planned_frame(flat, path, cat, frames=None):
    """(x0, y0, x1, y1), first and last cells: where instance ``path``'s turned frame lands in the factory frame by its
    ``@(x, y)`` hint, before anything is placed (the size step's does-not-fit); None without a hint (an
    ``@patch`` row, an unplaced one), for a module or a pinned Literal, and when its fragment
    fails. ``frames`` caches the module frames, as for ``_origin``. 43-hull: a module instance
    answers through ``planned_shape`` (its tiles: the hull, the territory or the polygon) and
    stays None here, because this box is what ``size.py``'s does-not-fit judges by and a polygon
    or a hull judged by its box would flag the rows standing in what it left free."""
    if flat.insts[path].module is not None:
        return None
    f = planned_shape(flat, path, cat, frames)
    return None if f is None else f.box


def frame_shape_of(flat, lay, path, cat):
    """The Frame of a placed instance in the factory frame (41-hull, PLAN-ORGANIC H4): its own
    frame (a sealed module's ``shape`` or ``size``, a row's fragment box, a Literal's box) where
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
        frag, _binding = fragment_of(flat, path, cat)
        shape = Frame.from_size(int(frag.size[0]), int(frag.size[1])).placed(rec.transform())
    return shape


def claim_shape_of(flat, lay, path, cat):
    """The Frame a placed sealed module instance claims (43-hull): its territory or its
    declaration, placed as ``frame_shape_of`` places it, never its hull. The unit's own frame in
    the router (``route._route_layout``'s ``sealed``: the compile key's ``width``, ``height`` and
    ``frame`` parts, the store's coordinates, the search box of its own nets) is this, so a key
    is the same wherever the same inside is built (a lab build, ``fk compile``, the world build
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


def frame_overlaps(flat, lay, cat, claims=False):
    """[(a, b, (x0, y0, x1, y1), n)]: every two placed sealed modules whose frames share tiles,
    neither inside the other, with the box of the shared tiles (its first and last cells) and
    their count ``n`` (2.0.75: a warning, never a stop; the router lets either module's nets use
    the shared tiles, each in the way of the other's). 41-hull: two polygons whose boxes meet but whose tiles do not are no
    overlap; ``n`` is the box's area when both are boxes. ``claims``: judge what each declares
    (``claim_shape_of``, its territory or declaration) in place of its achieved hull (3.4: the
    bootstrap's Blue1 sat on Sci's declared top rows while their hulls shared nothing yet, and
    the build said nothing; FRICTION 11-11)."""
    shapes = {}
    shape_of = claim_shape_of if claims else frame_shape_of
    for path in sorted(lay.insts, key=fkpmod.natural_key):
        if path in flat.insts and path in flat.sealed:
            try:
                shapes[path] = shape_of(flat, lay, path, cat)
            except FragmentError:
                continue
    names, out = list(shapes), []
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if b.startswith(a + "/") or a.startswith(b + "/"):
                continue
            p, q = shapes[a], shapes[b]
            if p.box is None or q.box is None or not p.overlaps_box(q.box):
                continue
            shared = p.overlap(q)
            if shared:
                out.append((a, b, shared.box, shared.area))
    return out


def _span(keys):
    """'red/m0..m4' style summary of a key list."""
    if not keys:
        return "-"
    groups = {}
    for k in keys:
        owner, local = k.rsplit("/", 1)
        m = re.fullmatch(r"([a-z_]+\d*[a-z]+|[a-z]+)(\d+)", local)
        stem = m.group(1) if m else local
        groups.setdefault((owner, stem), []).append(local)
    out = []
    for (owner, stem), locs in groups.items():
        out.append(f"{owner}/{locs[0]}" + (f"..{locs[-1]}" if len(locs) > 1 else ""))
    return ", ".join(out)


# -- where a placed instance lies (P5-NOTES 11: a turned Stack's footprint) -------------------------
_SIDES = "nesw"
_SIDE_WORD = {"n": "north", "e": "east", "s": "south", "w": "west"}


def _box_text(b):
    """A box as its first and last cells, ``x0,y0..x1,y1``."""
    return f"{fkpmod.fmt(b[0])},{fkpmod.fmt(b[1])}..{fkpmod.fmt(b[2])},{fkpmod.fmt(b[3])}"


def _size_text(b):
    """A box's columns and rows, ``WxH``."""
    return f"{fkpmod.fmt(b[2] - b[0] + 1)}x{fkpmod.fmt(b[3] - b[1] + 1)}"


def _children(flat, path):
    scope = getattr(flat, "scopes", {}).get(path)
    if scope:
        return [c.path for c in scope.values()]
    return [p for p in flat.insts if p.startswith(path + "/") and "/" not in p[len(path) + 1:]]


def placed_box(flat, lay, path, cat):
    """(x0, y0, x1, y1), first and last cells: the box instance ``path`` covers as ``lay`` lays
    it, in the layout's coordinates: its turned frame when the layout records it (``frame_of``), else the union of its
    children's boxes (an unsealed module, a Stack). None when nothing of it is placed."""
    if path in lay.insts:
        try:
            return tuple(frame_of(flat, lay, path, cat))
        except Exception:                    # noqa: BLE001 - a frame the layout can't know
            pass
    boxes = [b for c in _children(flat, path) for b in [placed_box(flat, lay, c, cat)] if b]
    if not boxes:
        return None
    return (min(b[0] for b in boxes), min(b[1] for b in boxes),
            max(b[2] for b in boxes), max(b[3] for b in boxes))


def _corner_name(origin, box):
    """Where an origin cell lies in a box (first and last cells), in words."""
    ox, oy = origin
    if not cells.in_box(box, (ox, oy)):
        near = cells.in_box((box[0] - 1, box[1] - 1, box[2] + 1, box[3] + 1), (ox, oy))
        return "just outside it" if near else "outside it"
    ns = "N" if oy == box[1] else "S" if oy == box[3] else None
    ew = "W" if ox == box[0] else "E" if ox == box[2] else None
    if ns and ew:
        return f"its {ns}{ew} corner"
    return "on its edge" if ns or ew else "inside it"


def _turned_side(side, rot):
    return None if side is None else _SIDES[(_SIDES.index(side) + rot) % 4]


def stack_geometry(flat, lay, path, cat):
    """A Stack as the layout lays it -> dict, or None when ``path`` is not a Stack: ``n``, ``cell``,
    ``head`` (its first cell's path: the head, else cell 0), ``grow0`` (the edge its cells grow
    toward unturned), ``size`` (its own frame, unturned), and when placed ``rot``, ``box``,
    ``head_box``, ``grow`` (turned), ``origin`` (the cell ``@(x, y, rot r)`` turns about) and
    ``turns`` [(rot, box, grow, head box)], the four ways ``rot`` would lay it about that origin.
    Every box is its first and last cells. The boxes come from the placed cells
    (``placed_box``); the turns from the geometry the layout places by (``corner_hint``,
    ``_turn_box``), so the placed rot's row is the placed box."""
    if path not in getattr(flat, "stacks", {}):
        return None
    cname, n, hname = flat.stacks[path]
    first = f"{path}/head" if hname else f"{path}/0"
    frames = {}
    frame = _own_frame(flat, path, cat, frames)
    grow0 = getattr(flat, "stack_grow", {}).get(path)
    if grow0 is None and n > 1:                 # from the cells' own places (a Flat from elsewhere)
        a = flat.insts[f"{path}/0"].hints.get("at") or (0, 0, 0)
        b = flat.insts[f"{path}/1"].hints.get("at") or (0, 0, 0)
        grow0 = ("e" if b[0] > a[0] else "w") if b[0] != a[0] else ("s" if b[1] > a[1] else "n")
    g = {"cell": cname, "n": n, "head": first, "grow0": grow0, "frame": frame,
         "size": None if frame is None else _cells(frame)[2:]}
    box, hbox = placed_box(flat, lay, path, cat), placed_box(flat, lay, first, cat)
    rec = lay.insts.get(first)
    if box is None or hbox is None or rec is None or frame is None:
        return g
    rot = int(rec.rot) % 4                       # a cell's own hint never turns it: the Stack's rot
    # the placed box's first cell less the frame's own is the corner hint (5.1: a Stack growing
    # north or west has a frame reaching behind its origin)
    at = hint_transform(origin_hint((box[0] - frame[0], box[1] - frame[1], rot), frame))
    hat = flat.insts[first].hints.get("at") or (0, 0, 0)
    hown = _own_frame(flat, first, cat, frames)
    turns = []
    if hown is not None:
        hb = (hat[0] + hown[0], hat[1] + hown[1], hat[0] + hown[2], hat[1] + hown[3])
        for r in range(4):
            t = Transform(at.x, at.y, r)
            turns.append((r, _turned(t, frame), _turned_side(grow0, r), _turned(t, hb)))
    g.update(rot=rot, box=box, head_box=hbox, grow=_turned_side(grow0, rot),
             origin=(at.x, at.y), turns=turns)
    return g


def stack_line(flat, lay, path, cat) -> str:
    """One line on a Stack: where it lies, which way it grows and where its head (first cell) is,
    as laid (``fk check``, ``fk explain``)."""
    g = stack_geometry(flat, lay, path, cat)
    name = path.replace("/", ".")
    what = f"{g['n']} x {g['cell']}"
    unturned = _SIDE_WORD.get(g["grow0"], "?")
    if "box" not in g:
        size = "" if g["size"] is None else f", {g['size'][0]}x{g['size'][1]} unturned"
        return (f"stack {name}: {what}, not placed yet{size}; grows {unturned} unturned, head "
                f"(first cell) {g['head'].replace('/', '.')}")
    b, o = g["box"], g["origin"]
    turned = "" if not g["rot"] else f" ({unturned} unturned)"
    return (f"stack {name}: {what} at rot {g['rot']}, box {_box_text(b)} "
            f"({_size_text(b)}), origin "
            f"{fkpmod.fmt(o[0])},{fkpmod.fmt(o[1])} ({_corner_name(o, b)}); grows "
            f"{_SIDE_WORD.get(g['grow'], '?')}{turned}; head {g['head'].replace('/', '.')} at "
            f"{_box_text(g['head_box'])}")


def stack_turn_lines(flat, lay, path, cat) -> list:
    """``fk explain`` on a Stack: what each rot would lay about the same origin."""
    g = stack_geometry(flat, lay, path, cat)
    if not g or not g.get("turns"):
        return []
    o = g["origin"]
    out = [f"  turns     about its origin {fkpmod.fmt(o[0])},{fkpmod.fmt(o[1])} "
           "(@(x, y, rot r) turns it clockwise about that cell):"]
    for r, box, grow, hb in g["turns"]:
        mark = "   <- as placed" if r == g["rot"] else ""
        out.append(f"    rot {r}  box {_box_text(box):<22} grows {_SIDE_WORD.get(grow, '?'):<6} "
                   f"head {_box_text(hb)}{mark}")
    return out


def inst_lines(flat, lay, path, cat) -> list:
    """``fk explain`` on an unsealed module: each instance in it, its kind and its box as laid."""
    out = []
    for c in sorted(_children(flat, path), key=fkpmod.natural_key):
        inst = flat.insts[c]
        b = placed_box(flat, lay, c, cat)
        where = "not placed" if b is None else (
            f"box {_box_text(b)} ({_size_text(b)})")
        rec = lay.insts.get(c)
        if rec is not None and rec.rot:
            where += f" rot {rec.rot}"
        out.append(f"  inst      {c.rsplit('/', 1)[1]:<8} {inst.kind:<14} {where}")
        if c in getattr(flat, "stacks", {}):
            out.append("            " + stack_line(flat, lay, c, cat))
    return out


def explain(flat, lay, path, cat) -> str:
    inst = flat.insts[path]
    rec = lay.insts.get(path)
    params = ", ".join(f"{k}={_param_text(v)}" for k, v in inst.params.items())
    head = f"{path} = {inst.kind}<{params}>"
    if rec is not None:
        head += f" origin {fkpmod.fmt(rec.x)},{fkpmod.fmt(rec.y)} rot {rec.rot} sig {rec.sig}"
    if getattr(inst, "auto", None):
        head += f"   (n=auto {inst.auto[0]}..{inst.auto[1]}: the size step's count)"
    lines = [head]
    kids = _children(flat, path) if inst.kind != "Literal" and rec is None else []
    if kids:
        # an unsealed module or a Stack (P5-NOTES 11): the layout records only what is in it, so
        # its machines are everything under it, and its instances say where it lies
        mine = sorted((k for k in lay.entities if k.startswith(path + "/")),
                      key=fkpmod.natural_key)
        machines = [k for k in mine if lay.entities[k].net is None]
        protos = sorted({lay.entities[k].name for k in machines})
        box = placed_box(flat, lay, path, cat)
        lines.append(f"  machines  {len(machines)} under it ({', '.join(protos) or '-'})")
        lines.append("  box       " + ("not placed" if box is None else
                                      f"{_box_text(box)} ({_size_text(box)}), as laid"))
        if path in getattr(flat, "stacks", {}):
            lines.append("  " + stack_line(flat, lay, path, cat))
            lines += stack_turn_lines(flat, lay, path, cat)
        lines += inst_lines(flat, lay, path, cat)
        return "\n".join(lines + _limited_lines(flat, inst))
    mine = sorted((k for k, e in lay.entities.items() if e.owner == path), key=fkpmod.natural_key)
    machines = [k for k in mine if lay.entities[k].net is None]
    protos = sorted({lay.entities[k].name for k in machines})
    recipes = sorted({lay.entities[k].attrs.get("recipe", "") for k in machines} - {""})
    lines.append(f"  machines  {_span(machines)}  ({len(machines)} x {', '.join(protos)}"
                 + (f", recipe {', '.join(recipes)}" if recipes else "") + ")")
    if inst.kind == "Literal" or rec is None:
        nets = sorted({lay.entities[k].net for k in mine if lay.entities[k].net})
        lines.append(f"  nets      {', '.join(nets) or '-'}")
        for name, key in sorted(getattr(flat, "literal_names", {}).get(path, {}).items()):
            lines.append(f"  name      {path}.{name} = {key}")
        return "\n".join(lines + _limited_lines(flat, inst))
    frag, binding = fragment_of(flat, path, cat)
    if inst.kind == "Bus":
        return "\n".join(lines[:1] + _explain_bus(flat, lay, path, frag, binding))
    for name, role in frag.roles.items():
        net = binding.get(name) or "?"
        carriers = [k for k in mine if lay.entities[k].net == net
                    and k.rsplit("/", 1)[1] in {e.local for e in frag.entities if e.role == name}]
        (ax, ay, ad), = role.attach[:1] or [(0, 0, None)]
        x, y = rec.transform().cell(ax, ay)
        d = None if ad is None else cells.turn_dir(ad, rec.rot)
        where = f"{fkpmod.fmt(x)},{fkpmod.fmt(y)}"
        if d is not None:
            where += " " + fkpmod.DIRS[d]
        lines.append(f"  {role.side:<4} {name:<4} net {net:<14} items {', '.join(role.items):<30} "
                     f"attach {where:<11} carriers {_span(carriers)}")
    lines.append(f"  size      {frag.size[0]}x{frag.size[1]} (its own frame)")
    own = _declared_frame(inst) if inst.module is not None else None
    if own is not None and not own.is_box:
        # 41-hull (H4): a polygon frame printed as rows of `#` (the frame) and `.` (the parent's
        # ground inside the box), in the module's own frame; a box prints no rows
        lines.append(f"  frame     {own.area} tiles of the {frag.size[0]}x{frag.size[1]} box "
                     f"(shape, its own frame):")
        lines += ["            " + row for row in own.rows_text()]
    if own is not None:
        # 43-hull (H5): the territory the instance was assigned and the hull it achieved when it
        # was built alone, each as rows of `#` over the declared box (and beyond it, for a
        # territory larger than the claim); `.` is what the module left free
        hullmod.bind(flat)
        cell = hullmod.assigned(flat, path)
        if cell is not None and cell != own:
            box = (min(cell.box[0], own.box[0]), min(cell.box[1], own.box[1]),
                   max(cell.box[2], own.box[2]), max(cell.box[3], own.box[3]))
            lines.append(f"  territory {cell.area} tiles (out/territories.json; the declared frame "
                         f"is {own.area}):")
            lines += ["            " + row for row in cell.rows_text(box)]
        ach = hullmod.achieved(flat, path)
        if ach is not None:
            base = cell if cell is not None else own
            lines.append(f"  hull      {ach.area} tiles of the {base.area} (built alone, "
                         f"out/frames.json; {base.minus(ach).area} left free):")
            lines += ["            " + row for row in ach.rows_text(base.box)]
    return "\n".join(lines + _limited_lines(flat, inst))


def _limited_lines(flat, inst):
    """2.1: what limits each ``limited`` net the instance is an end of, as its source says it."""
    keys = set(inst.machines)
    out = []
    for name in sorted(flat.nets):
        net = flat.nets[name]
        if not net.limited or not any(k in keys for k, _i in net.drivers + net.consumers):
            continue
        out.append(f"  limited   net {name}: " + (net.why if getattr(net, "why", None) else
                                                   "(no reason given: limited \"...\" says what)"))
    return out


def explain_net(flat, name) -> str:
    """``fk explain FILE NET`` (2.1): one net, its items and ends, and what limits it."""
    net = flat.nets[name]
    lines = [f"net {name}: {', '.join(net.items) or 'no items'}"
             + (" (declared)" if net.declared else " (from its drivers)")
             + (" sushi" if net.sushi else "")]
    for side, rows in (("drivers", net.drivers), ("consumers", net.consumers)):
        insts = list(dict.fromkeys(flat.machines[k].inst for k, _i in rows))
        lines.append(f"  {side:<9} {', '.join(insts) or '-'}")
    if name in getattr(flat, "lane_of", {}):
        lines.append(f"  lanes     {flat.lane_of[name]}")
    bufs = sorted({b for k, _i in net.drivers + net.consumers
                   for b in [_buffer_end(flat, k)] if b})
    if bufs:
        lines.append(f"  buffers   {', '.join(bufs)} (an unlimited supply downstream, an unlimited "
                     "sink upstream: fk rates gives each one's BUFFER line)")
    if net.limited:
        lines.append("  limited   " + (net.why if getattr(net, "why", None) else
                                       "(no reason given: limited \"...\" says what)"))
    return "\n".join(lines)


def _buffer_end(flat, key):
    m = flat.machines[key]
    b = m.extra.get("buffer")
    if b is True:
        return m.inst
    return b if isinstance(b, str) else None


def _explain_bus(flat, lay, path, frag, binding):
    """A Bus's lines for ``explain``: its own net, then each port: its side and tile as written,
    its net, where the router meets it (the stub's tile and the way items cross it) and its
    staircase."""
    inst, rec = flat.insts[path], lay.insts[path]
    item = inst.params.get("item")
    mine = [k for k, e in lay.entities.items() if e.owner == path]
    belts = sum(1 for k in mine if lay.entities[k].name.endswith("transport-belt")
                and k.rsplit("/", 1)[1].startswith("b"))
    splitters = sum(1 for k in mine if lay.entities[k].name.endswith("splitter"))
    w, h = frag.size
    runs = ("east", "south", "west", "north")[_rot_of(flat, path)]
    out = [f"  bus       {item} on {h - 2} belts, {w} tiles, running {runs}: net {path} "
           f"(its own: {belts} belts, {splitters} splitters)"]
    for key in inst.machines:
        m = flat.machines[key]
        local = key.rsplit("/", 1)[1]
        side = "in" if m.extra["port"] == "load" else "out"
        stair = [k for k in mine if k.rsplit("/", 1)[1].startswith(local + "s")]
        role = frag.roles.get(local)
        if role is None:
            out.append(f"  {side:<4} {local:<5} {m.extra['at']:<4} no net names it: its staircase "
                       f"{_span(sorted(stair, key=fkpmod.natural_key))} only")
            continue
        (ax, ay, ad), = role.attach
        x, y = rec.transform().cell(ax, ay)
        d = cells.turn_dir(ad, rec.rot)
        where = f"{fkpmod.fmt(x)},{fkpmod.fmt(y)} {fkpmod.DIRS[d]}"
        out.append(f"  {side:<4} {local:<5} {m.extra['at']:<4} net {binding[local]:<14} attach "
                   f"{where:<11} carriers {path}/{local}, staircase "
                   f"{_span(sorted(stair, key=fkpmod.natural_key))}")
    out.append(f"  size      {w}x{h} (its own frame: the belts are its rows 1..{h - 2}, the ports "
               "come in and go out at rows 0 and " + str(h - 1) + ")")
    return out


def unfold(fk_text, flat, lay, path):
    """-> (new .fk text, new layout): ``path`` becomes a Literal; every .fkp line stays."""
    inst = flat.insts[path]
    if inst.kind == "Bus":
        raise ValueError(f"{path} is a Bus: its ports are what nets name, and a Literal has none")
    if "/" in path:
        raise ValueError(f"{path} is inside a sub-module; unfold the module's instance instead")
    lines = fk_text.split("\n")
    i = inst.line - 1
    m = re.match(rf"^(\s*{re.escape(path)}\s*=\s*){re.escape(inst.kind)}(<[^>]*>)?(.*)$", lines[i])
    if not m:
        raise ValueError(f"line {inst.line} is not the instance line of {path}")
    was = inst.kind + (m.group(2) or "")
    duty = inst.params.get("duty")
    kept = f"<duty={_param_text(duty)}>" if duty is not None else ""
    rest = m.group(3)
    lines[i] = f"{m.group(1)}Literal{kept}{rest}   # unfolded from {was}: pinned in the .fkp"
    new = lay.copy()
    rec = lay.insts[path]
    params = {"from": inst.kind}
    params.update(rec.params)
    new.insts[path] = fkpmod.Inst(rec.path, "Literal", params, rec.x, rec.y, rec.rot, rec.sig)
    return "\n".join(lines), new
