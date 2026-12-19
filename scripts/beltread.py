"""A belt that reads its net, and a condition on a hand the router placed. Uses only ``fk.api``
(B18): ``patch`` sets the fields (B14), ``place_wires`` places the wire (Y4).

    from fk.api import place_wires
    from scripts.beltread import read_belt, limit_hand, condition
    r = route(design, layout, table, options=opts)
    e = read_belt(r.layout, design, "mix", to="end/m/m", colour="red")
    e = limit_hand(e.layout, e.design, "mix", "cu.take", wire=e.wire,
                   circuit=condition("copper-plate", "<", 40))
    wired = place_wires(e.design, e.layout)             # the wires step, as a script runs it

``read_belt`` sets one belt of a routed net to read the whole belt and hold what it reads (the
game's read mode 2: every item on the belt's line, as a signal per item), and makes it a driver
of a wire whose reader is the named entity's connector. ``limit_hand`` finds the hand the router
placed at an end of a net and puts a circuit condition on it (the hand then reads a wire) or a
condition on the logistic network (no wire, Y12). Each returns the changed layout and design;
the ones given stay as they were (B19).

A field is set as the game's blueprint has it (M28, Y8): ``circuit_read_hand_contents``,
``circuit_contents_read_mode``, ``circuit_enabled``, ``circuit_condition``,
``connect_to_logistic_network``, ``logistic_condition``. What a patch changes is the player's
and a seed (S7): the router keeps the belt and the hand where they stand on the next compile.
A script calls these after the route and before the wires step, on every compile (B14).
"""
from __future__ import annotations

import dataclasses
import json
import os
import sys

if __package__ in (None, ""):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fk.api import Catalog, Misuse, WireEnd, WireNet, hand_cells, patch

#: a belt's read modes, as the game numbers them
MODES = {"pulse": 0, "hold": 1, "hold-all": 2}
COLOURS = ("red", "green")
COMPARATORS = ("<", ">", "=", "≥", "≤", "≠")
_ASCII = {">=": "≥", "<=": "≤", "!=": "≠", "==": "="}


@dataclasses.dataclass(frozen=True)
class Edited:
    """What an edit returns: the patched layout, the design with the wire, the keys of the
    entities set, the wire's path, the patch's findings (a ``patch-miss`` among them) and a
    line for each thing done."""
    layout: object
    design: object
    keys: tuple = ()
    wire: str | None = None
    findings: tuple = ()
    lines: tuple = ()


def condition(signal, comparator, constant, *, kind=None, catalog=None) -> dict:
    """A condition as the game's blueprint has it: ``signal`` compared with a number.
    ``kind`` is ``item``, ``fluid`` or ``virtual``; left out, a name starting ``signal-`` is
    virtual, a fluid of the catalog a fluid, and anything else an item."""
    cmp = _ASCII.get(comparator, comparator)
    if cmp not in COMPARATORS:
        raise Misuse(f"condition: no comparator {comparator!r}",
                     advice="comparators: " + " ".join(COMPARATORS) + " (>=, <=, != also read)")
    if kind is None:
        cat = catalog or Catalog.load()
        kind = ("virtual" if str(signal).startswith("signal-")
                else "fluid" if cat.is_fluid(signal) else "item")
    if kind not in ("item", "fluid", "virtual"):
        raise Misuse(f"condition: no signal kind {kind!r}", advice="kinds: item, fluid, virtual")
    return {"first_signal": {"type": kind, "name": str(signal)}, "comparator": cmp,
            "constant": int(constant)}


def _text(value) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (dict, list, tuple)):
        return json.dumps(value, sort_keys=True, separators=(",", ":"))
    return str(value)


def _net(design, layout, net):
    if net not in design.nets:
        raise Misuse(f"no net {net!r} in the design",
                     advice="nets: " + ", ".join(sorted(design.nets)[:20]))
    pieces = layout.route_of(net)
    if not pieces:
        raise Misuse(f"net {net!r} has no route in the layout: it is read after the route step",
                     advice="call it on the layout `route` returned")
    return pieces


def _end(text):
    """``KEY`` or ``KEY.in`` / ``KEY.out`` -> a wire end."""
    key, dot, word = str(text).rpartition(".")
    if dot and word in ("in", "out", "left", "right", "circuit"):
        return WireEnd(key, "" if word == "circuit" else word)
    return WireEnd(str(text))


def _same(a, b):
    return a.entity == b.entity and (a.connector or "") == (b.connector or "")


def _join(design, wire, colour, *, drivers=(), readers=(), near=None, what="wire"):
    """The design with ``drivers`` and ``readers`` on a wire: the wire named ``wire``, else the
    wire of ``colour`` an end of ``near`` is on already, else a new wire of ``colour``.
    -> (design, wire path)."""
    wires = dict(design.wires)
    path = wire
    if path is None and near is not None and colour is not None:
        for p, w in sorted(wires.items()):
            if w.colour == colour and any(_same(e, near) for e in w.drivers + w.readers):
                path = p
                break
    if path is not None and path in wires:
        w = wires[path]
        if colour is not None and w.colour != colour:
            raise Misuse(f"{what}: wire {path} is {w.colour}, not {colour}")
    else:
        if colour not in COLOURS:
            raise Misuse(f"{what}: a new wire has a colour", advice="colour= red or green")
        if path is None:
            n = 1
            while f"{what}{n}" in wires:
                n += 1
            path = f"{what}{n}"
        w = WireNet(path, colour)
    ends = w.drivers + w.readers
    w = dataclasses.replace(
        w, drivers=w.drivers + tuple(e for e in drivers if not any(_same(e, x) for x in ends)),
        readers=w.readers + tuple(e for e in readers if not any(_same(e, x) for x in ends)))
    wires[path] = w
    return dataclasses.replace(design, wires=wires), path


def read_belt(layout, design, net, *, to, colour=None, wire=None, mode="hold-all", cell=None,
              name=None, catalog=None) -> Edited:
    """Set one belt of ``net``'s route to read its contents in ``mode`` (``hold-all``: the whole
    belt, held; ``hold``: this belt's own cell, held; ``pulse``: each item once as it passes),
    and wire it to ``to``: an entity key of the layout, with ``.in`` or ``.out`` for a
    combinator's side. ``colour`` is the wire's (``red`` or ``green``); ``wire`` names a wire of
    the design to join instead, or the new wire. The belt is the one on ``cell``, or the belt
    of the net nearest ``to``. ``name`` is the patch's name (default ``read-NET``)."""
    cat = catalog or Catalog.load()
    if mode not in MODES:
        raise Misuse(f"read_belt: no read mode {mode!r}", advice="modes: " + ", ".join(MODES))
    if wire is None and colour is None:
        raise Misuse("read_belt: the wire has a colour, or is a wire of the design",
                     advice="colour= red or green; or wire= one of: "
                            + (", ".join(sorted(design.wires)) or "(the design has none)"))
    end = _end(to)
    if end.entity not in layout.entities:
        raise Misuse(f"read_belt: no entity {end.entity!r} in the layout to wire the belt to",
                     advice="to= an entity key, as `fk inspect` and the layout file name it")
    belts = [e for e in _net(design, layout, net) if cat.kind(e.name) == "transport-belt"]
    if not belts:
        raise Misuse(f"read_belt: the route of {net!r} has no belt to read (an underground belt "
                     f"and a splitter read nothing)")
    if cell is not None:
        cell = (int(cell[0]), int(cell[1]))
        got = [e for e in belts if tuple(layout.xy(e)) == cell]
        if not got:
            at = layout.at(cat, cell)
            raise Misuse(f"read_belt: no belt of {net!r} on {cell[0]},{cell[1]}"
                         + (f" ({at.name} {at.key} stands there)" if at is not None else ""),
                         advice="belts of the net: " + " ".join(
                             f"{layout.xy(e)[0]},{layout.xy(e)[1]}" for e in belts[:30]))
        belt = got[0]
    else:
        t = layout.entities[end.entity]
        tx, ty = cat.centre_of(t.name, layout.xy(t), layout.dir(t))
        belt = min(belts, key=lambda e: ((layout.xy(e)[0] + 0.5 - tx) ** 2
                                         + (layout.xy(e)[1] + 0.5 - ty) ** 2,
                                         layout.xy(e)[1], layout.xy(e)[0]))
    pname = name or f"read-{net}"
    p = patch(layout, design, pname, module="", cell=tuple(layout.xy(belt)), expect=belt.name,
              set={"circuit_read_hand_contents": "true",
                   "circuit_contents_read_mode": str(MODES[mode])}, catalog=cat)
    d, path = _join(design, wire, colour, drivers=(WireEnd(belt.key),), readers=(end,),
                    near=end, what="read")
    x, y = layout.xy(belt)
    return Edited(p.layout, d, (belt.key,), path, tuple(p.findings),
                  (f"belt {belt.key} at {x},{y} reads {net} ({mode}) onto wire {path} "
                   f"({d.wires[path].colour}) with {to}",))


def hands_at(layout, design, net, end, *, catalog=None) -> tuple:
    """The hands of ``net``'s route at one of its ends: ``end`` is a port path of the net (the
    hands that pick from a driver's cells or drop on a consumer's), or the key of an entity a
    hand picks from or drops on."""
    cat = catalog or Catalog.load()
    pieces = _net(design, layout, net)
    ports = {c.port: c.role for c in design.nets[net].connections}
    if end in ports:
        cells, sides = set(design.resolved(end).cells(layout.node)), \
            (0,) if ports[end] == "driver" else (1,)
    elif end in layout.entities:
        cells, sides = set(layout.cells(cat, layout.entities[end])), (0, 1)
    else:
        raise Misuse(f"no end {end!r} of net {net!r}",
                     advice="ends: " + ", ".join(sorted(ports)) + "; or an entity key")
    out = []
    for e in pieces:
        if cat.kind(e.name) != "inserter":
            continue
        pd = hand_cells(e.name, layout.xy(e), layout.dir(e), e.attrs)
        if pd is not None and any(tuple(pd[i]) in cells for i in sides):
            out.append(e)
    return tuple(out)


def limit_hand(layout, design, net, end, *, circuit=None, logistic=None, wire=None, colour=None,
               to=None, name=None, catalog=None) -> Edited:
    """Put a condition on the hand the router placed at ``end`` of ``net`` (a port path of the
    net, or the key of the entity the hand serves): ``circuit`` a condition on a wire, the hand
    then being a reader of ``wire`` (a wire of the design) or of a wire of ``colour`` with
    ``to`` (an entity key); ``logistic`` a condition on the logistic network's contents. Each
    condition is ``condition(signal, comparator, constant)`` or the blueprint's own dict. With
    several hands at the end, each gets it."""
    cat = catalog or Catalog.load()
    if circuit is None and logistic is None:
        raise Misuse("limit_hand: which condition",
                     advice="circuit=condition(...) on a wire, logistic=condition(...) on the "
                            "logistic network, or both")
    if circuit is not None and wire is None and to is None:
        raise Misuse("limit_hand: a circuit condition reads a wire",
                     advice="wire= one of: " + (", ".join(sorted(design.wires)) or "(none)")
                            + "; or to= an entity key and colour= red or green")
    hands = hands_at(layout, design, net, end, catalog=cat)
    if not hands:
        raise Misuse(f"limit_hand: the route of {net!r} has no hand at {end!r}",
                     advice="hands of the net: " + (" ".join(
                         f"{e.key}@{layout.xy(e)[0]},{layout.xy(e)[1]}"
                         for e in _net(design, layout, net) if cat.kind(e.name) == "inserter")
                         or "(none: the end is reached by belt)"))
    fields = {}
    if circuit is not None:
        fields.update(circuit_enabled="true", circuit_condition=_text(circuit))
    if logistic is not None:
        fields.update(connect_to_logistic_network="true", logistic_condition=_text(logistic))
    pname = name or f"limit-{net}-{end}".replace("/", "-")
    p = patch(layout, design, pname, module="",
              targets=[(tuple(layout.xy(e)), e.name) for e in hands], set=fields, catalog=cat)
    d, path = design, None
    if circuit is not None:
        near = _end(to) if to is not None else None
        if near is not None and near.entity not in layout.entities:
            raise Misuse(f"limit_hand: no entity {near.entity!r} in the layout")
        d, path = _join(design, wire, colour,
                        drivers=(near,) if near is not None else (),
                        readers=tuple(WireEnd(e.key) for e in hands), near=near, what="limit")
    lines = []
    for e in hands:
        x, y = layout.xy(e)
        said = []
        if circuit is not None:
            said.append(f"moves while {_say(circuit)} on wire {path}")
        if logistic is not None:
            said.append(f"moves while {_say(logistic)} in the logistic network")
        lines.append(f"hand {e.key} at {x},{y} ({end}) " + " and ".join(said))
    return Edited(p.layout, d, tuple(e.key for e in hands), path, tuple(p.findings), tuple(lines))


def _say(cond) -> str:
    if not isinstance(cond, dict):
        return str(cond)
    a = (cond.get("first_signal") or {}).get("name", "?")
    b = (cond.get("second_signal") or {}).get("name", cond.get("constant", 0))
    return f"{a} {cond.get('comparator', '<')} {b}"


def _example():
    """Corpus ``sushi-red``: the mixed belt reads itself to the end chest's wire, and the hand
    that puts copper on it stops at 40 plates on the belt."""
    from fk.api import checks, elaborate, place_wires, read_layout
    from scripts._common import corpus
    d = elaborate(corpus("sushi-red"))
    lay = read_layout(os.path.join(os.path.dirname(corpus("sushi-red")), "layout.fkp"), d)
    e1 = read_belt(lay, d, "mix", to="end/m/m", colour="red")
    e2 = limit_hand(e1.layout, e1.design, "mix", "cu.take", wire=e1.wire,
                    circuit=condition("copper-plate", "<", 40))
    e3 = limit_hand(e2.layout, e2.design, "mix", "gear.take",
                    logistic=condition("iron-gear-wheel", ">", 200))
    wired = place_wires(e3.design, e3.layout)
    for line in e1.lines + e2.lines + e3.lines + tuple(wired.lines):
        print(line)
    bad = [f for f in e1.findings + e2.findings + e3.findings + tuple(wired.findings)]
    bad += [f for f in checks(e3.design, wired.layout).findings if f.code.startswith("wire")]
    print("findings:", "; ".join(f"{f.code} {f.where}" for f in bad) or "none")
    for k in e1.keys + e2.keys + e3.keys:
        en = wired.layout.entities[k]
        print(" ", k, en.name, " ".join(f"{a}={v}" for a, v in en.attrs if a not in ("net",)))


if __name__ == "__main__":
    _example()
