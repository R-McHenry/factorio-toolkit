"""Where a plan starts: a bare character, the kickoff kit, or a factory that stands (``State``).

A state file is JSON, or text like this (any part may be left out; # starts a comment):

    machines:
      assembling-machine-2 24
      stone-furnace 48
      electric-mining-drill on iron-ore 30   # without "on ORE" the plan says on which
    stock:
      iron-plate 4000
    technologies: automation-2, logistics
    science: logistic          # everything this pack and those before it can research
    power: 12                  # MW that needs nothing from the plan (beside steam engines, solar panels)
    nests: far                 # 300 tiles off, near: 200, none, or a number (--nests)
    hours: 6                   # played so far, and the enemy's evolution now, 0 to 1 (/evolution in the game says it)
    evolution: 0.4
    hands: 0                   # no player: nothing crafted, dug or put down by hand, robots build it all
"""
from __future__ import annotations

import dataclasses
import json
import os

from fk.api import Catalog, Misuse, technologies

from scripts._common import needs_first, researched, tech_named

HERE = os.path.dirname(os.path.abspath(__file__))
#: what the game gives a new character: a drill and a furnace, put down at once and fed by hand
BARE = {"iron-plate": 8, "wood": 1}
PUT = {"hand-fed drill": 1, "hand-fed furnace": 1}


@dataclasses.dataclass(frozen=True)
class State:
    """What there is at minute 0."""
    machines: dict = dataclasses.field(default_factory=dict)    # {machine or module: how many stand}
    stock: dict = dataclasses.field(default_factory=dict)       # {item: how many lie in store}
    technologies: frozenset = frozenset()                       # what is researched
    power: float = 0.0                                          # MW from what the plan does not model
    place: float | None = None                                  # seconds a thing put down by hand, where the state says
    hands: bool = True                                          # there is a player to craft, dig and put down
    nests: str | float = "near"                                 # how far off the nests are (``attacks.py``)
    hours: float = 0.0                                          # played so far: how long its pollution has spread
    evolution: float = 0.0                                      # the enemy's now, 0 to 1
    said: str = "a bare character"
    notes: tuple = ()


def bare() -> State:
    return State(machines=dict(PUT), stock=dict(BARE))


def kit() -> State:
    with open(os.path.join(HERE, "kit.json"), encoding="utf-8") as f:
        return _of(json.load(f), "the kickoff kit, its nuclear plant built")


def _near(name, known) -> str:
    import difflib
    got = difflib.get_close_matches(name, list(known), 3)
    return f": did you mean {', '.join(got)}?" if got else ""


def _of(doc, said) -> State:
    cat, techs = Catalog.load(), technologies()
    for k in doc:
        if k not in ("machines", "stock", "technologies", "science", "power", "place", "hands", "nests", "hours", "evolution", "exact", "about"):
            raise Misuse(f"{said}: no part named {k} (machines, stock, technologies, science, power, place, hands, nests, "
                         "hours, evolution)")
    for part, ok in (("machines", lambda n: cat.has_entity(n.partition(" on ")[0]) or cat.is_item(n)),
                     ("stock", lambda n: cat.is_item(n) or cat.is_fluid(n))):
        for n, v in (doc.get(part) or {}).items():
            if not ok(n):
                raise Misuse(f"{said}: no {'machine' if part == 'machines' else 'item'} {n}"
                             + _near(n, [r['name'] for r in cat.recipes()]))
            if not isinstance(v, (int, float)) or v < 0:
                raise Misuse(f"{said}: how many {n}? got {v!r}")
    names = doc.get("technologies") or ()
    if doc.get("exact"):                        # a save made by hand may lack what a technology needs
        got = frozenset(tech_named(techs, n)[0] for n in names)
    else:
        got, _levels, _said = researched(techs, names, doc.get("science"))
    return State(dict(doc.get("machines") or {}), dict(doc.get("stock") or {}), got,
                 float(doc.get("power") or 0.0), doc.get("place"), bool(doc.get("hands", True)),
                 doc.get("nests") or "near", float(doc.get("hours") or 0.0), float(doc.get("evolution") or 0.0), said)


def parse(text, said="the state") -> State:
    """A state from its text: JSON, or the short form the module's docstring shows."""
    if text.lstrip()[:1] == "{":
        try:
            return _of(json.loads(text), said)
        except json.JSONDecodeError as e:
            raise Misuse(f"{said}: not JSON: {e}") from None
    doc, part = {}, None
    for i, raw in enumerate(text.splitlines(), 1):
        line = raw.split("#")[0].strip()
        if not line:
            continue
        head, colon, rest = line.partition(":")
        if colon:
            part = head.strip()
            if part in ("machines", "stock"):
                doc[part] = {}
                if not rest.strip():
                    continue
                line = rest.strip()
            elif part in ("technologies", "science"):
                doc[part] = [x.strip() for x in rest.split(",") if x.strip()]
                continue
            elif part == "nests":
                doc[part] = rest.strip()
                continue
            else:
                try:
                    doc[part] = float(rest)
                except ValueError:
                    raise Misuse(f"{said}, line {i}: {part} is a number, got {rest.strip()!r}") from None
                continue
        if part not in ("machines", "stock"):
            raise Misuse(f"{said}, line {i}: {line!r} stands under no machines: or stock:")
        for one in line.split(","):
            words = one.replace("=", " ").split()
            try:
                name, n = " ".join(words[:-1]), float(words[-1])
                doc[part][name] = doc[part].get(name, 0) + n
                if len(words) not in (2, 4) or len(words) == 4 and words[1] != "on":
                    raise ValueError
            except (IndexError, ValueError):
                raise Misuse(f"{said}, line {i}: a line is NAME COUNT (or DRILL on ORE COUNT), got "
                             f"{one.strip()!r}") from None
    return _of(doc, said)


def read(path) -> State:
    """A state from its file."""
    if not os.path.isfile(path):
        raise Misuse(f"no state file at {os.path.abspath(path)}")
    with open(path, encoding="utf-8") as f:
        return parse(f.read(), os.path.basename(path))


def of_reading(reading, *, technologies=(), science=None, power=0.0) -> State:
    """A state from what a reading of a game shows (``fk.api.read_reading``, ``fk read -o FILE``):
    every machine that stands, the modules in it, and what lies in chests and tanks. A reading does not
    say what is researched: name it (``technologies``, ``science``)."""
    from fk.api import technologies as all_of
    cat = Catalog.load()
    machines, stock, ghosts = {}, {}, 0
    for key, e in reading.layout.entities.items():
        seen, kind = reading.seen.get(key), cat.kind(e.name) if cat.has_entity(e.name) else ""
        if seen is not None and seen.state != "standing":
            ghosts += 1
            continue
        name = e.name.partition("@")[0]
        machines[name] = machines.get(name, 0) + 1
        for where, item, n in (seen.holds if seen is not None else ()):
            item = item.partition("@")[0]
            if "module" in str(where):
                machines[item] = machines.get(item, 0) + n
            elif kind in ("container", "logistic-container", "storage-tank", "car", "cargo-wagon"):
                stock[item] = stock.get(item, 0) + n
    got, _levels, said = researched(all_of(), technologies, science)
    note = (f"{ghosts} ghost{' is' if ghosts == 1 else 's are'} not counted",) if ghosts else ()
    return State(machines, stock, got, power, hours=reading.tick / 216000,
                 said=f"the reading at tick {reading.tick:,} (researched: {said})", notes=note)


def with_technologies(state: State, names=(), science=None) -> State:
    """The state with more researched, each technology with all it needs first."""
    got, _levels, _said = researched(technologies(), names, science)
    return dataclasses.replace(state, technologies=state.technologies | got)


__all__ = ["State", "bare", "kit", "parse", "read", "of_reading", "with_technologies", "needs_first"]
