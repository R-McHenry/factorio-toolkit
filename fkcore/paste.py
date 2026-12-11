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
executor asks it).

Every position here is a cell: a move is at the origin cell of its row (or of the thing it
clears), and a thing standing is at its cell as the scene holds it. A thing stands on a row's
place when the two have one middle (``_place``, as ``sense`` matches them): one turned there has
another origin cell but the same place. Stdlib only; nothing here talks to the game.
"""
from __future__ import annotations

import json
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
    """One row's verdict: what the design wants (``key``, ``name`` at origin cell ``x``, ``y``,
    facing ``d``) against what stands (``old``, the things in ``under``), and why."""
    verdict: str
    key: str | None
    name: str
    x: int
    y: int
    old: str | None = None
    why: str = ""
    under: list = field(default_factory=list)   # [(name, x, y, d)] standing things it touches
    dir: int | None = None                      # rotate: the direction to write
    owner: str | None = None                    # refuse: whose the foreign thing is
    lua: bool = False                           # settings: written by Lua (PASTE_SKIPS)
    ghost: bool = False                         # what stands is a ghost
    ug: str | None = None                       # the design's underground end
    tiles: list = field(default_factory=list)   # refuse: the foreign things' cells
    dropped: bool = False                       # clear: no design row, a thing it doesn't have
    d: int | None = None                        # its direction (the row's, or the thing's)

    def local(self):
        return (self.key or "").split(":", 1)[-1] or f"{self.name}@{self.x},{self.y}"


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


def _skips(name):
    from . import codec
    try:
        return codec.entity_type(name) in codec.PASTE_SKIPS
    except Exception:          # noqa: BLE001 - an unknown name is no skip
        return False


def _middle(cat, name, cell, d):
    """Where an entity's middle lies, in doubled integers (``cells.centre2``): two things whose
    middles meet stand in one place, one perhaps turned against the other. A name the catalog
    doesn't know is at its cell."""
    try:
        if cat.is_rail(name):
            return 2 * cell[0], 2 * cell[1]
        return cells.centre2(cell, cat.size(name), d)
    except (KeyError, ValueError, TypeError):
        return ("cell",) + tuple(cell)


def _place(cat, name, cell, d):
    """An entity's index in :func:`_index`: its name and its middle."""
    return (name, _middle(cat, name, tuple(cell), d))


def _index(live, cat):
    """{(name, middle): [thing]} of a scene's things (``_place``), built first, not ordered out
    first."""
    out = {}
    for t in (live or {}).get("things") or ():
        out.setdefault(_place(cat, t["name"], (t["x"], t["y"]), t.get("direction")),
                       []).append(t)
    for v in out.values():
        v.sort(key=lambda t: (bool(t.get("ghost")), bool(t.get("decon"))))
    return out


def _cell_index(live):
    """{(name, x, y): [thing]} of a scene's things by their cells, built first."""
    out = {}
    for t in (live or {}).get("things") or ():
        out.setdefault(_at(t["name"], t["x"], t["y"]), []).append(t)
    for v in out.values():
        v.sort(key=lambda t: (bool(t.get("ghost")), bool(t.get("decon"))))
    return out


def _at(name, x, y):
    """A thing's index by its name and cell (``own.at``'s)."""
    return (name, int(x), int(y))


def _with_dir(u, by_cell):
    """A verdict's ``under`` thing (name, x, y, ...) as a move holds it, (name, x, y, d): its
    direction from the scene."""
    t = (by_cell.get(_at(u[0], u[1], u[2])) or [None])[0]
    return (u[0], u[1], u[2], t.get("direction") if t is not None else None)


def classify(rep, s, cat, own=None, free=False, over_foreign=False, owned=()):
    """The paste plan for a diff ``rep`` taken before the paste of design ``s`` (``rep.live``:
    its scene, for directions and marks). ``own``: the record of what the applies pasted (for the
    settings the design changed, ``own.resettled``). ``free``: the surface's property. With
    ``over_foreign`` (``fk build --over-foreign``) a foreign thing on a design tile is treated as
    the toolkit's (the ``fk own`` of one build); ``owned``: {(name, x, y)} taken so, by cell.
    -> Plan."""
    from . import own as ownmod, sense
    scn = getattr(rep, "live", None)
    live = _index(scn, cat)
    by_cell = _cell_index(scn)
    owned = set(owned or ())
    changed = {v.key for v in ownmod.resettled(own, s, rep.verdicts)} if own else set()
    drift = {d.key for d in getattr(rep, "settings", None) or () if not d.wires}
    moves = []
    for v in rep.verdicts:
        e = s.entities.get(v.key) if v.key else None
        if v.verdict in ("dnp", "dnp-standing", "marked", "claimed", "placed", "conflict"):
            continue
        vd = getattr(v, "d", None)
        if e is not None:
            vd = e.dir                 # scan: compose.Placed holds its origin cell and direction
        if v.verdict == "unowned":
            if vd is None:
                vd = _with_dir((v.name, v.x, v.y), by_cell)[3]
            moves.append(Move("clear", v.key, v.name, v.x, v.y, v.name,
                              v.detail or "the design doesn't have it",
                              [(v.name, v.x, v.y, vd)], ghost=v.ghost, dropped=True, d=vd))
            continue
        if e is None:
            continue
        ug = e.attrs.get("ug")
        here = [(v.name, v.x, v.y, vd)]
        if v.verdict == "not-placed":
            moves.append(Move("new", v.key, v.name, v.x, v.y, ug=ug, d=vd))
            continue
        if v.verdict == "ghost":
            if v.turned:
                t = (live.get(_place(cat, v.name, (v.x, v.y), vd)) or [None])[0]
                stood = [(t["name"], t["x"], t["y"], t.get("direction"))] if t is not None \
                    else here
                moves.append(Move("replace", v.key, v.name, v.x, v.y, v.name,
                                  "a ghost facing another way", stood,
                                  ghost=True, ug=ug, d=vd))
            elif v.key in changed:
                moves.append(Move("settings", v.key, v.name, v.x, v.y, v.name,
                                  "the design changed its settings (written on the ghost)",
                                  ghost=True, lua=_skips(v.name), ug=ug, d=vd))
            else:
                moves.append(Move("same", v.key, v.name, v.x, v.y, ghost=True, ug=ug, d=vd))
            continue
        if v.verdict in ("ok", "settings-changed"):
            t = (live.get(_place(cat, v.name, (v.x, v.y), vd)) or [None])[0]
            stood = [(t["name"], t["x"], t["y"], t.get("direction"))] if t is not None else here
            if v.renet and v.wrong_items:
                moves.append(Move("replace", v.key, v.name, v.x, v.y, v.name,
                                  f"held {', '.join(v.wrong_items)} under net {v.renet} before",
                                  stood, ug=ug, d=vd))
                continue
            turned = sense.turn(cat, v.name, vd, ug, t.get("direction"), t.get("ug")) \
                if t is not None else []
            if turned or v.turned:
                d = rotation(cat, v.name, vd, ug, t.get("direction"), t.get("ug")) \
                    if t is not None else None
                if d is not None:
                    moves.append(Move("rotate", v.key, v.name, v.x, v.y, v.name,
                                      "; ".join(turned), stood, dir=d, ug=ug, d=vd))
                else:
                    moves.append(Move("replace", v.key, v.name, v.x, v.y, v.name,
                                      "stood turned, or as the other underground end"
                                      + (f" ({'; '.join(turned)})" if turned else ""),
                                      stood, ug=ug, d=vd))
                continue
            if v.verdict == "settings-changed" or v.key in changed or v.key in drift:
                why = (v.detail if v.verdict == "settings-changed" and v.detail else
                       "the design changed its settings" if v.key in changed else
                       "set back from a hand edit")
                moves.append(Move("settings", v.key, v.name, v.x, v.y, v.name, why,
                                  lua=_skips(v.name), ug=ug, d=vd))
            else:
                moves.append(Move("same", v.key, v.name, v.x, v.y, ug=ug, d=vd))
            continue
        if v.verdict == "other-entity":
            moves.append(_other(v, e, cat, by_cell, free, over_foreign, owned))
            continue
    # a dropped thing a design row upgrades, replaces or clears where it stands is that row's
    # move, not a second one
    mine = {_at(n, x, y) for m in moves if not m.dropped for n, x, y, _d in m.under}
    moves = [m for m in moves if not (m.dropped and _at(m.old, m.x, m.y) in mine)]
    if free:
        moves += _stuck(by_cell, moves)
    return Plan(moves)


def _other(v, e, cat, by_cell, free, over_foreign, owned):
    """The move for a design row that something else stands on (sense's ``other-entity``)."""
    ug = e.attrs.get("ug")
    vd = e.dir                         # scan: compose.Placed holds its origin cell and direction
    under = [_with_dir(u, by_cell) for u in v.under]
    here = _middle(cat, v.name, (v.x, v.y), vd)

    def on_place(u):
        """The under thing ``u`` (name, x, y, d) stands on the row's place."""
        return _middle(cat, u[0], (u[1], u[2]), u[3]) == here

    def thing(u):
        return (by_cell.get(_at(u[0], u[1], u[2])) or [None])[0]
    # an upgrade in flight: what stands is ordered up to this very row (by the last paste, or
    # by hand); it stands for the row until robots swap it, whoever's it is
    if not free and len(v.under) == 1 and not v.under[0][4] and on_place(under[0]):
        t = thing(under[0])
        if t is not None and t.get("upgrade") == v.name:
            return Move("same", v.key, v.name, v.x, v.y, v.under[0][0],
                        f"{v.under[0][0]} ordered up to it; robots swap it", under, ug=ug,
                        d=vd)
    # a foreign ghost holds nothing: the paste replaces a ghost, as the player's does
    foreign = [(u, w) for u, w in zip(v.under, under) if (not u[5] or u[3]) and not u[4]
               and not over_foreign and _at(u[0], u[1], u[2]) not in owned]
    if foreign:
        tiles = []
        for _u, w in foreign:
            t = thing(w)
            if t is not None and t.get("tiles"):
                tiles += [list(c) for c in t["tiles"]]
                continue
            try:
                tiles += [list(c) for c in sorted(cat.cells(w[0], (w[1], w[2]), w[3]))]
            except (KeyError, ValueError):
                tiles.append([w[1], w[2]])
        who = v.owner or (f"hand edit by {foreign[0][0][3]}" if foreign[0][0][3] else "unknown")
        names = ", ".join(sorted({u[0] for u, _w in foreign}))
        return Move("refuse", v.key, v.name, v.x, v.y, names, f"{names} stands there", under,
                    owner=who, ghost=all(u[4] for u, _w in foreign), ug=ug, tiles=tiles, d=vd)
    built = [w for u, w in zip(v.under, under) if not u[4]]
    if not built:
        names = ", ".join(sorted({u[0] for u in v.under}))
        return Move("clear", v.key, v.name, v.x, v.y, names, f"a ghost of {names} stood there",
                    under, ghost=True, ug=ug, d=vd)
    if len(built) == 1 and on_place(built[0]):
        old = built[0][0]
        how = swap(old, v.name, cat)
        if how == "upgrade":
            t = thing(built[0])
            from . import sense
            turned = sense.turn(cat, v.name, vd, ug, t.get("direction"), t.get("ug")) \
                if t is not None else []
            if turned and not free:
                return Move("replace", v.key, v.name, v.x, v.y, old,
                            f"{old} stood there facing another way", under, ug=ug, d=vd)
            return Move("upgrade", v.key, v.name, v.x, v.y, old, f"{old} stood there", under,
                        ug=ug, d=vd)
        if how == "replace":
            return Move("replace", v.key, v.name, v.x, v.y, old,
                        f"{old} stood there, another size", under, ug=ug, d=vd)
        return Move("clear", v.key, v.name, v.x, v.y, old,
                    f"{old} stood there, not in its fast-replace group", under, ug=ug, d=vd)
    names = ", ".join(sorted({u[0] for u in built}))
    if all(swap(u[0], v.name, cat) is not None for u in built):
        return Move("replace", v.key, v.name, v.x, v.y, names,
                    f"{names} stood on its tiles", under, ug=ug, d=vd)
    return Move("clear", v.key, v.name, v.x, v.y, names, f"{names} stood on its tiles", under,
                ug=ug, d=vd)


def _stuck(by_cell, moves):
    """(free) Built things marked for upgrade or deconstruction that no move here carries out:
    nothing comes to a free surface."""
    handled = {_at(n, x, y) for m in moves for n, x, y, _d in m.under}
    out = []
    for k, things in by_cell.items():
        for t in things:
            if t.get("ghost") or k in handled:
                continue
            up = t.get("upgrade")
            d = t.get("direction")
            if up:
                out.append(Move("stuck", None, t["name"], t["x"], t["y"], t["name"],
                                f"marked for upgrade to {up if isinstance(up, str) else '?'}; "
                                "nothing carries it out here",
                                [(t["name"], t["x"], t["y"], d)], d=d))
            elif t.get("decon"):
                out.append(Move("stuck", None, t["name"], t["x"], t["y"], t["name"],
                                "marked for deconstruction; nothing carries it out here",
                                [(t["name"], t["x"], t["y"], d)], d=d))
    return out


# ------------------------------------------------------------------------------- foreign lines

def foreign_area(moves, margin=0):
    """The box (x0, y0, x1, y1), first and last cells, of the foreign things the ``refuse`` moves
    name, grown by ``margin``."""
    xs, ys = [], []
    for m in moves:
        for t in m.tiles or [[m.x, m.y]]:
            xs.append(int(t[0]))
            ys.append(int(t[1]))
    if not xs:
        return None
    return (min(xs) - margin, min(ys) - margin, max(xs) + margin, max(ys) + margin)


def foreign_line(m):
    """One ``foreign`` line (68-paste P4, Rory 11-12: "things outside the design in the way should
    cause friction, and the obvious solution should be to either directly adopt or take ownership
    of the stuff"): what stands on the row's tiles, whose it is, and the two commands that
    resolve it for its area."""
    area = cells.area_text(foreign_area([m]))
    text = (f"foreign {m.local()} ({m.name} at {m.x},{m.y}): {m.old} stands there, "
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
    area = cells.area_text(a)
    return (f"foreign: {len(moves)} design rows have something standing on them the toolkit did "
            f"not paste; held (not pasted), the rest went. All at once: fk adopt {area} | fk own "
            f"{area}, or fk build --over-foreign")
