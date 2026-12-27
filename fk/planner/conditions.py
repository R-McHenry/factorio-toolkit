"""Conditions of a plan (K3, K7, K9, K16, K20, K34).

A condition is tests joined by ``and`` / ``or`` with parentheses (``and`` binds tighter). A test
reads a ``Look``: an item's count made, used or held, what stands or is a ghost, research done,
the game's time, a named action being done, or what a named action pasted being built (K16).
Each test keeps what the game read at its last look, for the line a statement never done gets
(K9).

    made ITEM [OP N]      what the force has made of ITEM (N defaults to >= 1)
    flow ITEM OP RATE     how fast it is making ITEM: what it made over the last full game
                          minute (3600 ticks), per second, RATE as ``45/s``, ``2700/min``,
                          ``162000/h`` (a bare number is per second). With under a minute of
                          looks it is unknown and holds under no comparison. Where no look
                          stands exactly a minute back, the looks either side of that tick
                          bound what was made in the minute, and the test holds only when it
                          holds for every rate between the bounds
    used ITEM [OP N]      what it has used
    have ITEM [OP N]      what the force's logistic networks hold of ITEM now, as the game
                          counts it (an item of another quality is ``ITEM:QUALITY``)
    stands NAME [OP N]    entities of NAME standing
    ghosts [NAME] OP N    ghosts, of NAME or all
    research TECH         the technology is researched
    done NAME             the named action has acted
    built NAME            what the named action pasted is no longer a ghost, and nothing it
                          ordered out still stands, and nothing it marked for upgrade
                          still stands as it was, and each piece it turned where it stood
                          stands facing the paste's way
    time OP TIME          the game's time, as ``8h``, ``90m``
    alert KIND [NAME] [OP N]   an alert (K25, K32), of NAME or all: ``lost`` and ``kills`` (the
                          force's entities destroyed, and what it destroyed, since the map
                          began), ``damaged`` (entities not at full health), ``no-material``
                          (ghosts whose item the networks do not hold), ``no-ammo`` (ammo
                          turrets with none), ``no-power`` (entities with no or low power),
                          ``no-fuel`` (burners with none), ``no-storage`` (networks with no
                          empty storage slot, by a roboport's name), ``no-robots`` (ghosts and
                          orders where no construction robot is free), ``out-of-reach``
                          (ghosts and orders no construction area covers), ``no-research``
                          (labs, while the research queue is empty); N defaults to >= 1
    free ITEM [OP N]      ``have ITEM`` less what is owed out of it: the item each ghost is
                          built from, what ghosts and item requests ask for, the item of
                          each upgrade ordered. It is below 0 while more is owed than held
    robots construction|logistic [idle|busy] [OP N]
                          the force's robots of that kind in its logistic networks: all of
                          them, or those with no job (``idle``), or those with one (``busy``)
    finished @X,Y [OP N]  the crafts finished by the crafting machine standing on that cell
                          since it was built; 0 where none stands
    arrived NAME          the spidertron of that name stands with no destination left

A test but ``research``, ``done``, ``built``, ``arrived`` and ``time`` reads the play's surface, or
the one it names at its end: ``made tungsten-plate >= 1 on vulcanus`` (K34). A surface that is not
made yet has none of anything.

``OP`` is one of ``>= <= > < == !=``; a test may be written without spaces (``ghosts<=0``) or
with a colon after its first word (``made:iron-plate>=100``). No name is built in: an item or an
entity no one listed is counted all the same (K20).
"""
from __future__ import annotations

import dataclasses
import re
from dataclasses import dataclass, field
from functools import cached_property

from .record import ALERTS as ALERT_KINDS       # the alerts a test may read (K25, K32)

__all__ = ["Look", "Test", "Cond", "parse_cond", "holds", "cond_text", "tests_of", "asks_of",
           "surfaces_of"]

_OPS = (">=", "<=", "==", "!=", ">", "<")
_SPLIT = re.compile(r"(>=|<=|==|!=|>|<|=)")
_KINDS = ("made", "used", "have", "stands", "ghosts", "research", "done", "built", "time",
          "flow", "alert", "free", "robots", "finished", "arrived")
#: the tests that read no one surface
_EVERYWHERE = frozenset({"research", "done", "built", "arrived", "time"})
#: the robots a test may count (K34), and the part of them
ROBOT_KINDS = ("construction", "logistic")
ROBOT_PARTS = ("idle", "busy")
_CELL = re.compile(r"@(-?\d+),(-?\d+)")

#: the window a flow is measured over: 60 game seconds
FLOW_TICKS = 3600


@dataclass(frozen=True)
class Look:
    """What the game read at one look (K7): all a condition may test."""
    tick: int = 0
    made: dict = field(default_factory=dict)        # {item: count made}
    used: dict = field(default_factory=dict)        # {item: count used}
    stands: dict = field(default_factory=dict)      # {entity name: count standing}
    ghosts: dict = field(default_factory=dict)      # {entity name: count of ghosts}
    researched: frozenset = frozenset()             # technologies done
    done: frozenset = frozenset()                   # named actions that have acted
    built: frozenset = frozenset()                  # named actions whose paste is built
    ghost_cells: frozenset = frozenset()            # {(cell, name)} of ghosts, for "built"
    standing_cells: frozenset = frozenset()         # {(cell, name)} standing (not ghosts), for
                                                    # "built" of what an action ordered out
    standing_facing: frozenset = frozenset()        # {(cell, name, direction)} standing, not
                                                    # ghosts and not ordered out, for "built" of
                                                    # a piece a paste turned where it stood
    earlier: tuple = ()                             # ((tick, {item: made}), ...) of looks before
                                                    # this one, for "flow"; the play keeps it
    stock: dict = field(default_factory=dict)       # {item: count} the logistic networks hold
    alerts: dict = field(default_factory=dict)      # {alert kind: {name: count}} (K25, K32)
    owed: dict = field(default_factory=dict)        # {item: count} of the stock that is claimed
    robots: dict = field(default_factory=dict)      # {"construction" | "logistic": (busy, idle)}
    finished: dict = field(default_factory=dict)    # {(x, y): crafts finished by the machine on
                                                    # that cell}, for the cells the plan names
    arrived: dict = field(default_factory=dict)     # {spidertron name: no destination left}
    surfaces: dict = field(default_factory=dict)    # {surface: Look} of the surfaces the plan's
                                                    # conditions name

    @cached_property
    def facing(self) -> dict:
        """``standing_facing`` by piece: ``{(cell, name): direction}``."""
        return {(c, n): d for c, n, d in self.standing_facing}


@dataclass(frozen=True)
class Test:
    subject: str                    # "made iron-plate", "have iron-plate", "research automation",
                                    # "done NAME", "built NAME", "ghosts", "time"
    op: str = ">="
    value: float = 1
    on: str | None = None           # the surface it reads; None: the play's

    def text(self) -> str:
        return self._text() + (f" on {self.on}" if self.on else "")

    def _text(self) -> str:
        if self.subject.split(" ")[0] in ("research", "done", "built", "arrived"):
            return self.subject
        if self.subject.startswith("flow "):
            return f"{self.subject} {self.op} {self.value:.10g}/s"
        return f"{self.subject} {self.op} {self.value:g}"


@dataclass(frozen=True)
class Cond:
    tree: tuple                     # ("test", Test) | ("and", a, b) | ("or", a, b)
    text: str = ""


def _normal(tokens):
    """Condition words with attached operators and colons split apart."""
    out = []
    for w in tokens:
        if w in ("(", ")") or w.startswith('"'):
            out.append(w)
            continue
        parts = [p for p in _SPLIT.split(w) if p]
        if len(parts) == 1 and ":" in parts[0] and parts[0].split(":", 1)[0] in _KINDS:
            a, b = parts[0].split(":", 1)
            parts = [a] + ([b] if b else [])
        elif len(parts) > 1 and ":" in parts[0] and parts[0].split(":", 1)[0] in _KINDS:
            a, b = parts[0].split(":", 1)
            parts = [a] + ([b] if b else []) + parts[1:]
        out.extend("==" if p == "=" else p for p in parts)
    return out


def _number(word):
    from .plan import ticks_of
    try:
        return float(word)
    except ValueError:
        pass
    try:
        return float(ticks_of(word))
    except ValueError:
        raise ValueError(f"{word!r}: a number, or a time like 8h or 90m") from None


_RATE = re.compile(r"([0-9]*\.?[0-9]+(?:e[-+]?[0-9]+)?)(?:/(s|sec|m|min|h|hr))?", re.I)
_PER = {None: 1.0, "s": 1.0, "sec": 1.0, "m": 60.0, "min": 60.0, "h": 3600.0, "hr": 3600.0}


def _rate(word):
    """``45/s``, ``2700/min``, ``162000/h`` or a bare number -> items per second."""
    m = _RATE.fullmatch(word or "")
    if not m:
        raise ValueError(f"{word!r}: a rate like 45/s, 2700/min or 162000/h")
    return float(m.group(1)) / _PER[(m.group(2) or "").lower() or None]


def parse_cond(tokens, pos: int = 0):
    """Tokens -> (Cond, next position). A ``(`` here belongs to the condition (K2). Stops at a
    token that no test or ``and`` / ``or`` can continue with."""
    raw = list(tokens)
    start = pos
    words = _normal(raw[pos:])
    # positions in `words` map back to `raw` by consuming raw words one at a time
    ends, k = [], 0
    for i, w in enumerate(raw[pos:]):
        k += len(_normal([w]))
        ends.append(k)
    state = {"i": 0}

    def peek():
        return words[state["i"]] if state["i"] < len(words) else None

    def take():
        w = peek()
        state["i"] += 1
        return w

    def expr():
        left = term()
        while peek() == "or":
            take()
            left = ("or", left, term())
        return left

    def term():
        left = factor()
        while peek() == "and":
            take()
            left = ("and", left, factor())
        return left

    def factor():
        w = peek()
        if w is None:
            raise ValueError("a condition is missing a test")
        if w == "(":
            take()
            e = expr()
            if take() != ")":
                raise ValueError("a `(` of a condition is never closed")
            return e
        t = test()
        if peek() == "on":
            take()
            t = dataclasses.replace(t, on=take())
            if t.on in (None, "and", "or", "(", ")"):
                raise ValueError(f"{t.subject} on takes a surface: made iron-plate >= 1 on vulcanus")
            kind = t.subject.partition(" ")[0]
            if kind in _EVERYWHERE:
                raise ValueError(f"{kind} is read on no one surface: leave out `on {t.on}`")
        return ("test", t)

    def test():
        kind = take()
        if kind not in _KINDS:
            raise ValueError(f"{kind}: a test is one of {', '.join(_KINDS)}")
        if kind in ("research", "done", "built", "arrived"):
            name = take()
            if name is None or name in ("and", "or", "(", ")"):
                raise ValueError(f"{kind} takes a name")
            return Test(f"{kind} {name}", "==", 1)
        name = None
        if kind in ("made", "used", "have", "stands", "flow", "free"):
            name = take()
            if name is None or name in ("and", "or", "(", ")") or name in _OPS:
                raise ValueError(f"{kind} takes an item or entity name")
        elif kind == "robots":
            which = take()
            if which not in ROBOT_KINDS:
                raise ValueError(f"robots takes one of {', '.join(ROBOT_KINDS)}, got {which!r}: "
                                 "robots construction idle >= 10")
            name = which
            if peek() in ROBOT_PARTS:
                name = f"{which} {take()}"
        elif kind == "finished":
            name = take()
            if name is None or not _CELL.fullmatch(name):
                raise ValueError(f"finished takes a cell, got {name!r}: finished @X,Y >= 10")
        elif kind == "ghosts" and peek() not in (None, "and", "or", "(", ")", "on") \
                and peek() not in _OPS:
            name = take()
        elif kind == "alert":
            which = take()
            if which not in ALERT_KINDS:
                raise ValueError(f"alert takes one of {', '.join(ALERT_KINDS)}, got {which!r}")
            name = which
            if peek() not in (None, "and", "or", "(", ")", "on") and peek() not in _OPS:
                name = f"{which} {take()}"
        subject = f"{kind} {name}" if name else kind
        if peek() in _OPS:
            op = take()
            w = take()
            if w is None:
                raise ValueError(f"{subject} {op} takes a number")
            return Test(subject, op, _rate(w) if kind == "flow" else _number(w))
        if kind == "flow":
            raise ValueError("flow takes a comparison: flow iron-plate >= 45/s")
        if kind in ("ghosts", "time"):
            if kind == "time" and peek() not in (None, "and", "or", ")", "on"):
                return Test(subject, ">=", _number(take()))
            raise ValueError(f"{kind} takes a comparison: {kind} <= 0" if kind == "ghosts"
                             else "time takes a time: time >= 2h")
        return Test(subject, ">=", 1)

    tree = expr()
    used = state["i"]
    nxt = pos
    for i, e in enumerate(ends):
        if e <= used:
            nxt = pos + i + 1
    text = " ".join(raw[start:nxt])
    return Cond(tree, text), nxt


def cond_text(cond: Cond) -> str:
    return cond.text or _tree_text(cond.tree)


def _tree_text(t):
    if t[0] == "test":
        return t[1].text()
    sep = " and " if t[0] == "and" else " or "
    return "(" + sep.join(_tree_text(x) for x in t[1:]) + ")"


def tests_of(cond: Cond) -> tuple:
    """Every test of a condition, in order."""
    out = []

    def go(t):
        if t[0] == "test":
            out.append(t[1])
        else:
            go(t[1])
            go(t[2])
    go(cond.tree)
    return tuple(out)


def surfaces_of(cond: Cond) -> tuple:
    """The surfaces a condition names, in order."""
    return tuple(dict.fromkeys(t.on for t in tests_of(cond) if t.on))


def asks_of(cond: Cond, on: str | None = None) -> tuple:
    """What a condition asks of single places, beside what every look reads (K34): ``(the cells
    its finished tests name, the spidertrons its arrived tests name)``, of its tests on surface
    ``on`` (None: the play's)."""
    cells, spiders = [], []
    for t in tests_of(cond):
        if t.on != on:
            continue
        kind, _, name = t.subject.partition(" ")
        if kind == "finished":
            m = _CELL.fullmatch(name)
            cells.append((int(m.group(1)), int(m.group(2))))
        elif kind == "arrived":
            spiders.append(name)
    return tuple(cells), tuple(spiders)


def _count(d, name):
    return float((d or {}).get(name, 0) or 0)


def _flow(look: Look, name: str) -> tuple:
    """(least, most) items per second made over the last full game minute, the FLOW_TICKS
    ending at this look (K16). What was made since the newest look at or before the minute's
    start is the most the minute can hold; what was made since the oldest look at or after it
    (this look itself when there is none) is the least. A look exactly at the start makes the
    two one figure. With no look a minute back (under a minute of history) both are nan."""
    start = look.tick - FLOW_TICKS
    now = _count(look.made, name)
    before = [(t, m) for t, m in look.earlier if t <= start]
    if not before:
        return float("nan"), float("nan")
    after = [(t, m) for t, m in look.earlier if start <= t <= look.tick]
    most = now - _count(max(before, key=lambda e: e[0])[1], name)
    least = now - _count(min(after, key=lambda e: e[0])[1], name) if after else 0.0
    secs = FLOW_TICKS / 60.0
    return least / secs, most / secs


def _flow_holds(lo: float, hi: float, op: str, rate: float) -> bool:
    """Whether ``flow OP rate`` holds for every rate in [lo, hi] (K16)."""
    if lo != lo or hi != hi:                                     # nan: under a minute of looks
        return False
    if op in (">=", ">"):
        return _cmp(lo, op, rate)
    if op in ("<=", "<"):
        return _cmp(hi, op, rate)
    if op == "==":
        return lo == hi == rate
    return not lo <= rate <= hi                                  # !=


def _read(test: Test, look: Look) -> float:
    kind, _, name = test.subject.partition(" ")
    if kind == "made":
        return _count(look.made, name)
    if kind == "used":
        return _count(look.used, name)
    if kind == "have":
        return _count(look.stock, name)
    if kind == "free":
        return _count(look.stock, name) - _count(look.owed, name)
    if kind == "robots":
        which, _, part = name.partition(" ")
        busy, idle = (look.robots or {}).get(which) or (0, 0)
        return float({"": busy + idle, "idle": idle, "busy": busy}[part])
    if kind == "finished":
        m = _CELL.fullmatch(name)
        return float((look.finished or {}).get((int(m.group(1)), int(m.group(2))), 0) or 0)
    if kind == "arrived":
        return 1.0 if (look.arrived or {}).get(name) else 0.0
    if kind == "alert":
        which, _, what = name.partition(" ")
        got = (look.alerts or {}).get(which) or {}
        return _count(got, what) if what else float(sum(float(v) for v in got.values()))
    if kind == "stands":
        return _count(look.stands, name)
    if kind == "flow":
        return _flow(look, name)[0]
    if kind == "ghosts":
        return sum(float(v) for v in look.ghosts.values()) if not name \
            else _count(look.ghosts, name)
    if kind == "research":
        return 1.0 if name in look.researched else 0.0
    if kind == "done":
        return 1.0 if name in look.done else 0.0
    if kind == "built":
        return 1.0 if name in look.built else 0.0
    if kind == "time":
        return float(look.tick)
    raise ValueError(test.subject)


def _cmp(a, op, b):
    return {">=": a >= b, "<=": a <= b, ">": a > b, "<": a < b, "==": a == b,
            "!=": a != b}[op]


def holds(cond: Cond, look: Look) -> tuple:
    """(does it hold, ((test text, what the game read, held), ...)) at one look. Every test is
    read, so a statement never done can say what each one found (K9)."""
    seen = []

    def go(t):
        if t[0] == "test":
            test = t[1]
            here = look.surfaces.get(test.on, Look(tick=look.tick)) if test.on else look
            if test.subject.startswith("flow "):
                # K16: the least the last minute made is what is reported; the test holds
                # only for every rate the looks allow
                lo, hi = _flow(here, test.subject.partition(" ")[2])
                v, ok = lo, _flow_holds(lo, hi, test.op, test.value)
            else:
                v = _read(test, here)
                ok = v == v and _cmp(v, test.op, test.value)
            seen.append((test.text(), v, ok))
            return ok
        a, b = go(t[1]), go(t[2])
        return (a and b) if t[0] == "and" else (a or b)
    ok = go(cond.tree)
    return ok, tuple(seen)


# TEST: K16 a condition waits on a named action being done, or on its paste being built
# TEST: K3 flow holds when what was made over the last 60 s, per second, meets the comparison
# TEST: K3 flow with under 60 s of earlier looks is unknown (nan, "no earlier look") and does not hold
# TEST: K3 flow rising only in a 10 s burst does not hold; a full minute at the rate holds
# TEST: K20 a test on an item no list names counts it
# TEST: K34 free, robots, finished and arrived each read their part of a look
