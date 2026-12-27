"""A fake planner game for the play tests: no server, time moved by hand, in milliseconds.

``FakePlanner`` is ``tests._fake_link.FakeGame`` (every Lua text it is sent is kept; each write
call is answered from a reply scripted by its Lua file) made free like the planner (K13), with
the calls ``fk.planner.play`` makes on ``fk.planner.game.PlannerGame``:

- time: ``tick()`` (the ``rcon.print(game.tick)`` Lua), ``run_to(tick)``, ``speed(f)``;
- save states: ``save(name)``, ``load(name)``, ``saves()``;
- the sample Lua of ``fk.planner.record.SAMPLE_LUA``: answered with the force's counts from the
  scripted functions ``made(tick)``, ``used(tick)``, ``stands(tick)``, ``ghosts(tick)``,
  ``robots(tick)``, ``research(tick)``, each of the game's tick;
- the capital read's Lua (``fk/game/lua/capital.lua``): answered with ``capital(tick)``, the raw
  reply as the game gives it (default an empty one);
- the one read (``read_output``): ``dump`` as ``FakeGame`` has it, or a callable of the tick.

The game is a function of its tick, so the same save and the same actions give the same game
(K11) by construction: what the tests check is that a play reads it the same way twice.
"""
from __future__ import annotations

import copy
import json

from tests._fake_link import FakeGame

SAMPLE_MARK = "get_item_production_statistics"
CAPITAL_MARK = "products_finished"
PROBE_MARK = "ask.cells"        # fk/game/lua/probe.lua, which names products_finished too


def rising(item, per_minute, start=0):
    """``made(tick)``: ``per_minute`` of ``item`` each game minute from tick ``start`` on."""
    def made(t):
        return {item: max(0, (t - start)) * per_minute // 3600} if t > start else {}
    return made


class FakePlanner(FakeGame):
    kind = "planner"
    free = True

    def __init__(self, folder=None, *, tick=0, made=None, used=None, stands=None, ghosts=None,
                 robots=None, research=None, dump=None, replies=None, capital=None,
                 stock=None, alerts=None):
        super().__init__(folder, free=True, tick=tick, dump=dump, replies=replies,
                         surface="lab", force="lab")
        self.kind = "planner"
        self.made = made or (lambda t: {})
        self.used = used or (lambda t: {})
        self.stands_of = stands or (lambda t: {})
        self.ghosts_of = ghosts or (lambda t: {})
        self.robots_of = robots or (lambda t: (0, 0))
        self.research_of = research or (lambda t: ("", 0.0, []))
        # what the logistic networks hold and the alerts (K25), functions of the tick
        self.stock_of = stock or (lambda t: {})
        self.alerts_of = alerts or (lambda t: {})
        # the capital read's raw reply (fk/game/lua/capital.lua), a function of the tick
        self.capital_of = capital or (lambda t: {})
        self.capitals = []          # the tick of every capital read
        # the probe's raw reply (fk/game/lua/probe.lua), a function of the tick: a test sets it
        self.probe_of = lambda t: {}
        self.made_on = {}           # {surface: what is made there at a tick, None: not made yet}
        self.runs = []              # every tick run_to was asked for
        self.samples = []           # the tick of every sample
        self.speeds = []
        self.states = {}            # save state name -> tick
        self.loads = []
        self.saved = []
        other = self.replies.get("other")
        self.replies["other"] = lambda code: self._other(code, other)

    # -- the sample ---------------------------------------------------------------------------
    def _other(self, code, then):
        if PROBE_MARK in code:
            got = {"finished": {}, "arrived": {}, **dict(self.probe_of(self.now))}
            got["tick"] = self.now
            return json.dumps(got)
        if CAPITAL_MARK in code:
            t = self.now
            self.capitals.append(t)
            got = dict(self.capital_of(t))
            got["tick"] = t
            return json.dumps(got)
        if SAMPLE_MARK in code:
            t = self.now
            for name, made in self.made_on.items():     # another surface's sample (K34)
                if f'game.get_surface("{name}")' in code:
                    got = made(t)
                    return "no force or surface" if got is None else json.dumps(
                        {"tick": t, "made": got})
            self.samples.append(t)
            res = self.research_of(t)
            return json.dumps({"tick": t, "made": self.made(t) or [], "used": self.used(t) or [],
                               "stands": self.stands_of(t) or [],
                               "ghosts": self.ghosts_of(t) or [],
                               "robots": list(self.robots_of(t)),
                               "research": [res[0], res[1], list(res[2]) or {}],
                               "stock": self.stock_of(t) or [],
                               "alerts": self.alerts_of(t) or []})
        if then is None:
            return ""
        return then(code) if callable(then) else then

    def read_output(self, code, tag, what="read"):
        self.sent.append(code)
        self.reads.append(code)
        d = self.dump(self.now) if callable(self.dump) else self.dump
        d = copy.deepcopy(d)
        d["tick"] = self.now
        return d

    # -- time (K11) ---------------------------------------------------------------------------
    def wake(self):
        return 1000.0

    def run_to(self, tick, wait_s=None):
        tick = int(tick)
        if tick < self.now:
            raise AssertionError(f"run_to({tick}) is past: the game is at {self.now}")
        self.runs.append(tick)
        self.now = tick
        return tick

    def speed(self, factor):
        self.speeds.append(float(factor))
        return str(factor)

    # -- save states (K12) --------------------------------------------------------------------
    def save(self, name):
        self.states[name] = self.now
        self.saved.append((name, self.now))
        return self.now

    def load(self, name):
        if name not in self.states:
            raise KeyError(f"no save state {name}")
        self.loads.append(name)
        self.now = self.states[name]

    def saves(self):
        return tuple(sorted(self.states))
