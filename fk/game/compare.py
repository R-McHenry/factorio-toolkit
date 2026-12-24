"""Comparing a game with a layout (X7-X9, Y17).

A comparison lists three things as data: what is in the game and not in the layout, what is in
the layout and not in the game, and what stands in both with other settings or wires. A
difference in the game and not in the layout says whether the record has it (X17). Each
difference can be resolved either way, and each way is a call (X8).

A reading converts to a Literal file and back without change (X9): the blueprint string where
the codec is there, else the entity list of ``fk.layout.text`` with its ``w`` lines.
"""
from __future__ import annotations

import json
import os
import re
import shlex
from dataclasses import dataclass, replace

from ..layout import Layout, WireRec
from ..layout.text import DIR_NAMES, natural_key
from ..geom import Node
from ..report import Result, Misuse
from . import match as _match

__all__ = ["Diff", "Comparison", "compare", "to_source", "to_game", "to_literal", "from_literal",
           "as_module"]

#: what only the toolkit's layout carries: never a difference with the game. ``resource`` (the
#: ore a drill is written to stand on) is a fact about the ground, not a setting the game keeps
#: (Z4); ``fuel`` (a burner's fuel) is what an ask names, not a setting either (A2)
_TOOLKIT_ATTRS = ("net", "own", "host", "power", "patch", "seed", "resource", "fuel")
#: settings the game writes for every entity of a kind whether or not they were set: compared
#: only where the layout sets them (the game's default is no difference)
_GAME_WRITES = {"electric-energy-interface": ("buffer_size", "power_production", "power_usage")}
#: kinds whose direction means nothing in the game
_NO_DIRECTION = ("pipe", "container", "logistic-container", "infinity-container",
                 "electric-pole", "lamp", "wall", "accumulator", "solar-panel", "lab", "beacon",
                 "radar", "roboport", "reactor", "heat-pipe", "electric-energy-interface",
                 "gate", "simple-entity-with-owner", "power-switch", "land-mine", "rocket-silo",
                 "agricultural-tower", "programmable-speaker", "linked-container",
                 "proxy-container", "infinity-pipe", "heat-interface")
#: kinds the game keeps two directions of: pasted facing south one stands facing north, and west
#: stands facing east (measured, 2.1.28)
_HALF_TURN = ("generator", "storage-tank", "fusion-reactor", "rail-support")
_CONNECTOR_SUFFIX = ("in", "out", "left", "right")


@dataclass(frozen=True)
class Diff:
    kind: str                       # "game-only" | "layout-only" | "differs"
    cell: tuple
    name: str
    key: str | None = None
    recorded: bool | None = None    # game-only: does the record have it (X17)?
    fields: tuple = ()              # differs: ((field, layout value, game value), ...); wires too


@dataclass(frozen=True)
class Comparison(Result):
    game_only: tuple = ()
    layout_only: tuple = ()
    differs: tuple = ()


def _catalog(catalog):
    if catalog is not None:
        return catalog
    from ..facts.catalog import Catalog
    return Catalog.shared()


def _split_end(end: str):
    """``key`` or ``key.connector`` -> (key, connector)."""
    head, dot, tail = end.rpartition(".")
    if dot and tail in _CONNECTOR_SUFFIX:
        return head, tail
    return end, ""


def _wire_set(layout, wires, in_cells=None) -> dict:
    """{(colour, (cell, name, conn), (cell, name, conn)): WireRec} of a layout's wires, each end
    by cell and name (L2), the lower end first."""
    out = {}
    for w in wires:
        ends = []
        for end in (w.a, w.b):
            key, conn = _split_end(end)
            e = layout.entities.get(key)
            if e is None:
                ends = None
                break
            ends.append((tuple(layout.xy(e)), e.name, conn))
        if ends is None:
            continue
        a, b = sorted(ends, key=lambda t: (t[0][1], t[0][0], t[1], t[2]))
        out[(w.colour, a, b)] = w
    return out


def _game_attrs(attrs) -> dict:
    out = {}
    for k, v in attrs:
        if k in _TOOLKIT_ATTRS:
            continue
        v = _plain_value(k, v)
        if v is not None:
            out[k] = v
    return out


def _plain_value(k, v):
    """An attribute's value with what means nothing taken out: an empty list, object or text is
    no value, and so is a request whose sections name nothing (the game writes one empty section
    for every chest and roboport that has none)."""
    if v is None or (isinstance(v, str) and v.strip() in ("", "[]", "{}", "null")):
        return None
    if k == "request_filters":
        try:
            cfg = json.loads(v) if isinstance(v, str) else v
        except ValueError:
            return v
        if isinstance(cfg, dict):
            secs = [s for s in cfg.get("sections") or () if isinstance(s, dict) and s.get("filters")]
            if not secs and not any(k2 != "sections" for k2 in cfg):
                return None
    return v


def _recipe_fluid(catalog, recipe) -> bool:
    """Whether a recipe takes or makes a fluid."""
    name = str(recipe or "").split("@")[0]
    if not name or not catalog.has_recipe(name):
        return False
    r = catalog.recipe(name)
    return any(x.get("type") == "fluid" for x in (r.get("ingredients") or ()) + (r.get("products") or ()))


def _requested(v) -> dict:
    """{item: count} an ``items`` attribute asks to be put in."""
    try:
        rows = json.loads(v) if isinstance(v, str) else v
    except ValueError:
        return {}
    out = {}
    for r in rows if isinstance(rows, list) else ():
        name = ((r or {}).get("id") or {}).get("name")
        if not name:
            continue
        for at in ((r.get("items") or {}).get("in_inventory") or ()):
            out[name] = out.get(name, 0) + int(at.get("count") or 1)
    return out


def _direction_counts(catalog, want, kind) -> bool:
    """Whether the game keeps the entity's direction: not for kinds that have none, and not
    for a crafting machine whose fluid boxes are not live (the game turns an assembler with a
    fluid-free recipe back to north; a furnace has fluid boxes only if its prototype does)."""
    if kind in _NO_DIRECTION:
        return False
    if kind in ("assembling-machine", "furnace"):
        if not catalog.has_fluid_boxes(want.name):
            return False
        if kind == "assembling-machine":
            return _recipe_fluid(catalog, want.attr("recipe"))
    return True


def kept_direction(kind, d) -> int:
    """The direction the game keeps for a standing entity of ``kind`` pasted facing ``d``, where
    its direction means something."""
    return int(d or 0) % (8 if kind in _HALF_TURN else 16)


def stands_north(catalog, want, kind) -> bool:
    """Whether the game stands ``want`` facing north whichever way it was pasted: a square piece
    whose direction means nothing (a furnace, a roboport, a substation). One that is not square
    (a recycler) and the energy interface keep theirs (measured, 2.1.28)."""
    w, h = catalog.size(want.name)
    return w == h and kind != "electric-energy-interface" \
        and not _direction_counts(catalog, want, kind)


def _field_diffs(want, have, catalog, layout_dir, game_dir, holds=()) -> list:
    """The settings of a layout entity and the game's that differ. Decided per attribute (X7):
    toolkit attributes and the ground's are never compared; a furnace's recipe is the game's own
    choice, not a setting; an ``items`` request is met when the entity holds what it asks (the
    game gives a delivered request back as contents, not as a setting); a setting the game
    writes for every entity of the kind is compared only where the layout sets it."""
    out = []
    kind = catalog.kind(want.name)
    if _direction_counts(catalog, want, kind):
        a, b = kept_direction(kind, layout_dir), kept_direction(kind, game_dir)
        if a != b:
            out.append(("direction", a, b))
    wa, ha = _game_attrs(want.attrs), _game_attrs(have.attrs)
    if kind == "furnace":
        wa.pop("recipe", None)
        ha.pop("recipe", None)
    for k in _GAME_WRITES.get(kind, ()):
        if k not in wa:
            ha.pop(k, None)
    if "items" in wa or "items" in ha:
        asked = _requested(wa.pop("items", None))
        held = _requested(ha.pop("items", None))
        for h in holds:
            if len(h) >= 3 and h[0] not in ("hand",) and not str(h[0]).startswith("lane"):
                held[h[1]] = held.get(h[1], 0) + int(h[2])
        for item in sorted(asked):
            if held.get(item, 0) < asked[item]:
                out.append((f"items.{item}", asked[item], held.get(item, 0)))
    for k in sorted(set(wa) | set(ha)):
        if wa.get(k) != ha.get(k):
            out.append((k, wa.get(k), ha.get(k)))
    return out


def _as_standing(reading, want, catalog) -> Layout:
    """``want`` (a layout placed where it was pasted) with each entity the reading has under its
    name on the same cells, but at another origin cell, written with the reading's origin: the
    two then pair by cell and name (L2). It keeps its own direction where that means something,
    so a boiler standing the other way round on its cells still differs."""
    lay = reading.layout
    here = {(tuple(lay.xy(e)), e.name) for e in lay.entities.values()}
    moved = {k: e for k, e in want.entities.items() if (tuple(want.xy(e)), e.name) not in here}
    if not moved:
        return want
    names = {e.name for e in moved.values()}
    have = {(_match.footprint(lay, e, catalog), e.name): e for e in lay.entities.values()
            if e.name in names}
    ents = dict(want.entities)
    for k, e in moved.items():
        got = have.get((_match.footprint(want, e, catalog), e.name))
        if got is not None:
            d = want.dir(e) if _direction_counts(catalog, e, catalog.kind(e.name)) else lay.dir(got)
            ents[k] = want.entity(k, e.name, *lay.xy(got), d, e.attrs)
    return replace(want, entities=ents)


def compare(reading, layout, *, at=(0, 0, 0), record=None, catalog=None) -> Comparison:
    """The three lists."""
    catalog = _catalog(catalog)
    want = _as_standing(reading, _match.placed(layout, at), catalog)
    rl = reading.layout
    area = reading.area
    inside = lambda c: area[0] <= c[0] <= area[2] and area[1] <= c[1] <= area[3]
    wanted = {(tuple(want.xy(e)), e.name): k for k, e in want.entities.items()}
    stands = {(tuple(rl.xy(e)), e.name): k for k, e in rl.entities.items()}

    game_only, layout_only, differs = [], [], []
    for (cell, name), k in sorted(stands.items(), key=lambda kv: (kv[0][0][1], kv[0][0][0],
                                                                  kv[0][1])):
        if (cell, name) not in wanted:
            rec = None if record is None else record.at(cell, name) is not None
            game_only.append(Diff("game-only", cell, name, k, rec))
    for (cell, name), k in sorted(wanted.items(), key=lambda kv: (kv[0][0][1], kv[0][0][0],
                                                                  kv[0][1])):
        if (cell, name) not in stands and inside(cell):
            layout_only.append(Diff("layout-only", cell, name, k))

    fields = {}
    for (cell, name), wk in wanted.items():
        gk = stands.get((cell, name))
        if gk is None:
            continue
        seen = (getattr(reading, "seen", None) or {}).get(gk)
        f = _field_diffs(want.entities[wk], rl.entities[gk], catalog,
                         want.dir(want.entities[wk]), rl.dir(rl.entities[gk]),
                         holds=seen.holds if seen is not None else ())
        if seen is not None and seen.state == "ordered-out":
            # it stands, but robots will take it: the game is not yet what the layout says
            f = [("state", "standing", "ordered-out")] + list(f)
        if f:
            fields[(cell, name)] = (wk, f)

    # wires: those of the layout whose both ends stand, against those of the reading
    ww = _wire_set(want, want.wires)
    gw = _wire_set(rl, rl.wires)
    try:
        from ..circuits import copper
        # Y17: the copper wires of the reading the layout lacks, as the copper module names them
        matched = _match.match(reading, want, record=record, catalog=catalog)
        gw.update(_wire_set(rl, copper.extra_wires(want, matched, catalog)))
    except (NotImplementedError, ImportError, AttributeError):
        pass                            # the reading's own copper rows above say the same
    standing = set(stands)
    for key, _w in sorted(ww.items(), key=lambda kv: str(kv[0])):
        colour, a, b = key
        if (a[0], a[1]) not in standing or (b[0], b[1]) not in standing:
            continue                    # an end that is not there is a missing entity already
        if key not in gw:
            fields.setdefault((a[0], a[1]), (wanted.get((a[0], a[1])), []))[1].append(
                (f"wire:{colour}", (b[0], b[1], b[2]), None))
    for key, _w in sorted(gw.items(), key=lambda kv: str(kv[0])):
        colour, a, b = key
        ina, inb = (a[0], a[1]) in wanted, (b[0], b[1]) in wanted
        if not (ina or inb) or key in ww:
            continue                    # a wire between two things the layout does not hold
        here, other = (a, b) if ina else (b, a)
        fields.setdefault((here[0], here[1]), (wanted.get((here[0], here[1])), []))[1].append(
            (f"wire:{colour}", None, (other[0], other[1], other[2])))
    for (cell, name), (k, f) in sorted(fields.items(), key=lambda kv: (kv[0][0][1], kv[0][0][0],
                                                                       kv[0][1])):
        differs.append(Diff("differs", cell, name, k, None, tuple(f)))

    lines = [f"compare: {len(game_only)} only in the game, {len(layout_only)} only in the "
             f"layout, {len(differs)} differ"]
    gone = {(tuple(rl.xy(e)), e.name) for k, e in rl.entities.items()
            if getattr((getattr(reading, "seen", None) or {}).get(k), "state", "") == "ordered-out"}
    for d in game_only:
        lines.append(f"  game only: {d.name} at {d.cell[0]},{d.cell[1]}"
                     + (" (ordered out, still standing)" if (d.cell, d.name) in gone else "")
                     + ("" if d.recorded is None else
                        " (the toolkit pasted it)" if d.recorded else " (not in the record)"))
    for d in layout_only:
        lines.append(f"  layout only: {d.name} at {d.cell[0]},{d.cell[1]} ({d.key})")
    for d in differs:
        what = ", ".join(f"{f} {a!r} -> {b!r}" for f, a, b in d.fields)
        lines.append(f"  differs: {d.name} at {d.cell[0]},{d.cell[1]}: {what}")
    return Comparison(game_only=tuple(game_only), layout_only=tuple(layout_only),
                      differs=tuple(differs), lines=tuple(lines))

# TEST: X7 the three lists; a game-only row says whether the record has it
# TEST: Y17 a copper wire in the game that the layout lacks is a difference


# -- entity lines, for Literal files and source -------------------------------------------------

def _quote(v: str) -> str:
    if v == "" or re.search(r"[\s'\"\\#]", v):
        return "'" + v.replace("'", "'\"'\"'") + "'"
    return v


def _entity_line(name, x, y, d, attrs, label=None) -> str:
    parts = [f"{label}:" if label else "", name, f"{x},{y}"]
    if d:
        parts.append(DIR_NAMES[d % 16])
    parts += [f"{k}={_quote(str(v))}" for k, v in sorted(attrs)]
    return " ".join(p for p in parts if p)


def _parse_line(line: str):
    """(label, name, x, y, d, attrs) of an entity line, or None for a blank or comment."""
    toks = shlex.split(line, comments=True)
    if not toks:
        return None
    label = None
    if toks[0].endswith(":"):
        label, toks = toks[0][:-1], toks[1:]
    name, pos, rest = toks[0], toks[1], toks[2:]
    x, y = (int(v) for v in pos.split(","))
    d = 0
    if rest and rest[0] in DIR_NAMES:
        d, rest = DIR_NAMES.index(rest[0]), rest[1:]
    attrs = tuple(sorted(tuple(r.split("=", 1)) for r in rest if "=" in r))
    return label, name, x, y, d, attrs


def to_literal(reading, path: str, *, catalog=None, editable=False) -> str:
    """With editable=True write labelled source and local copper component ids. Otherwise
    a reading as a Literal file (X9, L4): a blueprint string where the codec is there, else an
    entity list, one line for each entity and a ``w`` line for each wire. Returns the path."""
    catalog = _catalog(catalog)
    lay = reading.layout
    text = None
    if editable:
        from ..layout.text import entity_line, sort_wires, split_end
        labels, lines, used = {}, [], set()
        # Use observed components, never transient game network numbers, as source ids.
        from collections import defaultdict
        adjacent = defaultdict(set)
        for wire in lay.wires:
            if wire.colour == "copper" and wire.a in lay.entities and wire.b in lay.entities:
                adjacent[wire.a].add(wire.b)
                adjacent[wire.b].add(wire.a)
        power = {}
        for key in sorted(lay.entities, key=natural_key):
            ent = lay.entities[key]
            x, y = lay.xy(ent)
            base = ("m" if x < 0 else "p") + str(abs(x)) + "_" + (
                "m" if y < 0 else "p") + str(abs(y)) + "_" + ent.name
            label = base
            i = 1
            while label in used:
                i += 1
                label = f"{base}_{i}"
            used.add(label)
            labels[key] = label
            if catalog.kind(ent.name) == "electric-pole":
                todo = [key]
                while todo:
                    k = todo.pop()
                    if k not in power:
                        power[k] = label
                        todo.extend(adjacent[k])
                ent = ent.with_attrs(power=power[key])
            lines.append(entity_line(lay, ent, key=False, label=label))

        def end(s):
            k = split_end(s)[0]
            return labels[k] + s[len(k):]

        for w in sort_wires(lay.wires):
            net = w.net
            if w.colour == "copper":
                net = power.get(w.a, power.get(w.b, net))
            lines.append(f"w {net or '-'} {w.colour} {end(w.a)} {end(w.b)}")
        text = "\n".join(lines) + "\n"
    try:
        from ..layout import blueprint
        if not editable:
            text = blueprint.encode(blueprint.to_blueprint(lay, catalog))
    except NotImplementedError:
        text = None
    if text is None:
        lines = [f"# fk literal: {len(lay.entities)} entities of the reading at tick "
                 f"{reading.tick}"]
        for k in sorted(lay.entities, key=natural_key):
            e = lay.entities[k]
            x, y = lay.xy(e)
            lines.append(_entity_line(e.name, x, y, lay.dir(e) or 0, e.attrs, label=k))
        for w in lay.wires:
            lines.append(f"w {w.net or '-'} {w.colour} {w.a} {w.b}")
        text = "\n".join(lines) + "\n"
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return path


def from_literal(path: str, *, catalog=None):
    """A Literal file back to a layout, without change (X9)."""
    catalog = _catalog(catalog)
    with open(path, encoding="utf-8") as f:
        text = f.read()
    node = Node("literal")
    lay = Layout(name="literal", node=node)
    if text.strip()[:1].isdigit():
        from ..layout import blueprint
        return blueprint.from_blueprint(blueprint.decode(text), catalog, node, owner="?")
    ents, wires = {}, []
    for line in text.splitlines():
        if line.startswith("w "):
            _w, net, colour, a, b = line.split()
            wires.append(WireRec("" if net == "-" else net, colour, a, b))
            continue
        row = _parse_line(line)
        if row is None:
            continue
        label, name, x, y, d, attrs = row
        key = label or f"?/{x},{y},{name}"
        ents[key] = lay.entity(key, name, x, y, d, attrs)
    import dataclasses
    return dataclasses.replace(lay, entities=ents, wires=tuple(wires))


def as_module(reading, name: str, *, literal_file: str | None = None, catalog=None) -> str:
    """A starting point for source (X9): ``.fk`` text of a module holding the Literal, with
    ports where the found nets cross its edge."""
    catalog = _catalog(catalog)
    if not reading.nets:
        from . import found
        reading = found.found_nets(reading, catalog=catalog)
    lay = reading.layout
    a = reading.area
    lines = [f"# a starting point from a reading of {a[0]},{a[1]},{a[2]},{a[3]} at tick "
             f"{reading.tick}", f"module {name} box ({a[0]}, {a[1]}) ({a[2]}, {a[3]}) {{",
             f'  body = Literal<file="{literal_file or name + ".lit"}"> @(0, 0)']
    inside = lambda c: a[0] <= c[0] <= a[2] and a[1] <= c[1] <= a[3]
    used, n = set(), 0
    for net in reading.nets:
        for k in net.carriers:
            e = lay.entities[k]
            kind = catalog.kind(e.name)
            if kind not in ("transport-belt", "underground-belt", "splitter"):
                continue
            d = lay.dir(e) or 0
            sx, sy = _step_of(d)
            if kind == "underground-belt" and e.attr("ug") == "in":
                front_open = False
            else:
                front_open = any(not inside((c[0] + sx, c[1] + sy)) for c in
                                 lay.cells(catalog, e)
                                 if not lay.at(catalog, (c[0] + sx, c[1] + sy)))
            back_open = kind != "underground-belt" or e.attr("ug") == "in"
            back_open = back_open and any(
                not inside((c[0] - sx, c[1] - sy)) for c in lay.cells(catalog, e))
            x, y = lay.xy(e)
            items = ", ".join(net.items)        # empty: the reading found no items on this net
            for way, open_, side in (("out", front_open, _side_of(d)),
                                     ("in", back_open, _side_of((d + 8) % 16))):
                if open_ and (k, way) not in used:
                    used.add((k, way))
                    n += 1
                    if items:
                        lines.append(f"  port p{n}: {way} {items} @({x}, {y}, {side})"
                                     f"  # {net.path}")
                    else:       # M20: a port states its items; none are known, so none are invented
                        lines.append(f"  # port p{n}: {way} <items unknown> @({x}, {y}, {side})"
                                     f"  # {net.path}: no items found; state them to use it")
    lines.append("}")
    return "\n".join(lines) + "\n"


def _step_of(d):
    from ..geom import cells
    return cells.side_step(cells.side_of_dir(d % 16))


def _side_of(d):
    from ..geom import cells
    return cells.side_of_dir(d % 16)


# -- resolving a difference ------------------------------------------------------------------------

def _local_cell(cell, origin):
    """A game cell in a Literal's own cells, ``origin`` = (x, y, rot) where the Literal's (0, 0)
    stands: the inverse of ``match.placed``'s turn and shift."""
    from ..geom import cells
    x, y = cell[0] - int(origin[0]), cell[1] - int(origin[1])
    rot = int(origin[2]) % 4 if len(origin) > 2 else 0
    return cells.turn(x, y, (-rot) % 4)


def to_source(diff: Diff, reading, source_path: str, *, origin=(0, 0, 0)):
    """Resolve a difference the game's way: the game's side written into source (X8). ``source_path``
    is a Literal entity-list file whose (0, 0) stands at ``origin`` in the game. Returns the
    lines changed as ``("+" | "-", text)`` rows."""
    if not os.path.exists(source_path):
        raise Misuse(f"{source_path}: no such file")
    with open(source_path, encoding="utf-8") as f:
        text = f.read()
    if text.strip()[:1].isdigit():
        raise Misuse(f"{source_path} is a blueprint string: write the reading with "
                     "compare.to_literal and replace it, or give an entity-list Literal")
    rot = int(origin[2]) % 4 if len(origin) > 2 else 0
    lx, ly = _local_cell(diff.cell, origin)
    lines = text.split("\n")
    rl = reading.layout
    game = None
    for e in rl.entities.values():
        if tuple(rl.xy(e)) == tuple(diff.cell) and e.name == diff.name:
            game = e
            break
    changed = []

    def at_line(i):
        try:
            row = _parse_line(lines[i])
        except ValueError:
            return None
        return row if row and row[1] == diff.name and (row[2], row[3]) == (lx, ly) else None

    idx = [i for i in range(len(lines)) if at_line(i)]
    if diff.kind == "layout-only":
        for i in reversed(idx):
            changed.append(("-", lines[i]))
            del lines[i]
    else:
        if game is None:
            raise Misuse(f"the reading has no {diff.name} at {diff.cell[0]},{diff.cell[1]}")
        d = ((rl.dir(game) or 0) - rot * 4) % 16
        if diff.kind == "game-only":
            new = _entity_line(diff.name, lx, ly, d, game.attrs)
            lines.insert(len(lines) - 1 if lines and lines[-1] == "" else len(lines), new)
            changed.append(("+", new))
        else:
            if not idx:
                raise Misuse(f"{source_path} has no {diff.name} at {lx},{ly} to change")
            i = idx[0]
            label = _parse_line(lines[i])[0]
            new = _entity_line(diff.name, lx, ly, d, game.attrs, label=label)
            changed.append(("-", lines[i]))
            changed.append(("+", new))
            lines[i] = new
    with open(source_path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines))
    return tuple(changed)


def to_game(diff: Diff, game, layout, *, at=(0, 0, 0), catalog=None, forced: bool = False,
            **kw):
    """Resolve a difference the layout's way: the layout's side written into the game (X8), by
    the calls of ``fk.game.write``. Returns the ``Changed`` of each call made. ``forced`` is the
    paste's (X10): off, an entity on ground the game has not generated is not pasted and said."""
    from . import write
    catalog = _catalog(catalog)
    want = _match.placed(layout, at)
    if diff.kind == "game-only":
        return (write.remove(game, entities=[(diff.cell, diff.name)], catalog=catalog),)
    one = None
    if diff.key in want.entities:
        import dataclasses
        one = dataclasses.replace(want, entities={diff.key: want.entities[diff.key]}, wires=())
    out = []
    plain = [f for f in diff.fields if not f[0].startswith("wire:")]
    if diff.kind == "layout-only" or plain:
        if one is None:
            raise Misuse(f"the layout has no {diff.name} at {diff.cell[0]},{diff.cell[1]}")
        out.append(write.paste(game, one, (0, 0, 0), name=f"resolve {diff.name}",
                               ghosts=not game.free, forced=forced, catalog=catalog))
    for field, lay_end, game_end in (f for f in diff.fields if f[0].startswith("wire:")):
        colour = field.split(":", 1)[1]
        here = (diff.cell, diff.name)
        if lay_end is not None:
            out.append(write.add_wire(game, here, (lay_end[0], lay_end[1], lay_end[2]), colour))
        else:
            out.append(write.cut_wire(game, here, (game_end[0], game_end[1], game_end[2]),
                                      colour))
    return tuple(out)

# TEST: X8 each difference resolves either way and compares clean afterwards
# TEST: X9 reading -> Literal -> reading is unchanged; the module's ports are where found nets cross
