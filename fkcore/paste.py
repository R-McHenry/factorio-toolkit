"""fkcore.paste: the paste engine's classifier (68-paste, PLAN-PASTE section 3), pure.

Rory, 11-12: "a paste system that has the same qol features as the in game one the player has":
a T2 over a T1 sends an upgrade, an identical paste does nothing, a settings change is written in
place. ``classify`` sorts every design row in an apply's scope, and every standing thing the
design doesn't have, into one verdict, offline, from a diff taken before the paste (a
``sense.SenseReport``, with its scene on ``rep.live`` when there is one). The executors in
``fkcore.apply`` carry the verdicts out by the surface's property (robots or free), and ``fk
paste`` uses the same apply.

| Verdict | When | Robots (a base) | Free (the lab) |
|---|---|---|---|
| ``same`` | name, position, direction and settings match | nothing | nothing |
| ``new`` | nothing stands there | the paste lays a ghost | revived |
| ``settings`` | the same entity, other settings | the paste writes them; on ``codec.PASTE_SKIPS`` (drills, pumpjacks, offshore pumps) a Lua writer does, nothing is ordered out | the same |
| ``rotate`` | a belt or an inserter turned; a splitter a half turn off; an underground as the same flow reversed | a Lua ``direction`` write (fair play, Rory 11-12) | the same |
| ``upgrade`` | another entity of the same fast-replace group and box on the row's position | ``order_upgrade``: robots swap it, settings, wires and contents stay | ``create_entity{fast_replace}``: contents kept, never a destroy |
| ``replace`` | the same group, another box (a splitter over belts, an underground over a belt); turned beyond a turn; the other underground end; a carrier that held another net's items | ordered out plus a ghost (what a blueprint does) | ``create_entity{fast_replace}`` where the game takes it |
| ``clear`` | in the way and of another group, or the toolkit's own that the design dropped | ordered out | destroyed |
| ``refuse`` | something foreign on the row's tiles (not the toolkit's: a hand build, another placement, unknown) | held: a ``foreign`` line names it and ``fk adopt AREA`` / ``fk own AREA`` | the same |
| ``stuck`` | (free) an upgrade or deconstruction mark nothing will carry out | n/a | a report line |

What the game does, measured on a laptop server (2.1.24, ``docs/notes-68-paste.md``): the
superforced paste orders an upgrade over a T1 whoever placed it, places nothing over an identical
entity, writes settings in place (also on a ghost) but none on a drill, pumpjack or offshore pump,
turns a belt, inserter or splitter a half turn in place, and lays a ghost with the old one marked
for anything else. A ``direction`` write turns a belt or inserter any way, a splitter a half turn,
and an underground to the reversed flow (input facing north becomes output facing south).
``create_entity{fast_replace=true}`` keeps an assembler's recipe, contents, wires and condition.

The fast-replace groups and boxes come from the game (``data/replace-groups.json``, read on a
laptop server); a pair the table doesn't know is an ``upgrade`` the game decides (the robots
executor asks it). Stdlib only; nothing here talks to the game.
"""
from __future__ import annotations

import json
import math
import os

from . import cells
from dataclasses import dataclass, field

__all__ = ["Move", "Plan", "classify", "swap", "rotation", "VERDICTS", "foreign_area",
           "foreign_line"]

VERDICTS = ("same", "new", "settings", "rotate", "upgrade", "replace", "clear", "refuse",
            "stuck")

_GROUPS = None


def groups():
    """{entity name: (fast-replace group, collision box text)} from ``data/replace-groups.json``."""
    global _GROUPS
    if _GROUPS is None:
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data",
                            "replace-groups.json")
        try:
            with open(path, encoding="utf-8") as fh:
                data = json.load(fh)
            _GROUPS = {k: (v[0], v[1]) for k, v in (data.get("entities") or {}).items()}
        except (OSError, ValueError):
            _GROUPS = {}
    return _GROUPS


def swap(old, new, cat=None):
    """How the game swaps ``old`` for ``new`` standing where it is: ``upgrade`` (the same
    fast-replace group and box: robots swap it in place), ``replace`` (the same group, another
    box: a splitter over belts), None (another group: what stands goes). A name the table doesn't
    know: ``upgrade`` when the catalog gives both one size (the game decides), else None."""
    g = groups()
    a, b = g.get(old), g.get(new)
    if a is not None and b is not None:
        if a[0] != b[0]:
            return None
        return "upgrade" if a[1] == b[1] else "replace"
    if cat is not None:
        try:
            if cat.size(old) == cat.size(new):
                return "upgrade"
        except (KeyError, TypeError, AttributeError):
            return None
    return None


_FLIP = {"input": "output", "output": "input", "in": "out", "out": "in"}
_UGW = {"in": "input", "out": "output"}


def rotation(cat, name, want_dir, want_ug, got_dir, got_ug):
    """The direction a Lua write gives an entity of ``name`` standing as (``got_dir``,
    ``got_ug``) so it stands as designed (``want_dir``, ``want_ug``), or None when no turn gets it
    there (measured, notes-68-paste 4): a belt or an inserter any way; a splitter a half turn; an
    underground only to the same flow reversed (its end flips with the turn)."""
    try:
        kind = cat.kind(name)
    except KeyError:
        return None
    want = int(want_dir or 0) % 16
    got = int(got_dir or 0) % 16
    if kind in ("transport-belt", "inserter"):
        return want if want != got else None
    if kind == "splitter":
        return want if (want - got) % 16 == 8 else None
    if kind == "underground-belt":
        wu, gu = _UGW.get(want_ug, want_ug), got_ug
        if wu and gu and wu == _FLIP.get(gu) and (want - got) % 16 == 8:
            return want
        return None
    return None


@dataclass
class Move:
    """One row's verdict: what the design wants (``key``, ``name`` at ``x``, ``y``) against what
    stands (``old``, the things in ``under``), and why."""
    verdict: str
    key: str | None
    name: str
    x: float
    y: float
    old: str | None = None
    why: str = ""
    under: list = field(default_factory=list)   # [(name, x, y)] standing things it touches
    dir: int | None = None                      # rotate: the direction to write
    owner: str | None = None                    # refuse: whose the foreign thing is
    lua: bool = False                           # settings: written by Lua (PASTE_SKIPS)
    ghost: bool = False                         # what stands is a ghost
    ug: str | None = None                       # the design's underground end
    tiles: list = field(default_factory=list)   # refuse: the foreign things' tiles
    dropped: bool = False                       # clear: no design row, a thing it doesn't have

    def local(self):
        return (self.key or "").split(":", 1)[-1] or f"{self.name}@{_fmt(self.x)},{_fmt(self.y)}"


@dataclass
class Plan:
    moves: list

    def of(self, *verdicts):
        return [m for m in self.moves if m.verdict in verdicts]

    def keys(self, *verdicts):
        return {m.key for m in self.moves if m.verdict in verdicts and m.key}

    def counts(self):
        out = {}
        for m in self.moves:
            out[m.verdict] = out.get(m.verdict, 0) + 1
        return out

    def line(self):
        """``paste: 12 same, 3 settings, 1 rotate, ...`` in VERDICTS order."""
        c = self.counts()
        parts = [f"{c[v]} {'held (foreign)' if v == 'refuse' else v}" for v in VERDICTS
                 if c.get(v)]
        return "paste: " + (", ".join(parts) if parts else "nothing in scope")


def _fmt(v):
    v = float(v)
    return str(int(v)) if v == int(v) else f"{v:g}"


def _skips(name):
    from . import codec
    try:
        return codec.entity_type(name) in codec.PASTE_SKIPS
    except Exception:          # noqa: BLE001 - an unknown name is no skip
        return False


def _index(live):
    """{(name, x, y): [thing]} of a scene's things, built first, not ordered out first."""
    out = {}
    for t in (live or {}).get("things") or ():
        out.setdefault((t["name"], round(float(t["x"]), 3), round(float(t["y"]), 3)), []).append(t)
    for v in out.values():
        v.sort(key=lambda t: (bool(t.get("ghost")), bool(t.get("decon"))))
    return out


def _at(name, x, y):
    return (name, round(float(x), 3), round(float(y), 3))


def classify(rep, s, cat, own=None, free=False, over_foreign=False, owned=()):
    """The paste plan for a diff ``rep`` taken before the paste of design ``s`` (``rep.live``:
    its scene, for directions and marks). ``own``: the record of what the applies pasted (for the
    settings the design changed, ``own.resettled``). ``free``: the surface's property. With
    ``over_foreign`` (``fk build --over-foreign``) a foreign thing on a design tile is treated as
    the toolkit's (the ``fk own`` of one build); ``owned``: {(name, x, y)} taken so. -> Plan."""
    from . import own as ownmod, sense
    live = _index(getattr(rep, "live", None))
    owned = set(owned or ())
    changed = {v.key for v in ownmod.resettled(own, s, rep.verdicts)} if own else set()
    drift = {d.key for d in getattr(rep, "settings", None) or () if not d.wires}
    moves = []
    for v in rep.verdicts:
        e = s.entities.get(v.key) if v.key else None
        if v.verdict in ("dnp", "dnp-standing", "marked", "claimed", "placed", "conflict"):
            continue
        if v.verdict == "unowned":
            moves.append(Move("clear", v.key, v.name, v.x, v.y, v.name,
                              v.detail or "the design doesn't have it", [(v.name, v.x, v.y)],
                              ghost=v.ghost, dropped=True))
            continue
        if e is None:
            continue
        ug = e.attrs.get("ug")
        if v.verdict == "not-placed":
            moves.append(Move("new", v.key, v.name, v.x, v.y, ug=ug))
            continue
        if v.verdict == "ghost":
            if v.turned:
                moves.append(Move("replace", v.key, v.name, v.x, v.y, v.name,
                                  "a ghost facing another way", [(v.name, v.x, v.y)],
                                  ghost=True, ug=ug))
            elif v.key in changed:
                moves.append(Move("settings", v.key, v.name, v.x, v.y, v.name,
                                  "the design changed its settings (written on the ghost)",
                                  ghost=True, lua=_skips(v.name), ug=ug))
            else:
                moves.append(Move("same", v.key, v.name, v.x, v.y, ghost=True, ug=ug))
            continue
        if v.verdict in ("ok", "settings-changed"):
            if v.renet and v.wrong_items:
                moves.append(Move("replace", v.key, v.name, v.x, v.y, v.name,
                                  f"held {', '.join(v.wrong_items)} under net {v.renet} before",
                                  [(v.name, v.x, v.y)], ug=ug))
                continue
            t = (live.get(_at(v.name, v.x, v.y)) or [None])[0]
            turned = sense.turn(cat, v.name, e.dir, ug, t.get("direction"), t.get("ug")) \
                if t is not None else []
            if turned or v.turned:
                d = rotation(cat, v.name, e.dir, ug, t.get("direction"), t.get("ug")) \
                    if t is not None else None
                if d is not None:
                    moves.append(Move("rotate", v.key, v.name, v.x, v.y, v.name,
                                      "; ".join(turned), [(v.name, v.x, v.y)], dir=d, ug=ug))
                else:
                    moves.append(Move("replace", v.key, v.name, v.x, v.y, v.name,
                                      "stood turned, or as the other underground end"
                                      + (f" ({'; '.join(turned)})" if turned else ""),
                                      [(v.name, v.x, v.y)], ug=ug))
                continue
            if v.verdict == "settings-changed" or v.key in changed or v.key in drift:
                why = (v.detail if v.verdict == "settings-changed" and v.detail else
                       "the design changed its settings" if v.key in changed else
                       "set back from a hand edit")
                moves.append(Move("settings", v.key, v.name, v.x, v.y, v.name, why,
                                  lua=_skips(v.name), ug=ug))
            else:
                moves.append(Move("same", v.key, v.name, v.x, v.y, ug=ug))
            continue
        if v.verdict == "other-entity":
            moves.append(_other(v, e, cat, live, free, over_foreign, owned))
            continue
    # a dropped thing a design row upgrades, replaces or clears where it stands is that row's
    # move, not a second one
    mine = {_at(n, x, y) for m in moves if not m.dropped for n, x, y in m.under}
    moves = [m for m in moves if not (m.dropped and _at(m.old, m.x, m.y) in mine)]
    if free:
        moves += _stuck(live, moves)
    return Plan(moves)


def _other(v, e, cat, live, free, over_foreign, owned):
    """The move for a design row that something else stands on (sense's ``other-entity``)."""
    ug = e.attrs.get("ug")
    under = [(u[0], float(u[1]), float(u[2])) for u in v.under]
    # an upgrade in flight: what stands is ordered up to this very row (by the last paste, or
    # by hand); it stands for the row until robots swap it, whoever's it is
    if not free and len(v.under) == 1 and not v.under[0][4]             and (float(v.under[0][1]), float(v.under[0][2])) == (float(v.x), float(v.y)):
        t = (live.get(_at(v.under[0][0], v.x, v.y)) or [None])[0]
        if t is not None and t.get("upgrade") == v.name:
            return Move("same", v.key, v.name, v.x, v.y, v.under[0][0],
                        f"{v.under[0][0]} ordered up to it; robots swap it", under, ug=ug)
    # a foreign ghost holds nothing: the paste replaces a ghost, as the player's does
    foreign = [u for u in v.under if (not u[5] or u[3]) and not u[4] and not over_foreign
               and _at(u[0], u[1], u[2]) not in owned]
    if foreign:
        tiles = []
        for u in foreign:
            try:
                tiles += [list(t) for t in cat.tiles(u[0], float(u[1]), float(u[2]), 0)]
            except (KeyError, ValueError):
                tiles.append([math.floor(float(u[1])), math.floor(float(u[2]))])
        who = v.owner or (f"hand edit by {foreign[0][3]}" if foreign[0][3] else "unknown")
        names = ", ".join(sorted({u[0] for u in foreign}))
        return Move("refuse", v.key, v.name, v.x, v.y, names, f"{names} stands there", under,
                    owner=who, ghost=all(u[4] for u in foreign), ug=ug, tiles=tiles)
    built = [u for u in v.under if not u[4]]
    if not built:
        names = ", ".join(sorted({u[0] for u in v.under}))
        return Move("clear", v.key, v.name, v.x, v.y, names, f"a ghost of {names} stood there",
                    under, ghost=True, ug=ug)
    if len(built) == 1 and (float(built[0][1]), float(built[0][2])) == (float(v.x), float(v.y)):
        old = built[0][0]
        how = swap(old, v.name, cat)
        if how == "upgrade":
            t = (live.get(_at(old, v.x, v.y)) or [None])[0]
            from . import sense
            turned = sense.turn(cat, v.name, e.dir, ug, t.get("direction"), t.get("ug")) \
                if t is not None else []
            if turned and not free:
                return Move("replace", v.key, v.name, v.x, v.y, old,
                            f"{old} stood there facing another way", under, ug=ug)
            return Move("upgrade", v.key, v.name, v.x, v.y, old, f"{old} stood there", under,
                        ug=ug)
        if how == "replace":
            return Move("replace", v.key, v.name, v.x, v.y, old,
                        f"{old} stood there, another size", under, ug=ug)
        return Move("clear", v.key, v.name, v.x, v.y, old,
                    f"{old} stood there, not in its fast-replace group", under, ug=ug)
    names = ", ".join(sorted({u[0] for u in built}))
    if all(swap(u[0], v.name, cat) is not None for u in built):
        return Move("replace", v.key, v.name, v.x, v.y, names,
                    f"{names} stood on its tiles", under, ug=ug)
    return Move("clear", v.key, v.name, v.x, v.y, names, f"{names} stood on its tiles", under,
                ug=ug)


def _stuck(live, moves):
    """(free) Built things marked for upgrade or deconstruction that no move here carries out:
    nothing comes to a free surface."""
    handled = {_at(n, x, y) for m in moves for n, x, y in m.under}
    out = []
    for k, things in live.items():
        for t in things:
            if t.get("ghost") or k in handled:
                continue
            up = t.get("upgrade")
            if up:
                out.append(Move("stuck", None, t["name"], t["x"], t["y"], t["name"],
                                f"marked for upgrade to {up if isinstance(up, str) else '?'}; "
                                "nothing carries it out here", [(t["name"], t["x"], t["y"])]))
            elif t.get("decon"):
                out.append(Move("stuck", None, t["name"], t["x"], t["y"], t["name"],
                                "marked for deconstruction; nothing carries it out here",
                                [(t["name"], t["x"], t["y"])]))
    return out


# ------------------------------------------------------------------------------- foreign lines

def foreign_area(moves, margin=0):
    """The tile box (x0, y0, x1, y1) of the foreign things the ``refuse`` moves name."""
    xs, ys = [], []
    for m in moves:
        for t in m.tiles or [[math.floor(m.x), math.floor(m.y)]]:
            xs.append(int(t[0]))
            ys.append(int(t[1]))
    if not xs:
        return None
    return (min(xs) - margin, min(ys) - margin, max(xs) + 1 + margin, max(ys) + 1 + margin)


def foreign_line(m):
    """One ``foreign`` line (68-paste P4, Rory 11-12: "things outside the design in the way should
    cause friction, and the obvious solution should be to either directly adopt or take ownership
    of the stuff"): what stands on the row's tiles, whose it is, and the two commands that
    resolve it for its area."""
    a = foreign_area([m])
    area = cells.area_text(cells.from_half_open(a))
    text = (f"foreign {m.local()} ({m.name} at {_fmt(m.x)},{_fmt(m.y)}): {m.old} stands there, "
            f"{m.owner}; held, not pasted. fk adopt {area} --write writes it into the source as "
            f"it stands; fk own {area} makes it the toolkit's, so the next build pastes over it "
            "(upgrade, replace or take up)")
    if (m.owner or "").startswith("placement "):
        pid = m.owner.split(" ", 1)[1]
        text += f"; the whole placement: fk capture --from {pid} --into captured/{pid}.json"
    return text


def foreign_summary(moves):
    """The head line for several ``refuse`` moves, with one area for all of them."""
    a = foreign_area(moves)
    if a is None:
        return None
    area = cells.area_text(cells.from_half_open(a))
    return (f"foreign: {len(moves)} design rows have something standing on them the toolkit did "
            f"not paste; held (not pasted), the rest went. All at once: fk adopt {area} | fk own "
            f"{area}, or fk build --over-foreign")
