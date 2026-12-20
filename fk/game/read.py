"""The one read of a game: an area in, a reading out (X1, G7). With no area it is everything
the force has on the surface.

Every view is a function of what this returns (X2); no view makes a game call of its own. The
Lua (``lua/read.lua``) lists each entity of the area as a blueprint lists it (the blueprint's own
fields), plus its live state and every player wire; positions cross through ``fk.geom.boundary``
(G7) and nowhere else.
"""
from __future__ import annotations

import dataclasses
import math
import os

from ..geom import Node, cells as _cells, boundary
from ..layout import Layout, WireRec
from ..layout.text import natural_key
from . import link
from .reading import Reading, Seen, STANDING, GHOST, ORDERED_OUT

__all__ = ["read", "lua_read", "game_area", "area_of", "attrs_of", "from_rows", "KEY_FORMAT"]

KEY_FORMAT = "?/{x},{y},{name}"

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


def read(game, area=None, *, catalog=None) -> Reading:
    """Read an area (a box or ``X0,Y0,X1,Y1``) of a game; with no area, everything the force
    has on the surface (X1). The reading's ``area`` is then the box that holds it all."""
    # TEST: X1 tests/test_runner_pass_views.py a read with no area sends none and takes the
    #       box the game answers with
    box = area_of(area) if area is not None else None
    tag = f"read-{os.getpid()}"
    dump = game.read_output(lua_read(game.surface, box, force=game.force, tag=tag), tag, "read")
    return from_rows(dump, box, catalog=catalog)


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
        catalog = Catalog.load()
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
