"""The one read of a game: an area in, a reading out (X1, G7).

Every view is a function of what this returns (X2); no view makes a game call of its own. The
Lua (``lua/read.lua``) lists each entity of the area as a blueprint lists it (the blueprint's own
fields), plus its live state and every player wire; positions cross through ``fk.geom.boundary``
(G7) and nowhere else.
"""
from __future__ import annotations

import dataclasses
import json
import os

from ..geom import Node, cells as _cells, boundary
from ..layout import Layout, WireRec
from ..layout.text import natural_key
from . import link
from .reading import Reading, Seen, STANDING, GHOST, ORDERED_OUT

__all__ = ["read", "lua_read", "game_area", "area_of", "attrs_of", "from_rows", "KEY_FORMAT"]

KEY_FORMAT = "?/{x},{y},{name}"

#: blueprint fields that are not an entity's attributes (the layout holds them as cell, direction)
_OWN = ("entity_number", "name", "position", "direction", "tags")
_UG_BACK = {"input": "in", "output": "out"}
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
    """A box of cells -> the game's area: the corners of the tiles it covers, the far one just
    past its last cell (G7)."""
    x0, y0 = boundary.tile_of((box[0], box[1]))
    x1, y1 = boundary.tile_of((box[2], box[3]))
    return x0, y0, x1 + 1, y1 + 1


def lua_read(surface: str, box, *, force: str = "player", tag: str = "read") -> str:
    """The Lua of the one read: ``fk/<tag>.json`` in script-output holds ``{tick, surface, rows,
    wires}``; it replies with the row count."""
    x0, y0, x1, y1 = game_area(area_of(box))
    return link.lua_text("read", SURFACE=link.q(surface), FORCE=link.q(force), TAG=tag,
                         X0=x0, Y0=y0, X1=x1, Y1=y1)


def read(game, area, *, catalog=None) -> Reading:
    """Read an area (a box or ``X0,Y0,X1,Y1``) of a game."""
    box = area_of(area)
    tag = f"read-{os.getpid()}"
    dump = game.read_output(lua_read(game.surface, box, force=game.force, tag=tag), tag, "read")
    return from_rows(dump, box, catalog=catalog)


def from_rows(dump: dict, box, *, catalog=None) -> Reading:
    """A reading from the Lua's answer: positions into cells (G7), blueprint fields into
    attributes, wires into ``WireRec`` rows. A function of the dump alone (X2)."""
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
            skipped.append((name, gx, gy, "rails are not covered"))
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
                         doing=row.get("st") or "", progress=row.get("pg"),
                         upgrade=(up if isinstance(up, str) else "?") if up else None)
    wires = _wires(dump.get("wires") or (), at_pos)
    layout = dataclasses.replace(layout, entities=ents, wires=wires)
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
    """The layout attrs of each ``(row, cell, d)``: the blueprint fields of its row, through
    ``fk.layout.blueprint.from_blueprint`` where the codec is there, else the same fields the
    codec reads (recipe, quality, ``ug``, the rest as ``config`` JSON)."""
    ents = []
    for i, (row, cell, d) in enumerate(items, 1):
        e = dict(_plain(row.get("bp") or {}))
        # the toolkit's key in the tags (``src``) is no attribute and a reading keys by cell: two
        # rows may carry one (a ghost over an ordered-out entity, two builds' route pieces), so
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
    try:
        from ..layout import blueprint
        lay = blueprint.from_blueprint({"blueprint": {"item": "blueprint", "entities": ents}},
                                       catalog, Node("bp"), owner="?")
    except NotImplementedError:
        return [_fallback_attrs(e) for e in ents]
    by_key = {k: e.attrs for k, e in lay.entities.items()}
    return [by_key.get(f"?/{i}", ()) for i in range(1, len(items) + 1)]


def _fallback_attrs(ent: dict) -> tuple:
    """What ``from_blueprint`` would make of one entity's fields (the codec's own rules)."""
    extra = {k: v for k, v in ent.items() if k not in _OWN}
    attrs = {}
    if extra.get("recipe"):
        rq = extra.pop("recipe_quality", None)
        attrs["recipe"] = extra.pop("recipe") + (f"@{rq}" if rq and rq != "normal" else "")
    extra.pop("recipe_quality", None)
    if extra.get("quality"):
        q = extra.pop("quality")
        if q != "normal":
            attrs["quality"] = q
    if extra.get("type") in _UG_BACK:
        attrs["ug"] = _UG_BACK[extra.pop("type")]
    if extra:
        attrs["config"] = json.dumps(extra, sort_keys=True, separators=(",", ":"),
                                     ensure_ascii=True)
    return tuple(sorted(attrs.items()))

# TEST: X1 there is one read; every reader in fk goes through it
# TEST: G7 every position of a reading is a whole cell
