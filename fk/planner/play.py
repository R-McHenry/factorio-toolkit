"""A play of a plan (K1-K4, K6, K7, K9).

The scheduler is pure: it is given looks (what the game read at a time) and says what to do. The
game is moved by ``fk.planner.game``; the live game is driven by the same actions as commands
(K17).

- An action acts as soon as it starts and is then done; a trigger is done the first time it
  acts, and with ``repeat`` goes on acting; ``when`` is done once its condition holds; ``at``
  once the game is at that time, at once if it is past it; ``at +TIME`` that long after it
  starts. Done means has acted: a paste is done when it is pasted, not when it is built (K3).
- A trigger in a ``[ ]`` block acts once the item before it is done and its own condition holds
  (K4).
- The game is looked at every 10 game seconds while a started statement waits on a condition,
  and at each ``at`` time; when nothing waits, time runs on without a look. At a look the
  started statements are read in the file's order until none more is done, so what a look does
  starts what waits on it in the same look; after an action the game is read again for the
  statements read after it (K7).
- The play ends at its ``end`` line's time; with none, at the first look that finds every
  statement done; a ``stop`` action and ``fk sim stop`` end it at once (K6).
- However it ends, each statement never done gets a line: a condition's last look, an ``at``
  whose time did not come, or the line a statement that never started waits on (K9).

``Play`` holds no game: ``look(now, read, act)`` is given ``read()`` (a ``conditions.Look``,
without ``done`` and ``built``: the play adds those) and ``act(action)`` (performs an action,
returns what it changed, as ``fk.game.write.Changed`` where it has ``pasted``). ``play()`` drives a
``PlannerGame`` with them.
"""
from __future__ import annotations

import dataclasses
import os
from dataclasses import dataclass, field

from ..geom.cells import area as _area
from ..report import Misuse
from . import conditions as C
from .plan import (Action, Block, Plan, Trigger, Wait, VIEW_WORDS, ON_WORDS, split_on,
                   parse as parse_plan)
from . import plan as _plan
from .record import ActionRow, IntervalRow, PlayRecord, ViewRow, INTERVAL_TICKS
from .capital import CAPITAL_TICKS

__all__ = ["LOOK_TICKS", "State", "Play", "play", "undone_lines", "hm", "perform"]

LOOK_TICKS = 600        # K7: every 10 game seconds, unless the play names another
#: a play saves a checkpoint after a look in which something was done, at most this often
CHECKPOINT_TICKS = 3600
#: the actions after which every piece stands, waits as a ghost or is ordered out as before, and
#: faces as it did
LEAVES_STANDING = frozenset(("carry", "request", "recipe", "research", "wire", "cut", "warn",
                             "read", "walk", "compare"))


def hm(tick) -> str:
    """Game time with its units: ``8h42m``, and the seconds when there are any."""
    s = int(tick) // 60
    return f"{s // 3600}h{s // 60 % 60:02d}m" + (f"{s % 60:02d}s" if s % 60 else "")


@dataclass(eq=False)
class State:
    """One statement's state in a play."""
    item: object
    place: tuple                    # its place in the blocks: the indices from the file's block
    kind: str = "action"            # seq | par | action | when | at | trigger
    parent: object = None
    children: list = field(default_factory=list)
    index: int = 0
    started: int | None = None      # tick
    done: int | None = None
    last_look: tuple = ()           # (tick, ((test, what the game read, held), ...)) (K9)
    waits_on: int | None = None     # the line of the item it waits on
    fired: int = 0                  # a trigger: times it acted
    next_at: int | None = None      # a repeating trigger: when it looks again
    pasted: object = None           # the (cell, name) pairs an action pasted
    ordered: object = None          # the (cell, name) pairs it ordered out (still standing then)
    upgrading: object = None        # the (cell, old name) pairs a paste marked for upgrade
    turned: object = None           # the (cell, name, direction) of each piece a paste turned
                                    # where it stood: ordered out and pasted again turned
    built: int | None = None        # when none of what it pasted was a ghost any more, none of
                                    # what it ordered out still stood, every upgrade it
                                    # marked was done (the old name gone from its cell), and
                                    # every piece it turned stood facing the paste's way
    intended: tuple = ()
    moved: tuple = ()               # of the intended, (cell it stands on, name, cell it was
                                    # pasted on) where the two differ
    holding: tuple = ()             # what kept it from being built at the last look (K9)

    @property
    def line(self) -> int:
        return getattr(self.item, "line", 0)

    @property
    def name(self):
        return getattr(self.item, "name", None)

    @property
    def text(self) -> str:
        return getattr(self.item, "text", "") or ""


def unbuilt(s, look: C.Look) -> tuple:
    """What keeps an action's paste from being built at this look (K16), sorted: ``("ghost",
    cell, name)`` for what it pasted that is still a ghost, ``("ordered out", cell, name)`` for
    what it ordered out that still stands, ``("upgrade", cell, name)`` for an upgrade it marked
    whose old name still stands, ``("turned", cell, name)`` for a piece it turned where it stood
    that does not stand facing the paste's way yet. Empty: built. A turned piece keeps its name
    and its cell, so it is read by its direction, not by its name leaving the cell (X10)."""
    turned = s.turned or frozenset()
    same = frozenset((c, n) for c, n, _d in turned)
    out = [("ghost",) + p for p in (s.pasted or frozenset()) & look.ghost_cells]
    out += [("ordered out",) + p for p in ((s.ordered or frozenset()) - same)
            & look.standing_cells]
    out += [("upgrade",) + p for p in (s.upgrading or frozenset()) & look.standing_cells]
    out += [("turned", c, n) for c, n, d in turned if (c, n, d) not in look.standing_facing
            and not (n == "pipe" and (c, n) in look.facing)]
    if s.intended:
        facing = look.facing
        waiting = {(c, n) for _, c, n in out}
        # a furnace pasted facing east has its ghost on one cell and stands on another
        pasted_on = {(c, n): tuple(p) + tuple(c[2:]) for c, n, p in s.moved}
        for c, n, d in s.intended:
            p = pasted_on.get((c, n), c)
            if (p, n) in waiting:
                continue
            if (c, n) not in facing:
                out.append(("missing" if (p, n) in s.pasted else "refused", p, n))
            elif d >= 0 and facing[c, n] != d:
                out.append(("direction", c, n))
    return tuple(sorted(out))


def holding_text(holding: tuple, most: int = 4) -> str:
    """The pieces that keep a paste from being built, as a line's words (K9)."""
    counts = {}
    for what, *_p in holding:
        counts[what] = counts.get(what, 0) + 1
    names = {"missing": ("missing",) * 2, "refused": ("not accepted",) * 2,
             "direction": ("wrong direction",) * 2, "ghost": ("ghost", "ghosts"),
             "ordered out": ("ordered out still standing",) * 2,
             "upgrade": ("upgrade not done", "upgrades not done"),
             "turned": ("turned piece not yet standing turned",
                        "turned pieces not yet standing turned")}
    head = ", ".join(f"{k} {names[w][k != 1]}" for w, k in counts.items())
    shown = ", ".join(f"{n} at {c[0]},{c[1]}{' on ' + str(c[2]) if len(c) > 2 else ''} ({w})"
                      for w, c, n in holding[:most])
    return f"{head}: {shown}" + (" ..." if len(holding) > most else "")


class Play:
    """The scheduler of one play."""

    def __init__(self, plan, start_tick: int, look: int = LOOK_TICKS):
        if isinstance(plan, str):
            plan = parse_plan(plan)
        self.plan = plan
        #: the game ticks between two looks while a started statement waits on a condition (K7)
        self.look_ticks = max(1, int(look))
        self.start_tick = int(start_tick)
        self.now = int(start_tick)
        self.end = None if plan.end is None else (
            self.start_tick + plan.end[1] if plan.end[0] == "at+" else plan.end[1])
        self.stopped = False
        self.stop_reason = ""
        self.names: dict = {}           # name -> State (K16)
        self._actions: list = []        # ActionRow, in the order they acted
        self._by_row: dict = {}         # id(State) -> index in _actions
        self._views: list = []
        self._made: dict = {}           # {surface or None: [(tick, {item: made})]} for flow
                                        # tests, last 60 s (K3)
        self.stood: dict = {}           # surface -> (tick, the pieces read, what there was of
                                        # them), since the last action that could change it
        self.root = self._build(plan.body, (), None, 0)

    # -- the tree ---------------------------------------------------------------------------

    def _build(self, item, place, parent, index):
        if isinstance(item, Block):
            s = State(item, place, item.kind, parent, [], index)
            s.children = [self._build(x, place + (k,), s, k) for k, x in enumerate(item.items)]
            return s
        kind = ("action" if isinstance(item, Action) else "trigger" if isinstance(item, Trigger)
                else "when" if item.kind == "when" else "at")
        s = State(item, place, kind, parent, [], index)
        if isinstance(item, (Action, Trigger)) and item.name:
            self.names[item.name] = s
        return s

    def walk(self, s=None):
        """Every state, in the file's order (a trigger's item right after it)."""
        s = s or self.root
        yield s
        for c in list(s.children):
            yield from self.walk(c)

    def states(self) -> list:
        return list(self.walk())

    def _complete(self, s) -> bool:
        if s.kind == "seq":
            return not s.children or self._complete(s.children[-1])
        if s.kind == "par":
            return all(self._complete(c) for c in s.children)
        return s.done is not None

    def _started(self, s) -> bool:
        p = s.parent
        if p is None:
            return True
        if not self._started(p):
            return False
        if p.kind == "seq":
            return s.index == 0 or self._complete(p.children[s.index - 1])
        return True

    def _first_undone(self, s):
        if s.kind not in ("seq", "par"):
            return s
        for c in s.children:
            if not self._complete(c):
                return self._first_undone(c)
        return None

    def _waits_for(self, s):
        """The first statement the one that has not started waits for."""
        node = s
        while node.parent is not None:
            p = node.parent
            if p.kind == "seq" and node.index > 0 and not self._complete(p.children[node.index - 1]):
                return self._first_undone(p.children[node.index - 1])
            node = p
        return None

    def _leaves(self):
        return [s for s in self.walk() if s.kind not in ("seq", "par")]

    def _repeats(self, s) -> bool:
        return s.kind == "trigger" and bool(s.item.repeat)

    # -- time -------------------------------------------------------------------------------

    def _at_target(self, s):
        item = s.item
        if item.kind == "at":
            return item.ticks
        base = s.started if s.started is not None else self.now
        return base + item.ticks

    def next_look(self, now: int) -> int | None:
        """The tick of the next look: the play's time between looks on (10 game seconds
        unless it named another) while something waits on a condition, the next ``at`` time,
        the end; None when time may run on to the end (K7)."""
        # TEST: K7 tests/test_runner_pass_table.py a play that looks every game second acts
        #       within a second of what it waits for
        if self.stopped:
            return None
        times = []
        for s in self._leaves():
            if not self._started(s):
                continue
            if s.kind == "at" and s.done is None:
                times.append(self._at_target(s))
            elif s.kind in ("when", "trigger"):
                if s.kind == "when" and s.done is not None:
                    continue
                if s.kind == "trigger":
                    if s.done is not None and not self._repeats(s):
                        continue
                    if s.next_at is not None and s.next_at > now:
                        times.append(s.next_at)
                        continue
                times.append(now + self.look_ticks)
            elif s.kind == "action" and s.done is None:
                times.append(now + 1)               # a started action not yet acted: look now
        if self.end is not None:
            times.append(self.end)
        times = [t for t in times if t > now]
        return min(times) if times else None

    def ended(self, now: int) -> bool:
        if self.stopped:
            return True
        if self.end is not None:
            return now >= self.end
        return all(s.done is not None for s in self._leaves())

    def stop(self, reason: str = ""):
        """End the play at once (``fk sim stop``)."""
        self.stopped = True
        self.stop_reason = reason

    # -- a look -----------------------------------------------------------------------------

    def _enrich(self, look: C.Look, now: int) -> C.Look:
        """The look with the play's own: which named actions are done and which are built."""
        for s in self.walk():
            if s.kind == "action" and s.done is not None and s.built is None \
                    and s.pasted is not None:
                s.holding = unbuilt(s, look)
                if s.holding:
                    continue
                s.built = now
                k = self._by_row.get(id(s))
                if k is not None:
                    self._actions[k] = dataclasses.replace(self._actions[k], built=now)
        earlier = self._history(look, now)
        done = frozenset(n for n, s in self.names.items() if s.done is not None)
        built = frozenset(n for n, s in self.names.items()
                          if s.kind == "action" and s.built is not None)
        surfaces = {name: dataclasses.replace(there, tick=now,
                                              earlier=self._history(there, now, name))
                    for name, there in look.surfaces.items()}
        return dataclasses.replace(look, tick=now, done=done, built=built, earlier=earlier,
                                   surfaces=surfaces)

    def _flow_items(self, on=None) -> frozenset:
        """The items the plan's flow conditions name on surface ``on`` (None: the play's)."""
        out = set()
        for s in self._leaves():
            cond = getattr(s.item, "cond", None)
            if cond is not None:
                out.update(t.subject.partition(" ")[2] for t in C.tests_of(cond)
                           if t.subject.startswith("flow ") and t.on == on)
        return frozenset(out)

    def _history(self, look: C.Look, now: int, on=None) -> tuple:
        """The earlier looks' made counts a flow reads; this look is kept for the next ones. Kept:
        every look in the last 60 s and the latest one before that. Each surface has its own."""
        items = self._flow_items(on)
        if not items:
            return ()
        earlier = tuple(e for e in self._made.get(on, ()) if e[0] < now)
        made = list(earlier) + [(now, {i: look.made.get(i, 0) for i in items})]
        cut = now - C.FLOW_TICKS
        old = [e for e in made if e[0] <= cut]
        if len(old) > 1:
            last = max(old, key=lambda e: e[0])
            made = [e for e in made if e[0] > cut or e is last]
        self._made[on] = made
        return earlier

    def pending_built(self) -> frozenset:
        """The (cell, name) pairs of what actions pasted that is not known to be built yet: a
        driver reads these cells for ghosts."""
        out = set()
        for s in self.walk():
            if s.kind == "action" and s.done is not None and s.built is None:
                out.update((c, n) for c, n, _ in s.intended)
                out |= (s.pasted or frozenset()) | (s.ordered or frozenset()) | (
                    s.upgrading or frozenset()) | frozenset(
                    (c, n) for c, n, _d in (s.turned or frozenset()))
        return frozenset(out)

    def look(self, now: int, read, act) -> bool:
        """One look (K7). ``read()`` reads the game; ``act(action)`` performs an action and
        returns what it changed. Returns True when the play has ended (K6)."""
        self.now = now
        cache = {"look": None}

        def fresh():
            if cache["look"] is None:
                cache["look"] = self._enrich(read(), now)
            return cache["look"]
        changed = True
        while changed and not self.stopped:
            changed = False
            for s in self.states():
                if s.kind in ("seq", "par") or self.stopped:
                    continue
                if s.done is not None and not self._repeats(s):
                    continue
                if not self._started(s):
                    continue
                if s.kind == "trigger" and s.next_at is not None and now < s.next_at:
                    continue
                if s.started is None:
                    s.started = now
                if s.kind == "at":
                    if now >= self._at_target(s):
                        s.done = now
                        changed = True
                    continue
                if s.kind in ("when", "trigger"):
                    ok, tests = C.holds(s.item.cond, fresh())
                    s.last_look = (now, tests)
                    if not ok:
                        continue
                    s.done = now if s.done is None else s.done
                    changed = True
                    if s.kind == "trigger":
                        s.fired += 1
                        if s.item.repeat:
                            s.next_at = now + s.item.repeat
                        body = self._build(s.item.do, s.place + (0,), s, 0)
                        s.children = [body]
                        for t in self.walk(body):
                            if t.name and t.kind != "seq":
                                self.names[t.name] = t
                    continue
                self._act(s, now, act)
                changed = True
                cache["look"] = None            # what it did is there for what is read after it
        # a paste's build state is noticed at every look while it is pending
        if not self.stopped and any(s.kind == "action" and s.done is not None and s.built is None
                                    for s in self.walk()):
            fresh()
        return self.ended(now)

    def _act(self, s, now, act):
        a = s.item
        res = act(a)
        s.done = now
        if a.word in VIEW_WORDS:
            self._views.append(ViewRow(now, a.line, a.text, res))
        else:
            pasted = getattr(res, "pasted", None)
            s.pasted = frozenset((tuple(c), n) for c, n, *_k in pasted) if pasted else frozenset()
            ordered = getattr(res, "ordered", None)
            s.ordered = frozenset((tuple(c), n) for c, n in ordered) if ordered else frozenset()
            # a paste over an entity of the same group (assembling-machine-2 over -1) only marks
            # it for upgrade: built waits until the old name is gone from the cell (K16, X10)
            upgrading = getattr(res, "upgrading", None)
            s.upgrading = frozenset((tuple(c), n) for c, n, *_t in upgrading) if upgrading \
                else frozenset()
            # a paste that turned a piece where it stood: built once it stands turned (X10)
            turned = getattr(res, "turned", None)
            s.turned = frozenset((tuple(c), n, int(d)) for c, n, _f, d in turned) if turned \
                else frozenset()
            # what an action pasted on another surface is read there (K26)
            s.intended, s.moved = getattr(res, "intended", ()), getattr(res, "moved", ())
            surface = split_on(a.word, a.args)[1]
            if surface:
                s.intended = tuple(sorted(_tag(s.intended, surface)))
                s.moved = tuple(sorted(_tag(s.moved, surface)))
                s.pasted, s.ordered = _tag(s.pasted, surface), _tag(s.ordered, surface)
                s.upgrading, s.turned = _tag(s.upgrading, surface), _tag(s.turned, surface)
            row = ActionRow(a.name, a.line, a.text, s.started if s.started is not None else now,
                            now, res)
            self._by_row[id(s)] = len(self._actions)
            self._actions.append(row)
        if a.word == "stop":
            self.stopped = True
            self.stop_reason = " ".join(a.args).strip('"')

    # -- what a play holds ----------------------------------------------------------------------

    @property
    def actions(self) -> tuple:
        return tuple(self._actions)

    @property
    def views(self) -> tuple:
        return tuple(self._views)

    def snapshot(self) -> list:
        """The states as plain data, for a checkpoint (K8)."""
        out = []
        for s in self.walk():
            if s.kind in ("seq", "par"):
                continue
            out.append({"place": list(s.place), "started": s.started, "done": s.done,
                        "fired": s.fired, "next_at": s.next_at, "built": s.built,
                        "intended": [[list(c), n, d] for c, n, d in s.intended],
                        "moved": [[list(c), n, list(p)] for c, n, p in s.moved],
                        "pasted": None if s.pasted is None else sorted(
                            [list(c), n] for c, n in s.pasted),
                        "ordered": None if s.ordered is None else sorted(
                            [list(c), n] for c, n in s.ordered),
                        "upgrading": None if s.upgrading is None else sorted(
                            [list(c), n] for c, n in s.upgrading),
                        "turned": None if s.turned is None else sorted(
                            [list(c), n, d] for c, n, d in s.turned)})
        if out and any(self._made.values()):      # the made counts a flow reads ride on the first entry (K8)
            out[0]["made"] = [[t, m] for t, m in self._made.get(None, ())]
            on = {k: [[t, m] for t, m in v] for k, v in self._made.items() if k is not None}
            if on:
                out[0]["made_on"] = on
        return out

    def restore(self, snap, actions=(), views=()):
        """The states of a checkpoint put back (the plan must still hold the places)."""
        by = {s.place: s for s in self.walk()}
        for e in sorted(snap, key=lambda e: len(e["place"])):
            s = by.get(tuple(e["place"]))
            if s is None:
                continue
            s.started, s.done, s.fired = e["started"], e["done"], e.get("fired", 0)
            s.next_at, s.built = e.get("next_at"), e.get("built")
            s.intended = tuple((tuple(c), n, d) for c, n, d in e.get("intended", ()))
            s.moved = tuple((tuple(c), n, tuple(p)) for c, n, p in e.get("moved", ()))
            pd = e.get("pasted")
            s.pasted = None if pd is None else frozenset((tuple(c), n) for c, n in pd)
            od = e.get("ordered")
            s.ordered = None if od is None else frozenset((tuple(c), n) for c, n in od)
            up = e.get("upgrading")
            s.upgrading = None if up is None else frozenset((tuple(c), n) for c, n in up)
            tu = e.get("turned")
            s.turned = None if tu is None else frozenset((tuple(c), n, int(d)) for c, n, d in tu)
            if s.kind == "trigger" and s.fired and not s.children:
                body = self._build(s.item.do, s.place + (0,), s, 0)
                s.children = [body]
                for t in self.walk(body):
                    by[t.place] = t
                    if t.name:
                        self.names[t.name] = t
        home = [(int(t), dict(m)) for e in snap for t, m in e.get("made", ())]
        self._made = {None: home} if home else {}
        for e in snap:
            for k, v in (e.get("made_on") or {}).items():
                self._made[k] = [(int(t), dict(m)) for t, m in v]
        self._actions = list(actions)
        self._views = list(views)
        self._by_row = {}
        for k, row in enumerate(self._actions):
            for s in self.walk():
                if s.kind == "action" and s.done is not None and s.line == row.line \
                        and s.done == row.done:
                    self._by_row[id(s)] = k
                    break


def undone_lines(play_: Play) -> tuple:
    """A line for each statement never done (K9)."""
    out = []
    for s in play_._leaves():
        if s.done is not None:
            continue
        head = (f"sim: on {s.name} never fired; " if s.kind == "trigger"
                else f"sim: line {s.line} never done: {s.text}; ")
        if not play_._started(s):
            w = play_._waits_for(s)
            out.append(head + "it never started" + (f": it waits on line {w.line}" if w else ""))
        elif s.kind == "at":
            out.append(head + f"its time {hm(play_._at_target(s))} did not come by the end")
        elif not s.last_look:
            out.append(head + ("it never acted" if s.kind == "action" else
                               "its condition was never read: " + C.cond_text(s.item.cond)))
        else:
            tick, tests = s.last_look
            def shown(t, v):
                if t.startswith("flow "):       # the measured rate (K9)
                    return f"{t}: {v:.1f}/s" if v == v else f"{t}: no earlier look"
                return f"{t} ({v:g})"
            failed = [shown(t, v) for t, v, ok in tests if not ok]
            held = [shown(t, v) for t, v, ok in tests if ok]
            # a built wait says what of the paste was not built: a piece nothing builds (a ghost
            # with no robot or item, a turned piece turned again) is named, not left silent (K9)
            why = []
            for t, _v, ok in tests:
                if ok or not t.startswith("built "):
                    continue
                p = play_.names.get(t.partition(" ")[2])
                if p is not None and p.built is None and p.holding:
                    why.append(f"{p.name} not built: {holding_text(p.holding)}")
            out.append(head + f"at {hm(tick)} it waited on: {', '.join(failed)}"
                       + (f"; held: {', '.join(held)}" if held else "")
                       + "".join(f"; {w}" for w in why))
    return tuple(out)


# -- performing an action on a game ---------------------------------------------------------------
#: where ``game --file NAME`` finds a Lua file the plan's folder does not hold: the library's
LIBRARY_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "library")


def lua_file(base_dir: str, name: str) -> str:
    """The file ``game --file NAME`` runs (X14): ``NAME`` read from the plan's folder
    ``base_dir`` (or as given, when absolute); where that holds none, the library's Lua file of
    that name (``fk/library/spider.lua``, ``fk/library/kit/kickoff.lua``)."""
    p = name if os.path.isabs(name) else os.path.join(base_dir, name)
    if os.path.exists(p) or os.path.isabs(name):
        return p
    lib = os.path.join(LIBRARY_DIR, name)
    return lib if os.path.exists(lib) else p


def _lua_file(path, name):
    return lua_file(os.path.dirname(path("x")), name)


def lua_args(words) -> str:
    """The Lua line that hands a ``game --file NAME WORD ...`` call its words (X14): ``ARGS``,
    a table with ``words`` (the words without ``=``, in order) and ``kv`` (``KEY=VALUE`` words,
    the values as text)."""
    import json
    from ..game.link import q
    pos, kv = [], {}
    for w in words:
        k, eq, v = str(w).partition("=")
        if eq and k:
            kv[k] = v
        else:
            pos.append(str(w))
    return "local ARGS = helpers.json_to_table(" + q(json.dumps({"words": pos, "kv": kv})) + ")"


def on_surface(game, surface):
    """``game`` with its writes and reads on ``surface`` instead (K26): the same game, the same
    force, the same record and log."""
    if not surface or surface == game.surface:
        return game
    import copy
    g = copy.copy(game)
    g.surface = surface
    return g


def _tag(cells, surface):
    """Cells of another surface than the game's carry it as a third part, so a look reads them
    there (K16, K26)."""
    if not surface:
        return cells
    return frozenset((tuple(c[0][:2]) + (surface,),) + tuple(c[1:]) for c in cells)


def _cell(word):
    x, _, y = word.lstrip("@").partition(",")
    return int(x), int(y)


def perform(game, a: Action, *, base_dir: str = ".", echo=None):
    """One action on a game, by the words it is written with (K17): the write calls of
    ``fk.game.write.ACTIONS``, ``save``, ``speed``, ``warn``, ``stop`` and the views ``read``,
    ``walk``, ``compare`` (K21). Returns what the call returns. Words that do not fit the
    action (K29, K30) and a name the game does not have (K31) are a ``Misuse``, before the game
    is touched."""
    from ..game import read as gread, write as gwrite
    w, args = a.word, list(a.args)
    bad = _plan.misfit(w, args)
    if bad:
        raise Misuse(bad[0], advice=f"write: {bad[1]}")
    unknown = _plan.unknown_names(w, args)
    if unknown:
        raise Misuse(_plan.no_such(w, args, unknown[0]))
    args, surface = split_on(w, args)
    game = on_surface(game, surface)

    def path(p):
        return p if os.path.isabs(p) else os.path.join(base_dir, p)

    def at(k=1, default=(0, 0)):
        return _cell(args[k]) if len(args) > k and args[k].startswith("@") else default
    if w == "paste" and _plan.pastes_entity(args):
        # paste NAME @X,Y [DIR] [force]: one entity (X12); `force` as for a layout's paste
        pa = [v for v in args if v not in ("force", "--force")]
        return gwrite.paste_entity(game, pa[0], _cell(pa[1]),
                                   _plan.dir_of(pa[2]) if len(pa) > 2 else 0,      # K30
                                   forced=len(pa) < len(args))
    if w == "paste":
        from ..layout import load
        x, y = at()
        # `ghosts` after the cell: robots construct it (X10); without it the planner builds at
        # once. `force` (`--force` as a command): a forced paste, the game asked for the ground
        # (X10)
        layout = load(path(args[0]))
        result = gwrite.paste(game, layout, (x, y, 0), name=a.name or "",
                              ghosts=True if "ghosts" in args[1:] else None,
                              forced=bool({"force", "--force"} & set(args[1:])))
        if "strict" in args[1:]:
            from ..game import inspection
            result = dataclasses.replace(result, intended=inspection.intention(layout, at=(x, y, 0)),
                                         moved=inspection.moved(layout, at=(x, y, 0)))
        return result
    if w == "remove":
        if args[0] == "--dropped":
            # what the record has pasted that this layout (pasted at @X,Y) no longer holds (X11):
            # the pieces of an earlier stage the new one leaves out
            from ..layout import load
            x, y = at(2)
            lay = load(path(args[1]))
            # `--of PREFIX`: only what pastes named PREFIX... pasted (one track of a plan)
            of = args[args.index("--of") + 1] if "--of" in args else None
            return gwrite.remove(game, dropped_from=lay,
                                 at=(x, y, 0), of=of)
        return gwrite.remove(game, area=_area(args[0]))
    if w == "decon":
        if args[0] == "--dropped":
            # the robot way of `remove --dropped`: what the record has pasted that this layout no
            # longer holds is ordered out, and robots take it to storage (X11)
            from ..layout import load
            x, y = at(2)
            lay = load(path(args[1]))
            of = args[args.index("--of") + 1] if "--of" in args else None
            return gwrite.decon(game, dropped_from=lay,
                                at=(x, y, 0), of=of)
        return gwrite.decon(game, area=_area(args[0]))
    if w == "game":
        if args[0] == "--file":
            with open(_lua_file(path, args[1]), encoding="utf-8") as f:
                text = f.read()
            # the words after the file reach it as ARGS; a file with none is sent as written
            return gwrite.lua(game, lua_args(args[2:]) + "\n" + text if args[2:] else text)
        return gwrite.lua(game, " ".join(args))
    if w == "turn":
        return gwrite.turn(game, _cell(args[0]), args[1], _plan.dir_of(args[2]))    # K30
    if w == "recipe":
        return gwrite.set_recipe(game, _cell(args[0]), args[1], args[2])
    if w == "request":
        return gwrite.set_request(game, _cell(args[0]), args[1],
                                  tuple((k, int(v)) for k, _, v in (x.partition("=")
                                                                    for x in args[2:])))
    if w in ("wire", "cut"):
        # wire @X,Y NAME @X,Y NAME COLOUR: an end is a cell and the entity on it, with its
        # connector after a dot where it has several (decider-combinator.out)
        fn = gwrite.add_wire if w == "wire" else gwrite.cut_wire

        def end(cell, name):
            n, _dot, conn = name.partition(".")
            return (_cell(cell), n, conn) if conn else (_cell(cell), n)
        return fn(game, end(args[0], args[1]), end(args[2], args[3]), args[4])
    if w == "upgrade":
        return gwrite.upgrade(game, _cell(args[0]), args[1], args[2])
    if w == "research":
        return gwrite.research(game, tuple(args))
    if w == "carry":
        # carry ITEM COUNT in|out @X,Y [--name ENTITY] [--inventory NAME] [--slot N] (X18)
        def opt(flag):
            return args[args.index(flag) + 1] if flag in args[:-1] else None
        slot = opt("--slot")
        return gwrite.carry(game, _cell(args[3]), args[0], int(args[1]), args[2],
                            name=opt("--name"), inventory=opt("--inventory"),
                            slot=int(slot) if slot is not None else None)
    if w == "save":
        game.save(args[0])
        return None
    if w == "speed":
        game.speed(float(args[0]))
        return None
    if w == "warn":
        text = " ".join(args).strip('"')
        if echo:
            echo(f"warning: {text}")
        return text
    if w == "stop":
        return " ".join(args).strip('"')
    # a view's area is an optional word (X2): without it a read and a walk take everything the
    # force has on the surface, a comparison the layout's own box where it is pasted
    if w == "read":
        return gread.read(game, _area(args[0]) if args else None)
    if w == "walk":
        from ..game import views
        return views.walk(gread.read(game, _area(args[1]) if len(args) > 1 else None,
                                     **gread.FOR_VIEW), args[0])
    if w == "compare":
        from ..game import compare as gcompare
        from ..game import record as grecord
        from ..layout import load
        rest = list(args[1:])
        x, y = _cell(rest.pop(0)) if rest and rest[0].startswith("@") else (0, 0)
        lay = load(path(args[0]))
        if rest:
            area = _area(rest[0])
        else:
            from ..facts.catalog import Catalog
            box = lay.box(Catalog.shared())
            if box is None:
                raise Misuse(f"{args[0]} has no entities to compare")
            area = (box[0] + x, box[1] + y, box[2] + x, box[3] + y)
        return gcompare.compare(gread.read(game, area, **gread.for_compare(lay)), lay,
                                at=(x, y, 0), record=grecord.load(game.folder).on(game.surface))
    raise ValueError(f"{w}: not an action word")


def _look_of(game, play_: Play, row) -> C.Look:
    """A ``Look`` from the game's figures (``glance.of``, or a sample) and, for what actions pasted
    and is not built yet, what there is of it at its cells (K16). A figure is read when a
    condition asks for it."""
    from . import glance
    ghosts, standing, facing = frozenset(), frozenset(), frozenset()
    by_surface = {}
    for c, n in play_.pending_built():
        by_surface.setdefault(c[2] if len(c) > 2 else None, set()).add((tuple(c[:2]), n))
    for surface, wanted in by_surface.items():
        had = play_.stood.get(surface)
        if had is None or had[0] != row.tick or not wanted <= had[1]:
            had = play_.stood[surface] = (row.tick, wanted,
                                          glance.pieces(on_surface(game, surface), wanted))
        got = had[2]
        if surface:
            got = [_tag(part, surface) for part in got]
        ghosts, standing, facing = ghosts | got[0], standing | got[1], facing | got[2]
    research = row.research
    done_techs = frozenset(research[2]) if research and len(research) > 2 else frozenset()
    # what the plan's conditions ask of single places: a machine's finished crafts at a cell,
    # a named spidertron having arrived (K34); read only where a condition names one
    from . import record as rec
    conds = [c for c in (getattr(s.item, "cond", None) for s in play_._leaves()
                         if s.kind == "trigger" or s.done is None) if c is not None]

    def probed(on):
        cells, spiders = set(), set()
        for cond in conds:
            asked = C.asks_of(cond, on)
            cells.update(asked[0])
            spiders.update(asked[1])
        return rec.probe(on_surface(game, on), cells, spiders) if cells or spiders else ({}, {})
    finished, arrived = probed(None)
    # the surfaces the conditions name: a sample of each, where it is made
    surfaces = {}
    for on in dict.fromkeys(x for cond in conds for x in C.surfaces_of(cond)):
        there = rec.sample_on(on_surface(game, on))
        if there is not None:
            surfaces[on] = C.Look(
                tick=there.tick, made=there.made, used=there.used, stands=there.stands,
                ghosts=there.ghosts, stock=there.stock, alerts=there.alerts or {},
                owed=there.owed, robots={"construction": tuple(there.robots or (0, 0)),
                                         "logistic": tuple(there.logistic or (0, 0))},
                finished=probed(on)[0])
    later = glance.Later
    return C.Look(tick=row.tick, made=later(lambda: row.made), used=later(lambda: row.used),
                  stands=row.stands, ghosts=later(lambda: row.ghosts), researched=done_techs,
                  ghost_cells=ghosts, standing_cells=standing, standing_facing=facing,
                  stock=later(lambda: row.stock), alerts=row.alerts or {},
                  owed=later(lambda: getattr(row, "owed", None)),
                  robots=later(lambda: {
                      "construction": tuple(row.robots or (0, 0)),
                      "logistic": tuple(getattr(row, "logistic", None) or (0, 0))}),
                  finished=finished, arrived=arrived, surfaces=surfaces)


def play(plan, game, *, record=None, resume: bool = True, echo=None, base_dir: str = ".",
         folder: str | None = None, interval: int = INTERVAL_TICKS,
         capital: int = CAPITAL_TICKS, look: int = LOOK_TICKS, stop=None,
         robot_ticks: int = 0, on_robots=None):
    """Play a plan on the planner. Returns the play's ``fk.planner.record.PlayRecord``.
    ``plan`` is a ``Plan`` or its text; ``record`` a path the record is saved to; ``echo(line)``
    gets each line as it is made; ``base_dir`` is where the plan's file names are read from;
    ``interval`` is the record's fixed interval of game time in ticks (K19; default one game
    minute, 3600); ``capital`` the interval of its capital reads in ticks (K19,
    ``fk.planner.capital``: one as the play starts, one at each multiple, one as it ends;
    default 3600, 60 game seconds; 0: none); ``look`` the time between two looks in ticks while
    a started statement waits on a condition (K7; default 600, 10 game seconds; 1 at least): a
    condition that comes true between two looks is acted on at the later one.

    Before each run of time the rows made so far are added to the record's file (K37) and
    ``stop(tick)``, where one is given, is asked: an answer that is true (the words of who asks,
    as ``fk sim stop``) ends the play there (K6).

    A play that stops on a failure (an action the game refuses outright, a game that does not
    answer) raises what failed, after saving the record with the reason in ``stopped``."""
    if not isinstance(robot_ticks, int) or robot_ticks < 0 or (robot_ticks and not callable(on_robots)):
        raise Misuse("play: robot_ticks is zero or a positive tick interval with on_robots callback")
    interval = int(interval)
    if interval < 1:
        raise Misuse(f"play: the record's interval is a whole number of ticks, at least 1, got "
                     f"{interval}")
    look = int(look)
    if look < 1:
        raise Misuse(f"play: the time between looks is a whole number of ticks, at least 1, got "
                     f"{look}")
    capital = int(capital)
    if capital < 0:
        raise Misuse(f"play: the capital interval is a whole number of ticks, 0 for none, got "
                     f"{capital}")
    from . import capital as cap
    from . import checkpoints
    from . import glance
    from . import record as rec
    from ..game import memory
    if isinstance(plan, str):
        plan = parse_plan(plan)
    _plan.check_names(plan)                     # K31: before anything runs
    folder = folder or game.folder
    say = echo or (lambda _l: None)
    resumed = None
    if plan.start and resume:
        resumed = checkpoints.resume_point(plan, folder, base_dir=base_dir)
    if plan.start:
        gone, size = checkpoints.clear_old(folder, resumed.save if resumed else plan.start)  # K38
        if gone:
            say(f"play: cleared {gone} checkpoints not used for "
                f"{checkpoints.hours(checkpoints.lifetime())} ({size / 1e9:.2f} GB); one that "
                "`fk sim checkpoints PLAN --keep TIME` names stays for "
                f"{checkpoints.hours(checkpoints.LONGEST)}")
    game.wake()                                 # K11: fast from its first reads
    if resumed is not None:
        game.load(resumed.save)
        say(f"play: resumed from checkpoint {resumed.save} at tick {resumed.tick}")
    elif plan.start:
        game.load(plan.start)
    rows = checkpoints.Rows(folder, resumed)
    now = game.tick()
    start = resumed.start_tick if resumed else now
    p = Play(plan, start, look)
    intervals: list = []
    capitals: list = []
    if resumed:
        p.restore(resumed.snapshot, resumed.record.actions, resumed.record.views)
        intervals = list(resumed.record.intervals)
        capitals = list(getattr(resumed.record, "capital", ()) or ())
    if p.end is not None and p.end < now:
        raise ValueError(f"the end line's tick {p.end} ({hm(p.end)}) is past: the game is at "
                         f"tick {now} ({hm(now)})")
    say(f"play: from tick {now}" + (f", ending at tick {p.end} ({hm(p.end)})" if p.end is not None
                                    else ", ending once every statement is done"))
    last_sample = intervals[-1].tick if intervals else None
    last_cp = [now]
    ended = False
    acting = [None]             # the action being performed, for a failure's reason (K27)
    failed = ""

    by_lua = [False]            # whether the play has said that it reads through Lua (X23)

    def say_how():
        """Once, where a game that runs here is not read from its memory: why (X23)."""
        why = memory.why_not(game)
        if why and not by_lua[0]:
            by_lua[0] = True
            say(f"play: this game is read through Lua, not from its memory: {why}")

    def sample_now():
        nonlocal last_sample
        row = rec.sample(game)
        # the memory's figures are held against the game's own at every row (X23)
        wrong = glance.differs(game, row)
        if wrong:
            memory.drop(game.pid, f"at tick {row.tick} {wrong}")
        say_how()
        # one row each game minute: the first sample past each boundary (K19)
        if last_sample is None or row.tick // interval > last_sample // interval \
                or not intervals:
            intervals.append(row)
            last_sample = row.tick
        return row

    cap_state = [None]          # the read before: its tick and each crafter's products_finished
    cap_last = [capitals[-1]["tick"] if capitals else None]

    def capital_now(t, force_row=False):
        """A capital read when ``t`` is past the capital interval's last boundary read (or the
        play starts or ends). Only reads; a read that fails is said and skipped."""
        if not capital:
            return
        last = cap_last[0]
        due = cap_state[0] is None or last is None or t // capital > last // capital \
            or (force_row and t > last)
        if not due:
            return
        try:
            row, cap_state[0] = cap.read(game, cap_state[0])
        except Exception as exc:                # noqa: BLE001: the record goes on without it
            say(f"play: capital read at tick {t} failed: {exc}")
            return
        if last is None or row["tick"] > last:
            capitals.append(row)
            cap_last[0] = row["tick"]

    def so_far():
        return PlayRecord(p.actions, tuple(intervals), p.views, (), None, tuple(capitals))

    kept = [None]               # what the record's file holds of the play so far (K37)

    def turn():
        """Before a run of time: the rows so far go to the record's file (K37), and a stop that
        is asked for is taken (K6). True: the play ends here."""
        if record:
            try:
                kept[0] = rec.keep(so_far(), record, kept[0])
            except OSError:             # the file is held: these rows go with the next turn's
                pass
        why = stop(now) if stop is not None else None
        if why:
            p.stop(str(why))
            say(f"play: stopped at tick {now} ({hm(now)}) by {why}")
        return bool(why)

    def look_at(t):
        # a row is due: the look reads the row's own sample. Else what its conditions ask
        due = last_sample is None or t // interval > last_sample // interval
        cur = [sample_now() if due else None]

        def read():
            if cur[0] is None:
                cur[0] = glance.of(game)
            try:
                return _look_of(game, p, cur[0])
            finally:
                say_how()

        def act(a):
            acting[0] = a
            res = perform(game, a, base_dir=base_dir, echo=say)
            acting[0] = None
            cur[0] = None               # what it did is there for what is read after it
            if a.word not in LEAVES_STANDING:
                p.stood.clear()
            say(f"[{a.line:>3}] {hm(t):>9} tick {t:>8}  {a.text}")
            return res
        n = len(p.actions) + len(p.views)
        done = p.look(t, read, act)
        return done, len(p.actions) + len(p.views) > n

    last_robot = None

    def observe(t):
        nonlocal last_robot
        if robot_ticks and last_robot != t:
            from ..game.swarm import sample
            on_robots(sample(game))
            last_robot = t

    try:
        observe(now)
        sample_now()
        capital_now(now)
        ended, acted = look_at(now)
        while not ended and not turn():
            nxt = p.next_look(now)
            tick_sample = ((now // interval) + 1) * interval
            tick_capital = ((now // capital) + 1) * capital if capital else None
            stops = [t for t in (nxt, tick_sample, tick_capital, p.end) if t is not None]
            target = min(stops)
            # Extra observations cannot move a condition look, record boundary or checkpoint.
            while robot_ticks and last_robot + robot_ticks < target:
                game.run_to(last_robot + robot_ticks)
                now = game.tick()
                observe(now)
                if stop is not None and (reason := stop(now)):
                    p.stop(str(reason))
                    say(f"play: stopped at tick {now} ({hm(now)}) by {reason}")
                    break
            if p.stopped:
                break
            game.run_to(target)
            now = game.tick()
            if robot_ticks and now >= last_robot + robot_ticks:
                observe(now)
            capital_now(now)
            if nxt is not None and now >= nxt or (p.end is not None and now >= p.end):
                ended, acted = look_at(now)
                if acted and plan.start and now - last_cp[0] >= CHECKPOINT_TICKS:
                    checkpoints.save(game, plan, p.states(), now, folder, snapshot=p.snapshot(),
                                     record=so_far(), start_tick=start, base_dir=base_dir,
                                     rows=rows)
                    last_cp[0] = now
            else:
                sample_now()
        observe(now)
        last = rec.sample(game)             # the game as the play ends is always a row (K19)
        if last_sample is None or last.tick > last_sample:
            intervals.append(last)
            last_sample = last.tick
        capital_now(now, force_row=True)    # the game as the play ends is a capital read too
        if plan.start:
            checkpoints.save(game, plan, p.states(), now, folder, snapshot=p.snapshot(),
                             record=so_far(), start_tick=start, base_dir=base_dir, rows=rows)
    except Exception as exc:
        a = acting[0]
        failed = (f"line {a.line} `{a.text}`: " if a is not None else "") + \
            (f"{type(exc).__name__}: {exc}" if isinstance(exc, KeyError) or not str(exc)
             else str(exc))
        raise
    finally:
        final = dataclasses.replace(so_far(), undone=undone_lines(p), ended=now, stopped=failed)
        if failed:
            say(f"sim: the play stopped at {hm(now)}: {failed}")
        for line in final.undone:
            say(line)
        if record:
            rec.save(final, record)
    return final


# TEST: K3 done means has acted; K4 a trigger in [ ] waits for the item before it
# TEST: K6 the three ways a play ends
# TEST: K7 a look's action starts what waits on it in the same look
# TEST: K9 each statement never done gets its line
