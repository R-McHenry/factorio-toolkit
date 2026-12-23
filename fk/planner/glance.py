"""What a look reads of the game (K7, X23).

A look needs little of what a sample holds (``record.sample``: every entity, its status, what is
owed): only what the plan's conditions ask at that look. ``of(game)`` gives a ``Glance``, which has
a sample's fields and reads each when it is asked for:

- the tick, what was made and used, the stock, robots, research, the ghosts, what is owed and the
  alerts of ``MEMORY_ALERTS``, straight from the game's memory (``fk.game.memory`` and
  ``fk.game.memory_orders``; where there are item requests, what they ask is one short call);
- ``stands NAME`` by one count the game makes;
- the rest (the other alerts, power, pollution, evolution) from one whole sample.

Time stands still between two runs of the planner, so what is read late in a look is of the same
tick as what was read first; it is checked. Where the memory can't be read, ``of`` is a whole
sample, and ``pieces`` a reading of the box round them (X1).
"""
from __future__ import annotations

import json
from collections.abc import Mapping

from ..game import link, memory, memory_orders
from . import record as rec

__all__ = ["Later", "Glance", "of", "pieces", "differs", "MEMORY_ALERTS"]

#: the alerts that memory gives; the others take the status of everything that stands
MEMORY_ALERTS = ("lost", "kills", "no-material", "no-robots", "out-of-reach", "no-ammo",
                 "no-research")


class Later(Mapping):
    """A dict that is read when it is first asked for something. Asking whether it is one
    (``x or {}``) reads nothing: it is true, empty or not."""

    def __init__(self, read):
        self._read, self._have = read, None

    def _all(self) -> dict:
        if self._have is None:
            self._have = dict(self._read() or {})
        return self._have

    def __getitem__(self, key):
        return self._all()[key]

    def __iter__(self):
        return iter(self._all())

    def __len__(self):
        return len(self._all())

    def __bool__(self):
        return True

    def __repr__(self):
        return repr(self._all())


class _Standing(Later):
    """What stands, by name: one name is one count, all of them a whole sample."""

    def __init__(self, game, read):
        super().__init__(read)
        self._game, self._counted = game, {}

    def get(self, name, default=None):
        if self._have is not None:
            return self._have.get(name, default)
        if name not in self._counted:
            n = link.q(name)
            self._counted[name] = _ask(self._game, f"rcon.print(prototypes.entity[{n}] and "
                                       f"s.count_entities_filtered{{name = {n}, force = f}} or 0)")
        return self._counted[name] or default


class _Alerts(Later):
    """The alerts by kind: a kind that memory gives is read there, any other is a whole sample's."""

    def __init__(self, one, read):
        super().__init__(read)
        self._one = one

    def get(self, kind, default=None):
        got = self._one(kind) if self._have is None else None
        return self._all().get(kind, default) if got is None else got


def _ask(game, code):
    """What a short Lua answers of the surface ``s`` and the force ``f``."""
    return json.loads(game.lua(f"local s, f = game.get_surface({link.q(game.surface)}), "
                               f"game.forces[{link.q(game.force)}] {code}").strip() or "0")


class Glance:
    """The game at one tick, read a part at a time: the fields of ``record.IntervalRow``."""

    def __init__(self, game, mem):
        self._game, self._mem, self._row, self._parts = game, mem, None, {}
        with mem.look():
            self.tick = mem.tick
        self.stands = _Standing(game, lambda: self._whole().stands)
        self.alerts = _Alerts(self._alert, lambda: self._whole().alerts)

    def _whole(self):
        """One whole sample, for what the memory does not give."""
        if self._row is None:
            self._row = rec.sample(self._game)
        return self._row

    def _part(self, name, read):
        """A part from memory; from here on everything is a sample's where that fails."""
        if name not in self._parts:
            if self._row is not None:
                return None
            try:
                with self._mem.look() as m:
                    if m.tick != self.tick:
                        raise memory.Moved(self.tick, m.tick)
                    self._parts[name] = read(m)
            except memory.Unreadable as exc:
                memory.failed(self._mem, exc)
                self._whole()
                return None
        return self._parts[name]

    def _flow(self, k, name):
        got = self._part("flow", lambda m: m.made_used(self._game.surface, self._game.force))
        return getattr(self._whole(), name) if got is None else got[k]

    def _nets(self, k, name):
        got = self._part("nets", lambda m: m.networks(self._game.surface, self._game.force))
        return getattr(self._whole(), name) if got is None else got[k]

    made = property(lambda self: self._flow(0, "made"))
    used = property(lambda self: self._flow(1, "used"))
    stock = property(lambda self: self._nets(0, "stock"))
    robots = property(lambda self: self._nets(1, "robots"))
    logistic = property(lambda self: self._nets(2, "logistic"))

    @property
    def ghosts(self):
        got = self._part("ghosts", lambda m: memory_orders.counted(m, self._game))
        return self._whole().ghosts if got is None else got

    def _waiting(self, m) -> tuple:
        """What the force waits for, and what places each thing."""
        if "waiting" not in self._parts:
            self._parts["waiting"] = (memory_orders.waiting(m, self._game),
                                      memory_orders.places(m, self._game))
        return self._parts["waiting"]

    @property
    def owed(self):
        got = self._part("owed", lambda m: memory_orders.owed(
            *self._waiting(m), memory_orders.requests(m, self._game)))
        return self._whole().owed if got is None else got

    @property
    def research(self):
        got = self._part("research", lambda m: m.research(self._game.force))
        return self._whole().research if got is None else got

    def _alert(self, kind):
        """One kind of alert where memory gives it, else None."""
        if kind in ("kills", "lost"):
            got = self._part("fights", lambda m: m.kills_lost(self._game.surface,
                                                              self._game.force))
            return None if got is None else got[kind == "lost"]
        if kind in ("no-ammo", "no-research"):
            read = memory_orders.unarmed if kind == "no-ammo" else memory_orders.labs
            return self._part(kind, lambda m: read(m, self._game))
        if kind in ("no-material", "no-robots", "out-of-reach"):
            stock = self.stock
            got = self._part("waits", lambda m: memory_orders.alerts(*self._waiting(m), stock))
            return None if got is None else got[kind]
        return None

    power = property(lambda self: self._whole().power)
    pollution = property(lambda self: self._whole().pollution)
    evolution = property(lambda self: self._whole().evolution)


def of(game):
    """The game now, for a look: a ``Glance``, or a whole sample where its memory can't be read."""
    mem = memory.of(game)
    if mem is not None:
        try:
            return Glance(game, mem)
        except memory.Unreadable as exc:
            memory.failed(mem, exc)
    return rec.sample(game)


def pieces(game, wanted) -> tuple:
    """What there is of ``wanted``, ``{(cell, name)}`` on the game's surface: ``({(cell, name)}
    that are ghosts, {(cell, name)} that stand, {(cell, name, direction)} that stand and are not
    ordered out)``. A reading's answer may hold what stands near them too."""
    mem = memory.of(game)
    if mem is not None:
        try:
            with mem.look() as m:
                return m.built_cells(game.surface, game.force, wanted)
        except memory.Unreadable as exc:
            memory.failed(mem, exc)
    from ..game import read as gread
    from ..game.reading import GHOST, STANDING
    xs, ys = [c[0] for c, _n in wanted], [c[1] for c, _n in wanted]
    reading = gread.read(game, (min(xs) - 1, min(ys) - 1, max(xs) + 1, max(ys) + 1))
    lay = reading.layout
    ghosts, standing, facing = set(), set(), set()
    for k, e in lay.entities.items():
        seen = reading.seen.get(k)
        state = seen.state if seen is not None else STANDING
        cell = tuple(lay.xy(e))
        if state == GHOST:
            ghosts.add((cell, e.name))
            continue
        # an entity ordered out is not gone until a robot has taken it
        standing.add((cell, e.name))
        if state == STANDING:
            facing.add((cell, e.name, int(lay.dir(e) or 0)))
    return frozenset(ghosts), frozenset(standing), frozenset(facing)


def differs(game, row) -> str:
    """What memory gives otherwise than ``row``, a sample of the same tick; "" where it gives the
    same, or is not read."""
    mem = memory.of(game)
    if mem is None:
        return ""
    try:
        got = Glance(game, mem)
        for name in ("tick", "made", "used", "stock", "robots", "logistic", "research", "ghosts",
                     "owed") + MEMORY_ALERTS:
            a, b = ((x.alerts or {}).get(name) or {} if name in MEMORY_ALERTS
                    else getattr(x, name) for x in (got, row))
            if name == "research":              # its progress crossed as text
                a, b = ((r[0], round(r[1], 6), tuple(r[2])) for r in (a, b))
            if a != b:
                if isinstance(a, dict) and isinstance(b, dict):
                    k = next(k for k in sorted({*a, *b}) if a.get(k) != b.get(k))
                    a, b, name = a.get(k), b.get(k), f"{name} {k}"
                return f"{name} is {a} in memory and {b} by the game's own count"
    except memory.Moved:
        return ""
    except memory.Unreadable as exc:
        return str(exc)
    return ""


# TEST: X23 a look whose conditions ask only what memory gives makes no call to the game
# TEST: X23 a part that fails to read is the sample's, and the rest of the play reads through Lua
