# carried: partial, from prototype/fkcore/expand.py
"""The part of fkcore.expand the router uses (partial carry; the rest is not carried)."""
from __future__ import annotations

import math
from dataclasses import dataclass
from . import avail as availmod
from fk.geom import cells
from fk.facts import quality as _quality
from .codec import config_text
from fk.geom.transform import Transform
from fk.geom.frame import Frame
from . import hull as hullmod
from .fragments import E, N, S, W, FEnt, Fragment, FragmentError, Role, _finish, fragment
from .templates import CONTACT, SINGLE

#: 2.1: the core kinds that are one machine each (``templates.SINGLE``); an instance is single when
#: its kind resolves to one of them (``Assembler`` is a ``Machine``)
_SINGLE = SINGLE


_NO_DIRECTION = ("infinity-pipe",)          # fluid prototypes the game never turns


def _core(inst):
    """The core kind an instance is built as (2.1, ``elaborate.core_of``)."""
    return getattr(inst, "core", None) or inst.kind


_POLYGONS = {}          # shape vertices -> Frame (a polygon rasterises once per process)


def own_frame(obj):
    """The frame of a sealed module instance or of a port's module (41-hull, PLAN-ORGANIC H1-H5),
    in the module's own coordinates. 43-hull: resolved **hull, then territory, then declaration**
    (``fkcore.hull``): the achieved hull in ``out/frames.json`` when the module's inside is as it
    was built, else the territory ``fk layout`` assigned the instance (``out/territories.json``),
    else its ``shape`` polygon as a Frame or its ``box``; None when it declares neither. The
    scope ``fk layout FILE MODULE`` lays out, and a port, read territory then declaration (a used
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


_STEP = {N: (0, -1), E: (1, 0), S: (0, 1), W: (-1, 0)}


def _port_tile(port, frame, choice=None):
    """(x, y, the outward direction) of a port's tile, in the module's own frame: the recorded or
    chosen tile (``choice``), else ``pos`` along the side (0-based, as the ``port`` check and
    2.0.29's ``@n0L`` count) when the declaration pinned it, else the middle of that side.
    2.0.41: the build chooses an unpinned port's tile facing its partner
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


def _side_tiles(port, frame, taken):
    """The free tiles along a port's side, in a fixed order: what the build may choose from.
    41-hull: the side's boundary of the module's Frame (a box's edge, a polygon's outermost
    tiles per column or row)."""
    if isinstance(frame, tuple):
        frame = Frame.from_box(*frame)
    return [t for t in frame.boundary(port.side) if t not in taken]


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
            and inst.box is not None:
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
                bx0, by0, bx1, by1 = inst.box                    # the declared area's
                mid = (bx0 + (bx1 - bx0 + 1) // 2 if port.side in ("n", "s")
                       else by0 + (by1 - by0 + 1) // 2)              # scan: the middle cell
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
    return _finish(Fragment(inst.kind, params, ents, roles, tuple(inst.box))), binding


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


def _row_belt_leaves(flat, path, frag):
    """3.0 (drills in cells): True when a MinerRow's own out belt would run out of the area its
    module declares (``box``): a drill in a cell, where the cell's through-belt is the drills'
    belt. A row anywhere else keeps its belt."""
    if "/" not in path:
        return False
    parent = flat.insts.get(path.rsplit("/", 1)[0])
    hint = flat.insts[path].hints.get("at")
    if parent is None or parent.box is None or hint is None:
        return False
    t = hint_transform(hint)
    for ax, ay, ad in frag.roles["out"].attach:
        x, y = t.cell(ax, ay)
        hd = cells.quarters(cells.turn_dir(ad, t.rot))
        if not cells.in_box(parent.box, (x + (0, 1, 0, -1)[hd], y + (-1, 0, 1, 0)[hd])):
            return True
    return False


def _drills_only(frag):
    """A MinerRow without its belt: its drills drive the out net by dropping on their drop tiles,
    and the router lays the belt over them (``lanesearch.LaneJob.mines``)."""
    ents = [e for e in frag.entities if e.role != "out"]
    out = frag.roles["out"]
    roles = dict(frag.roles, out=Role("out", "out", out.items, out.machines, [(0, 0, None)]))
    return _finish(Fragment(frag.kind, dict(frag.params), ents, roles, frag.box))


#: the module inventory of each machine kind, as the paste's ``items`` names it (2.0)
_MODULE_INVENTORY = {"assembling-machine": 4, "furnace": 4, "mining-drill": 2, "lab": 3,
                     "beacon": 1}


def _module_fields(m, cat):
    """``modules=`` (``templates.with_modules``) as the paste's item requests: robots bring the
    modules and put them in the machine's slots (Codex's lab run, 2026-10-28)."""
    return module_fields(m.prototype, m.extra.get("modules"), cat)


def module_fields(prototype, mods, cat):
    """The paste's item requests that put ``mods`` ([module, ...], slot by slot) into an entity
    of ``prototype``; {} for none."""
    if not mods:
        return {}
    inv = _MODULE_INVENTORY.get(cat.kind(prototype), 4)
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


def _single(flat, keys, cat, ins, outs):
    m = flat.machines[keys[0]]
    w, h = cat.size(m.prototype)
    local = keys[0].rsplit("/", 1)[1]
    attrs = _machine_attrs(m)
    fields = _module_fields(m, cat)
    if fields:
        attrs["config"] = config_text(fields)
    # the machine stands on the instance's origin cell, and its area is its footprint facing
    # north about that cell (SPEC G11)
    at = (0, 0)
    ents = [FEnt(local, m.prototype, at, _facing(m, cat), None, attrs)]
    roles = {}
    for i, (_net, items) in enumerate(ins):
        roles[f"in{i + 1}"] = Role(f"in{i + 1}", "in", items, [local], [at + (None,)])
    for i, (_net, items) in enumerate(outs):
        name = "out" if i == 0 else f"out{i + 1}"
        roles[name] = Role(name, "out", items, [local], [at + (None,)])
    return _finish(Fragment(flat.insts[keys[0].rsplit("/", 1)[0]].kind, {}, ents, roles,
                            tuple(cells.north_box((w, h)))))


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


def _num(v):
    """A real number (a rate, a parameter) as the text writes it: a whole one without a point."""
    v = float(v)
    return str(int(v)) if v == int(v) else repr(v)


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
    if inst.kind == "Literal":
        return None if inst.literal is None else literal_frame(inst)
    try:
        frag, _binding = fragment_of(flat, path, cat)
    except FragmentError:
        return None
    return tuple(frag.box)


def own_box(flat, path, cat):
    """(x0, y0, x1, y1): a placed instance's own area about its origin, the box the layout
    tools turn it in; None when it has none (``_own_frame``)."""
    return _own_frame(flat, path, cat, flat.__dict__.setdefault("_own_frames", {}))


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
        if inst.kind == "Literal" and inst.literal is not None:
            own = literal_frame(inst)
        else:
            own = fragment_of(flat, path, cat)[0].box
        shape = Frame.from_box(*own).placed(rec.transform())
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


