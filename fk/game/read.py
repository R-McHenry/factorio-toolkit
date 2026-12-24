"""The one read of a game: an area in, a reading out (X1, G7). With no area it is everything
the force has on the surface.

A paused game on this machine is read from its own memory (X23, ``fk.game.memory_area``), with one
short call for what only the game can say (``lua/said.lua``); any other through ``lua/read.lua``.
The two give the same reading.

Every view is a function of what this returns (X2); no view makes a game call of its own. The
Lua (``lua/read.lua``) lists each entity of the area as a blueprint lists it (the blueprint's own
fields), plus its live state and every player wire; positions cross through ``fk.geom.boundary``
(G7) and nowhere else.
"""
from __future__ import annotations

import dataclasses
import json
import math
import os

from ..geom import Node, cells as _cells, boundary
from ..layout import Layout, WireRec
from ..layout.text import natural_key
from . import link, memory
from .reading import Reading, Seen, STANDING, GHOST, ORDERED_OUT

__all__ = ["read", "lua_read", "game_area", "area_of", "attrs_of", "from_rows", "KEY_FORMAT",
           "for_compare", "FOR_LOOK", "FOR_VIEW"]

KEY_FORMAT = "?/{x},{y},{name}"

#: cells of an area that is read through Lua where the game's memory is not open yet: up to some
#: 1,000 entities Lua takes less time than opening it
SMALL = 4000

#: a wire connector of the game -> (colour, suffix of the key's connector)
_CONNECTORS = {
    "circuit_red": ("red", ""), "circuit_green": ("green", ""),
    "combinator_input_red": ("red", "in"), "combinator_input_green": ("green", "in"),
    "combinator_output_red": ("red", "out"), "combinator_output_green": ("green", "out"),
    "pole_copper": ("copper", ""),
    "power_switch_left_copper": ("copper", "left"),
    "power_switch_right_copper": ("copper", "right"),
}


def area_of(area) -> tuple:
    """A box, or ``X0,Y0,X1,Y1`` text, as a box of cells (G5)."""
    if isinstance(area, str):
        return _cells.area(area)
    return _cells.area(_cells.area_text(tuple(area)))


def game_area(box) -> tuple:
    """A box of cells -> the game's area: the corners of the tiles it holds, the far one just
    past its last cell (G7)."""
    x0, y0 = boundary.tile_of((box[0], box[1]))
    x1, y1 = boundary.tile_of((box[2], box[3]))
    return x0, y0, x1 + 1, y1 + 1


def lua_read(surface: str, box=None, *, force: str = "player", tag: str = "read") -> str:
    """The Lua of the one read: ``fk/<tag>.json`` in script-output holds ``{tick, surface, area,
    rows, wires}``; it replies with the row count. ``box`` None: everything the force has on
    the surface, ``area`` then being the box that holds it."""
    if box is None:
        area = "nil"
    else:
        x0, y0, x1, y1 = game_area(area_of(box))
        area = f"{{{{{x0}, {y0}}}, {{{x1}, {y1}}}}}"
    return link.lua_text("read", SURFACE=link.q(surface), FORCE=link.q(force), TAG=tag,
                         AREA=area)


def read(game, area=None, *, catalog=None, settings=True, wires=True, live=True) -> Reading:
    """Read an area (a box or ``X0,Y0,X1,Y1``) of a game; with no area, everything the force
    has on the surface (X1). The reading's ``area`` is then the box that holds it all.

    A view that needs no settings, no wires or no live state says so, and is spared the time
    (X23): the parts it did not ask for are not to be used. ``live`` may name the entities whose
    live state is asked. Whether an entity stands, is a ghost or is ordered out is always there."""
    # TEST: X1 tests/test_runner_pass_views.py a read with no area sends none and takes the
    #       box the game answers with
    box = area_of(area) if area is not None else None
    # one small area is there through Lua before the memory is open
    small = box is not None and (box[2] - box[0] + 1) * (box[3] - box[1] + 1) <= SMALL
    mem = None if small and not memory.opened(game) else memory.of(game)
    if mem is not None:
        try:
            with mem.look():
                return _of_memory(mem, game, box, catalog, settings, wires, live)
        except memory.Unreadable as exc:
            memory.failed(mem, exc)
    tag = f"read-{os.getpid()}"
    dump = game.read_output(lua_read(game.surface, box, force=game.force, tag=tag), tag, "read")
    return from_rows(dump, box, catalog=catalog)


#: what the views of a reading do not use of it (X2, X7, X19)
FOR_LOOK = {"settings": False, "wires": False, "live": False}
FOR_VIEW = {"wires": False}


def for_compare(layout) -> dict:
    """The parts a comparison with ``layout`` uses (X7): settings, wires, and the contents of
    the entities it asks items of."""
    return {"live": frozenset(e.name for e in layout.entities.values()
                              if any(a[0] == "items" for a in e.attrs))}


def _of_memory(mem, game, box, catalog, settings, wires, live) -> Reading:
    """The same reading as ``from_rows`` gives, from the game's memory (X23): what stands and
    what it holds from there, and in one short call what only the game can say: settings as a
    blueprint has them, the wires, and the live state it works out."""
    from . import memory_area
    if catalog is None:
        from ..facts.catalog import Catalog
        catalog = Catalog.shared()
    area, found = memory_area.pieces(mem, game, box)
    found.sort(key=lambda p: (p.y, p.x, p.name, p.state == GHOST))
    names = live if isinstance(live, (set, frozenset)) else None
    live = bool(live)
    settings = settings or live         # what a ghost requests is among its settings
    said, strung, told_live = _said(game, area, settings, wires, live, names) \
        if settings or wires or live else ({}, (), {})
    usable, skipped, origin = [], [], {}
    for p in found:
        name, gx, gy = p.name, p.x, p.y
        # an entity of a kind is as far from its origin cell wherever it is on the grid
        rel = origin.get((name, p.d, gx & 255, gy & 255))
        if rel is None:
            rel = _origin(catalog, name, _number(gx), _number(gy), p.d)
            if isinstance(rel, tuple):
                rel = rel[0] - (gx >> 8), rel[1] - (gy >> 8)
                origin[(name, p.d, gx & 255, gy & 255)] = rel
        if isinstance(rel, tuple):
            usable.append((p, (gx >> 8) + rel[0], (gy >> 8) + rel[1]))
        else:
            skipped.append((name, _number(gx), _number(gy), rel))
    attrs, wanted = {}, {}
    if said:
        told = [(p, said.get(p.unit) or said.get((p.name, p.x, p.y, p.state == GHOST)))
                for p, _x, _y in usable]
        told = [(p, bp) for p, bp in told if bp]
        attrs = dict(zip([p.at for p, _bp in told], attrs_of(
            [({"n": p.name, "x": p.x / 256, "y": p.y / 256, "bp": bp}, None, p.d)
             for p, bp in told], catalog)))
        wanted = {p.at: _requests({"g": True, "bp": bp}) for p, bp in told
                  if p.state == GHOST and "request_filters" in bp}
    layout = Layout(name="reading", node=Node("reading"))
    ents, seen, at_pos, alike = {}, {}, {}, {}
    states = {s: Seen(state=s) for s in (STANDING, GHOST, ORDERED_OUT)}
    holds, hand, reach = memory_area.contents(mem, [
        p for p, _x, _y in usable if names is None or p.name in names]) if live else ({}, {}, {})
    for p, x, y in usable:
        base = key = KEY_FORMAT.format(x=x, y=y, name=p.name)
        n = 1
        while key in ents:
            n += 1
            key = f"{base}#{n}"
        ents[key] = layout.entity(key, p.name, x, y, p.d, attrs.get(p.at, ()))
        if not live or names is not None and p.name not in names:
            seen[key] = states[p.state]
        elif p.state == GHOST:
            seen[key] = Seen(state=GHOST, requests=wanted[p.at]) if p.at in wanted \
                else states[GHOST]
        else:
            row = told_live.get(p.unit) or told_live.get((p.name, p.x, p.y, False)) or {}
            have = tuple(holds.get(p.at, ()))
            if p.type != "inserter" and (not row or len(row) == 1 and "st" in row):
                # thousands of belts are one of a few values
                same = p.state, have, row.get("st") or ""
                got = alike.get(same)
                if got is None:
                    got = alike[same] = Seen(state=p.state, holds=have, doing=same[2])
                seen[key] = got
            else:
                seen[key] = _seen_live(p, row, have, hand.get(p.at), reach.get(p.at))
        if strung:
            at_pos[(p.name, round(p.x / 256, 2), round(p.y / 256, 2))] = key
    layout = dataclasses.replace(layout, entities=ents, wires=_wires(strung, at_pos))
    if box is None:
        box = _box_read({"area": area}, layout, catalog)
    return Reading(tuple(box), mem.tick, game.surface, layout, seen, (), tuple(skipped))


def _seen_live(p, row, holds, hand, reach) -> Seen:
    """An entity's live state (X1) out of what memory and what the game said of it."""
    up = row.get("up")
    holds = [*holds, *(tuple(h) for h in row.get("hold") or ()),
             *(tuple(h) for h in row.get("fluid") or ())]
    if hand:
        holds.append(hand)
    pickup, drop = ((t and (t[0], _number(t[1]), _number(t[2]))) for t in reach or ((), ()))
    return Seen(state=p.state, holds=tuple(holds), pickup=pickup, drop=drop,
                network=row.get("network"), grid=row.get("grid"), doing=row.get("st") or "",
                progress=row.get("pg"),
                upgrade=(up if isinstance(up, str) else "?") if up else None,
                requests=_requests(row),
                awaits=tuple((a[0], a[1]) for a in row.get("aw") or ()))


def _number(v):
    """A length in 256ths of a tile as the game's own answer has it: a whole one is an integer."""
    return v >> 8 if not v & 255 else v / 256


def _origin(catalog, name, gx, gy, d):
    """An entity's origin cell (G7), or why a reading passes over it."""
    if not catalog.has_entity(name):
        return "not in the catalog"
    if catalog.is_rail(name):
        return "rails are not read"
    size = catalog.size(name)
    try:
        return boundary.from_game(gx, gy, size, d if size != (1, 1) else None)
    except ValueError as exc:
        return str(exc)


def _said(game, area, settings, wires, live, names) -> tuple:
    """What the game says itself of an area: ``({unit number: blueprint fields}, wire rows,
    {unit number: live state})``, by ``(name, x, y, is it a ghost)`` for an entity with no
    number."""
    from .memory_area import KEPT, SKIP
    tag = f"said-{os.getpid()}"

    def words(these):
        return link.q(json.dumps(dict.fromkeys(sorted(these), True)))

    def who(r):
        return r["u"] if r.get("u") else (r["n"], round(r["x"] * 256), round(r["y"] * 256),
                                          bool(r.get("g")))
    yes = {True: "true", False: "false"}
    x0, y0, x1, y1 = area
    dump = game.read_output(link.lua_text(
        "said", SURFACE=link.q(game.surface), FORCE=link.q(game.force), TAG=tag,
        AREA=f"{{{{{x0}, {y0}}}, {{{x1}, {y1}}}}}", PLAIN=link.q(json.dumps(_CB_DEFAULT)),
        SETTINGS=yes[settings], WIRES=yes[wires], LIVE=yes[live], SKIP=words(SKIP),
        KEPT=words(KEPT), NAMES=words(names or ())), tag, "read")
    states = {who(r): r for r in dump.get("live") or ()}
    for word, units in (dump.get("words") or {}).items():
        for unit in units:
            states.setdefault(unit, {})["st"] = word
    return {who(r): r["b"] for r in dump.get("rows") or ()}, dump.get("wires") or (), states


def _box_read(dump: dict, layout, catalog) -> tuple:
    """The box a read with no area took in: the game's own answer (its ``area``, tile corners,
    the far one just past the last cell: G7), else the box of what it listed."""
    a = dump.get("area")
    if a and len(a) == 4:
        x0, y0 = boundary.tile_of((math.floor(a[0]), math.floor(a[1])))
        x1, y1 = boundary.tile_of((math.ceil(a[2]) - 1, math.ceil(a[3]) - 1))
        return (x0, y0, max(x0, x1), max(y0, y1))
    return tuple(layout.box(catalog) or (0, 0, 0, 0))


def _requests(row) -> tuple:
    """What an entity asks the logistic network for, ``((item, count), ...)``: the game's own
    list for one that stands (``req``); for a ghost, the requests its blueprint fields hold."""
    out = {}
    if row.get("req"):
        for item, n in row["req"]:
            out[item] = out.get(item, 0) + n
    elif row.get("g"):
        rf = (row.get("bp") or {}).get("request_filters")
        for sec in (rf.get("sections") or ()) if isinstance(rf, dict) else ():
            if not isinstance(sec, dict) or sec.get("active") is False:
                continue
            for fl in sec.get("filters") or ():
                if isinstance(fl, dict) and fl.get("name") and (fl.get("count") or 0) > 0:
                    q = fl.get("quality")
                    key = fl["name"] + (f"@{q}" if q and q != "normal" else "")
                    out[key] = out.get(key, 0) + fl["count"]
    return tuple(sorted(out.items(), key=lambda kv: (-kv[1], kv[0])))


def from_rows(dump: dict, box=None, *, catalog=None) -> Reading:
    """A reading from the Lua's answer: positions into cells (G7), blueprint fields into
    attributes, wires into ``WireRec`` rows. A function of the dump alone (X2). ``box`` None:
    the read had no area, and the reading's area is the box the game answered with."""
    if catalog is None:
        from ..facts.catalog import Catalog
        catalog = Catalog.shared()
    node = Node("reading")
    usable, skipped = [], []
    # one place may hold two rows of one name: a ghost over an ordered-out entity (a paste over
    # it with ghosts); the standing or ordered-out one comes first, the ghost second (``#2``)
    for row in sorted(dump.get("rows") or (),
                      key=lambda r: (r["y"], r["x"], r["n"], bool(r.get("g")))):
        name, gx, gy = row["n"], row["x"], row["y"]
        d = int(row.get("d") or 0)
        if not catalog.has_entity(name):
            skipped.append((name, gx, gy, "not in the catalog"))
            continue
        if catalog.is_rail(name):
            skipped.append((name, gx, gy, "rails are not read"))
            continue
        size = catalog.size(name)
        try:
            cell = boundary.from_game(gx, gy, size, d if size != (1, 1) else None)
        except ValueError as exc:
            skipped.append((name, gx, gy, str(exc)))
            continue
        usable.append((row, cell, d))
    attrs = attrs_of([(r, c, d) for r, c, d in usable], catalog)
    layout = Layout(name="reading", node=node)
    ents, seen, at_pos, count = {}, {}, {}, {}
    for (row, cell, d), a in zip(usable, attrs):
        base = KEY_FORMAT.format(x=cell[0], y=cell[1], name=row["n"])
        count[base] = count.get(base, 0) + 1
        key = base if count[base] == 1 else f"{base}#{count[base]}"
        ents[key] = layout.entity(key, row["n"], cell[0], cell[1], d, a)
        at_pos[(row["n"], round(row["x"], 2), round(row["y"], 2))] = key
        state = GHOST if row.get("g") else ORDERED_OUT if row.get("dec") else STANDING
        up = row.get("up")
        seen[key] = Seen(state=state,
                         holds=tuple((h[0], h[1], h[2]) for h in row.get("hold") or ()),
                         pickup=tuple(row.get("pickup") or ()), drop=tuple(row.get("drop") or ()),
                         network=row.get("network"), grid=row.get("grid"),
                         doing=row.get("st") or "", progress=row.get("pg"),
                         upgrade=(up if isinstance(up, str) else "?") if up else None,
                         requests=_requests(row),
                         awaits=tuple((a[0], a[1]) for a in row.get("aw") or ()))
    wires = _wires(dump.get("wires") or (), at_pos)
    layout = dataclasses.replace(layout, entities=ents, wires=wires)
    if box is None:
        box = _box_read(dump, layout, catalog)
    return Reading(tuple(box), int(dump.get("tick") or 0), dump.get("surface") or "", layout,
                   seen, (), tuple(skipped))


def _wires(rows, at_pos) -> tuple:
    out = set()
    for a_n, a_x, a_y, a_c, b_n, b_x, b_y, b_c, net in rows:
        ka = at_pos.get((a_n, round(a_x, 2), round(a_y, 2)))
        kb = at_pos.get((b_n, round(b_x, 2), round(b_y, 2)))
        ca, cb = _CONNECTORS.get(a_c), _CONNECTORS.get(b_c)
        if ka is None or kb is None or ca is None or cb is None:
            continue
        ea = ka + ("." + ca[1] if ca[1] else "")
        eb = kb + ("." + cb[1] if cb[1] else "")
        a, b = sorted((ea, eb), key=natural_key)
        out.add(WireRec(str(net) if (ca[0] == "copper" and net not in (None, False)) else "", ca[0], a, b))
    return tuple(sorted(out, key=lambda w: (w.colour, natural_key(w.a), natural_key(w.b))))


# -- attributes: the blueprint's fields as the layout's attrs ---------------------------------------

#: control behaviour fields the game lists for a machine nobody set a behaviour on (measured on
#: 2.1.27): a field at its default says nothing, so a reading leaves it out
_CB_DEFAULT = {
    "circuit_condition": {"comparator": "<", "constant": 1},
    "circuit_enabled": False,
    "circuit_read_hand_contents": False,
    "circuit_contents_read_mode": 0,
    "stack_control_input_signal": {"type": "virtual", "name": "signal-S"},
}


def _plain(bp: dict) -> dict:
    """The blueprint fields of a row without a control behaviour that is all defaults."""
    cb = bp.get("control_behavior")
    if not isinstance(cb, dict):
        return bp
    rest = {k: v for k, v in cb.items() if _CB_DEFAULT.get(k, object()) != v}
    out = {k: v for k, v in bp.items() if k != "control_behavior"}
    if rest:
        out["control_behavior"] = rest
    return out


def attrs_of(items, catalog) -> list:
    """The layout attrs of each ``(row, cell, d)``: the blueprint fields of its row, read by
    ``fk.layout.blueprint.from_blueprint`` (one form: each field its own attribute, L1)."""
    ents = []
    for i, (row, cell, d) in enumerate(items, 1):
        e = dict(_plain(row.get("bp") or {}))
        # the toolkit's key in the tags (``src``) is no attribute and a reading keys by cell: two
        # rows may carry one (a ghost over an ordered-out entity, two compiles' route pieces), so
        # it is left out and each row is keyed by its number (X1: a reading never refuses a
        # state the game can be in)
        tags = e.get("tags")
        if isinstance(tags, dict) and "src" in tags:
            e["tags"] = {k: v for k, v in tags.items() if k != "src"}
        e.update(entity_number=i, name=row["n"],
                 position={"x": row["x"], "y": row["y"]})
        if d:
            e["direction"] = d
        ents.append(e)
    from ..layout import blueprint
    lay = blueprint.from_blueprint({"blueprint": {"item": "blueprint", "entities": ents}},
                                   catalog, Node("bp"), owner="?")
    by_key = {k: e.attrs for k, e in lay.entities.items()}
    return [by_key.get(f"?/{i}", ()) for i in range(1, len(items) + 1)]


# TEST: X1 there is one read; every reader in fk goes through it
# TEST: G7 every position of a reading is a whole cell
