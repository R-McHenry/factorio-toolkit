"""A reading: what one read of an area of a game returns (X1, X4, X9).

Every entity in the area in the layout's own form (name, origin cell, direction, attributes,
wires), with its live state: what it holds, what it is doing, and whether it is a ghost or
ordered out. The entities are a ``fk.layout.Layout`` whose keys are ``?/<x>,<y>,<name>`` until
they are matched to a layout (X4); the live state is beside it, by key.

A reading is a value: ``dump`` and ``load`` save and restore it as JSON, so every view runs on
a saved reading with no game (X2).
"""
from __future__ import annotations

import dataclasses
import json
from dataclasses import dataclass, field

__all__ = ["Seen", "Reading", "STANDING", "GHOST", "ORDERED_OUT", "dump", "load", "with_seen"]

STANDING, GHOST, ORDERED_OUT = "standing", "ghost", "ordered-out"


@dataclass(frozen=True)
class Seen:
    """One entity's live state."""
    state: str = STANDING           # STANDING | GHOST | ORDERED_OUT
    holds: tuple = ()               # ((inventory or lane, item, count), ...)
    doing: str = ""                 # the game's status word: working, no-power, item-ingredient-shortage ...
    progress: float | None = None
    key: str | None = None          # the layout key it matched (X4)
    path: str | None = None         # its instance path (X4)
    net: str | None = None          # its declared net (X4) or its found net (X3)
    recorded: bool = False          # the record has it: it is the toolkit's (X17)
    upgrade: str | None = None      # the entity it is ordered to become, if any
    requests: tuple = ()            # ((item, count), ...): what it asks the logistic network
                                    # for (a requester or buffer chest's requests; X1)
    awaits: tuple = ()              # ((item, count), ...): what is ordered into it and has
                                    # not arrived, robots to bring it (X1)
    pickup: tuple = ()              # target name, game centre x, y
    drop: tuple = ()
    network: int | None = None      # observed logistic network
    grid: int | None = None         # observed electric network


@dataclass(frozen=True)
class Reading:
    """One read of an area."""
    area: tuple                     # the box read (G5); of a read with no area, the box that
                                    # holds everything the force has on the surface
    tick: int
    surface: str
    layout: object                  # fk.layout.Layout: the entities and their wires, in cells
    seen: object = field(default_factory=dict)      # key -> Seen
    nets: tuple = ()                # the found nets (X3), filled by fk.game.found
    skipped: tuple = ()             # ((name, x, y, why), ...): rows the game gave that are no
                                    # whole-cell entity of the catalog (never silently lost)

# TEST: X1 a reading lists every entity of the area in the layout's form with its live state


def with_seen(reading: Reading, seen: dict, **more) -> Reading:
    """The reading with ``seen`` (and any other field) replaced."""
    return dataclasses.replace(reading, seen=seen, **more)


def dump(reading: Reading, path: str, catalog=None) -> str:
    """Save a reading as JSON."""
    lay = reading.layout
    ents = []
    for key in sorted(lay.entities):
        e = lay.entities[key]
        x, y = lay.xy(e)
        ents.append({"key": key, "name": e.name, "x": x, "y": y, "d": lay.dir(e),
                     "attrs": [list(a) for a in e.attrs]})
    doc = {"area": list(reading.area), "tick": reading.tick, "surface": reading.surface,
           "entities": ents,
           "wires": [[w.net, w.colour, w.a, w.b] for w in lay.wires],
           "seen": {k: {"state": s.state, "holds": [list(h) for h in s.holds], "doing": s.doing,
                        "progress": s.progress, "key": s.key, "path": s.path, "net": s.net,
                        "recorded": s.recorded, "upgrade": s.upgrade,
                        "requests": [list(r) for r in s.requests],
                        "pickup": s.pickup, "drop": s.drop, "network": s.network, "grid": s.grid,
                        "awaits": [list(r) for r in s.awaits]}
                    for k, s in reading.seen.items()},
           "nets": [_net_row(n) for n in reading.nets],
           "skipped": [list(s) for s in reading.skipped]}
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(doc, f, sort_keys=True, indent=1)
    return path


def _net_row(n) -> dict:
    return {"path": n.path, "items": list(n.items), "fluid": n.fluid,
            "carriers": list(n.carriers),
            "connections": [{"cell": list(c.cell) if c.cell else None, "name": c.name,
                             "key": c.key, "role": c.role, "items": list(c.items)}
                            for c in n.connections]}


def load(path: str) -> Reading:
    """A saved reading."""
    from ..geom import Node
    from ..layout import Layout, WireRec
    from . import found
    with open(path, encoding="utf-8") as f:
        doc = json.load(f)
    node = Node("reading")
    lay = Layout(name="reading", node=node)
    ents = {}
    for r in doc["entities"]:
        e = lay.entity(r["key"], r["name"], r["x"], r["y"], r["d"],
                       tuple((a, b) for a, b in r["attrs"]))
        ents[e.key] = e
    wires = tuple(WireRec(*w) for w in doc["wires"])
    lay = dataclasses.replace(lay, entities=ents, wires=wires)
    seen = {}
    for k, s in doc["seen"].items():
        seen[k] = Seen(s["state"], tuple(tuple(h) for h in s["holds"]), s["doing"], s["progress"],
                       s["key"], s["path"], s["net"], s["recorded"], s.get("upgrade"),
                       tuple(tuple(r) for r in s.get("requests") or ()),
                       tuple(tuple(r) for r in s.get("awaits") or ()),
                       tuple(s.get("pickup") or ()), tuple(s.get("drop") or ()),
                       s.get("network"), s.get("grid"))
    nets = tuple(found.net_from_row(n) for n in doc.get("nets", ()))
    return Reading(tuple(doc["area"]), doc["tick"], doc["surface"], lay, seen, nets,
                   tuple(tuple(s) for s in doc.get("skipped", ())))
