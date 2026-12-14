"""Space platforms as data (``platform.json`` of the chosen data set, measured in the game by
``tools/read_platform.py``; Z7-Z9).

What the game says, measured (2.1.27, Space Age):

- A platform's ground is two tiles: ``space-platform-foundation`` (ground) and ``empty-space``.
  Nothing a factory is built of stands on empty space (every placeable entity was tried there;
  only the robots, which are not built, were allowed).
- The starter pack lays the hub (8x8) and foundation one cell round it (10x10).
- **Surface conditions.** An entity may stand only where each of its ``surface_conditions``
  (property, min, max) holds for the surface's properties. The platform's are pressure 0,
  gravity 0, magnetic field 0, no day and night: so a chest (gravity >= 0.1) or a stone furnace
  (pressure >= 10) never stands on a platform, and a thruster, a collector, a crusher or the
  hub (pressure 0, or gravity 0) never on a planet. Checked with ``can_place_entity`` for every
  placeable entity on a platform and on the lab surface (nauvis's properties): no entity stood
  against its conditions; those refused where their conditions hold want something else (a
  resource, water, a rail, one hub to a platform, the edge rules below).
- **Edge rules.** The thruster stands with its 4x5 body on foundation and the 4x88 cells behind
  it (south of it; it does not turn) empty space. The asteroid collector stands with the two
  rows at its back (its own back two rows) on foundation and the four rows ahead of it from its
  front row empty space; it turns. Each rule was checked by flipping every cell of a window
  round it alone: the game refused exactly when a rule cell was flipped.

All cells are relative to the entity's origin cell (``fk.geom.cells``) and facing as stated.
These are facts for the script and for the ground check the script calls (Z9): nothing here
reads a game or a terrain file.

Not measured: whether the game refuses (or removes the entity for) foundation laid later into a
thruster's or collector's empty cells (the prototype's rules say ``remove_on_collision``), and
the platform's rules for laying foundation only next to what stands.
"""
from __future__ import annotations

import json

from . import pack as _pack

__all__ = ["load", "FOUNDATION", "EMPTY", "HUB", "properties", "conditions", "unmet",
           "allowed_on", "platform_only", "planet_only", "edge_rule", "turns", "starter_foundation",
           "stands_on_empty", "refusals", "foundation_over_rule"]

FOUNDATION = "space-platform-foundation"
EMPTY = "empty-space"
HUB = "space-platform-hub"
#: the properties a platform's surface has
PLATFORM = "space-platform"

_CACHE = {}


def load(path=None) -> dict:
    p = path or _pack.path("platform.json")
    if p not in _CACHE:
        with open(p, encoding="utf-8") as f:
            _CACHE[p] = json.load(f)
    return _CACHE[p]


def properties(surface: str = PLATFORM) -> dict:
    """The surface properties of ``space-platform`` or of a planet (``nauvis``, ``vulcanus``...),
    each property not stated at its default."""
    doc = load()
    props = doc["properties"]
    if surface not in props:
        raise KeyError(f"no surface {surface}: one of {', '.join(sorted(props))}")
    return dict(doc["property_defaults"], **props[surface])


def conditions(name: str) -> tuple:
    """An entity's surface conditions as ((property, min, max), ...); () for none."""
    return tuple(tuple(c) for c in load()["conditions"].get(name, ()))


def unmet(name: str, props) -> tuple:
    """The conditions of ``name`` that ``props`` (a surface name or a properties dict) fails."""
    if isinstance(props, str):
        props = properties(props)
    defaults = load()["property_defaults"]
    out = []
    for prop, lo, hi in conditions(name):
        v = props.get(prop, defaults.get(prop))
        if v is None or v < lo or v > hi:
            out.append((prop, lo, hi))
    return tuple(out)


def allowed_on(name: str, props) -> bool:
    """Whether the surface conditions of ``name`` hold on a surface (Z8)."""
    return not unmet(name, props)
    # TEST: Z8 iron-chest and stone-furnace are not allowed on space-platform, thruster and
    #       crusher are not allowed on nauvis; assembling-machine-1 is allowed on both


def platform_only(names=None) -> tuple:
    """The entities (of ``names``, default every one with conditions) allowed on a platform and
    on no planet."""
    doc = load()
    planets = [p for p in doc["properties"] if p != PLATFORM]
    names = names if names is not None else doc["conditions"]
    return tuple(sorted(n for n in names if allowed_on(n, PLATFORM)
                        and not any(allowed_on(n, p) for p in planets)))


def planet_only(names=None) -> tuple:
    """The entities (of ``names``, default every one with conditions) not allowed on a platform."""
    names = names if names is not None else load()["conditions"]
    return tuple(sorted(n for n in names if not allowed_on(n, PLATFORM)))


def turns(name: str) -> bool:
    """Whether the game turns ``name`` (False: it faces north whatever it is given)."""
    r = load()["edge_rules"].get(name)
    return True if r is None else bool(r.get("rotatable", True))


def edge_rule(name: str, d: int = 0):
    """(foundation cells, empty cells) that ``name`` facing ``d`` needs, relative to its origin
    cell, or None for an entity with no edge rule (Z9). An entity that does not turn has its
    north rule whatever ``d``."""
    r = load()["edge_rules"].get(name)
    if r is None:
        return None
    dirs = r["directions"]
    row = dirs.get(str(int(d))) if turns(name) else dirs["0"]
    if row is None:
        raise KeyError(f"{name}: no rule facing {d}")
    return (frozenset(map(tuple, row["foundation"])), frozenset(map(tuple, row["empty"])))
    # TEST: Z9 the thruster's rule is 20 foundation cells and 352 empty ones at every direction;
    #       the collector's facing north is rows 0..1 foundation and rows -4..-1 empty, 3 wide


def starter_foundation(hub_cell=(0, 0)) -> frozenset:
    """The foundation the starter pack lays with a hub whose origin cell is ``hub_cell``."""
    hx, hy = hub_cell
    return frozenset((hx + x, hy + y) for x, y in load()["hub"]["starter_foundation"])


def stands_on_empty(name: str) -> bool:
    """Whether the game lets ``name`` stand on empty space (measured: only the robots)."""
    return name in load().get("stand_on_empty", ())


def refusals(name: str, cell, d: int, footprint, *, empty=frozenset(), props=None) -> list:
    """Why the game would refuse ``name`` at origin ``cell`` facing ``d`` over ``footprint`` (its
    cells) on ground whose empty-space cells are ``empty`` and whose surface properties are
    ``props`` (a surface name or a dict; None: not judged). -> [(code, message)], empty when it
    may stand. Codes: ``surface`` (a surface condition fails), ``empty-space`` (a footprint cell
    on empty space), ``edge`` (a thruster's or collector's cell of foundation or of empty space
    is not), ``turned`` (an entity that does not turn is given another direction)."""
    out = []
    if props is not None:
        for prop, lo, hi in unmet(name, props):
            out.append(("surface", f"{name} needs {prop} {lo:g}..{hi:g}"))
    rule = edge_rule(name, d)
    if rule is not None and not turns(name) and int(d) % 16 != 0:
        out.append(("turned", f"{name} does not turn: the game builds it facing north"))
    if not stands_on_empty(name):
        on = sorted(c for c in footprint if c in empty)
        if on:
            out.append(("empty-space", f"{name} stands on empty space at "
                        + " ".join(f"{x},{y}" for x, y in on[:6]) + (" ..." if len(on) > 6 else "")))
    if rule is not None:
        x0, y0 = cell
        need_f, need_e = rule
        bad_f = sorted((x0 + x, y0 + y) for x, y in need_f if (x0 + x, y0 + y) in empty)
        bad_e = sorted((x0 + x, y0 + y) for x, y in need_e if (x0 + x, y0 + y) not in empty)
        if bad_f and not any(code == "empty-space" for code, _ in out):
            out.append(("edge", f"{name} needs foundation under {len(bad_f)} cells from "
                        f"{bad_f[0][0]},{bad_f[0][1]}"))
        if bad_e:
            out.append(("edge", f"{name} needs empty space on {len(bad_e)} cells from "
                        f"{bad_e[0][0]},{bad_e[0][1]} (of {len(need_e)})"))
    return out
    # TEST: Z9 a thruster on a 4x5 foundation island with nothing behind it has no refusal; one
    #       foundation cell 50 rows behind it gives an edge refusal; a chest on a platform a
    #       surface refusal; a belt over empty space an empty-space refusal


def foundation_over_rule(name, cell, d, tile_cells):
    """Whether laying foundation on ``tile_cells`` beside a standing ``name`` is refused by the
    game or removes the entity (the prototype's rules say ``remove_on_collision``)."""
    # STUB: measure in the game: a thruster and a collector standing, then foundation laid (by a
    #       player's tile ghost and by a paste) into their empty cells; record refused or removed
    raise NotImplementedError("foundation laid into an edge rule's empty cells is not measured")
