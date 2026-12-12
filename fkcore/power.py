"""fkcore.power: what cover power is given, as one problem (PLAN-POWER P1 and P2, 2026-11-11).

PLAN-POWER's ``PowerProblem`` is the target shape: loads, roots, ground and kinds built once per
factory, one solver, one report. This module holds only what P1 and P2 need, and
``fkcore.cover``'s greedy stays as it is:

- **Kinds** (P2, Rory 11-11: "Pole types should be an input so its configurable what poles are
  allowed and if multiple are allowed they can always be mixed"). ``--pole`` takes a comma list in
  order of preference; ``any`` is :func:`fkcore.avail.choose`'s pick, then the other kinds of
  ``avail.FAMILIES["pole"]`` robots can build now. The cover lays the first kind; a load it has no
  free spot for, or a wire component it cannot join, goes to the next kinds in order.
- **Roots** (P1, Rory 11-11: "world power is a type of global parameter, we could indicate power
  network id from the pole, and then look at that grid as the global power stat"). The surface
  file names one standing pole (``power grid X,Y``); ``read-terrain --entities`` records its
  electric network: every pole of it and its statistics (:func:`lua_grid`, ``entities_read
  ["grid"]``). Cover power takes the poles near a plot as fixed wire roots it bridges to and never
  lays (:func:`grid_roots`); floorplan's ``NO_POWER`` judges against them, and ``power-short``
  weighs a design's draw against the grid's spare capacity (:func:`short`).

**Power as a tool** (12-08, agreed with Rory): :func:`poles` and :func:`check` are what a build
script calls. ``poles`` returns the poles a layout needs and changes nothing; the script adds them
(``layout.with_``) and puts the layout back (``Build.take``). It reads no game, stock, avail or
settings file, keeps every pole it is told to keep where it stands and in its kind, and marks
nothing DNP: what the old ``cover power`` step does on its own (pin, re-kind, trim, robustness)
is the step's, and the script says its own policy in its own code.

What the read cannot know offline is said where it is used: the statistics are the game's last
minute, its capacity is the generators' rated output (solar at noon), and the grid's demand already
holds whatever of the design stands. Stdlib only; the Lua is a one-shot read (CLAUDE.md: nothing is
registered over RCON).
"""
from __future__ import annotations

import dataclasses
import re
from dataclasses import dataclass, field

from . import cells, fkp
from .elaborate import Check
from .spots import Placed

__all__ = ["poles", "check", "units", "Poles", "PowerCheck", "PowerProblem", "Root",
           "parse_kinds", "kinds_text", "point_to_frame", "grid_roots",
           "grid_rows", "grid_text", "lua_grid", "read_grid", "normalise", "short", "FLOW_W",
           "TICK_W", "CLEARLY", "POLE_WORDS"]

#: what the game's electric statistics give per window, to watts. 1.1's ``get_flow_count`` on an
#: electric network gave joules per tick (x 60 = W); 2.0's API says "the per-time-frame value"
#: and this was not checked against a 2.0 game (offline build, 2026-11-11). One constant, so a
#: live check changes one number.
FLOW_W = 60.0
#: a prototype's ``get_max_energy_production`` is joules per tick (the catalog's learn uses the
#: same 60, ``fkcore.learn.W``)
TICK_W = 60.0
#: ``power-short`` only when the design's full-load draw is this many times the grid's spare: a
#: machine rarely runs at full load, and the grid's demand holds what of the design stands already
CLEARLY = 1.25
#: what ``--pole`` says it takes
POLE_WORDS = "small-electric-pole, medium-electric-pole, big-electric-pole, substation"


@dataclass(frozen=True)
class Root:
    """A standing pole of the world's grid, in a factory's frame: a wire root the cover bridges
    to, never laid or moved, never in the layout (it stands in the world). ``cell``: its origin
    cell in the factory's frame (a pole faces north)."""
    key: str                       # grid#<id>/p<i>: what a power-split line names
    name: str
    cell: tuple
    grid: object = None            # the network id: every root of one id is one wire component


@dataclass
class PowerProblem:
    """What one factory's cover is given (P1+P2's part of PLAN-POWER's ``PowerProblem``): the
    allowed pole kinds, in order of preference; the world grid's roots in the factory frame; the
    tiles no pole may use; the grid read the roots came from (for the report)."""
    kinds: tuple
    roots: tuple = ()
    keep_out: frozenset = frozenset()
    grid: dict | None = None

    @property
    def pole(self):
        """The kind the cover lays: the first allowed."""
        return self.kinds[0]

    @property
    def more(self):
        """The kinds that take what the first cannot: a load with no free spot of it, a
        component it cannot join."""
        return tuple(self.kinds[1:])


def parse_kinds(word, cat, need=1, flag="--pole"):
    """``--pole`` -> the allowed kinds, in order of preference (a tuple, no repeats). ``word``: one
    name, a comma list, or ``any`` (``auto``, ``whatever``, ``best``) anywhere in the list: the
    avail pick, then the other buildable kinds in ``avail.FAMILIES`` order. With nothing read
    (no ``out/avail.json``) no other kind is buildable, so ``any`` is one kind, as before 3.5.
    Raises ValueError on a name that is not an electric pole."""
    from . import avail
    words = ([w.strip() for w in str(word).split(",") if w.strip()] if isinstance(word, str)
             else [str(w).strip() for w in word if str(w).strip()])
    if not words:
        raise ValueError(f"{flag}: name a pole kind ({POLE_WORDS}), or any")
    out = []
    for w in words:
        if avail.is_any(w):
            first, _note = avail.choose("pole", w, need=need)
            got = [first] + [k for k in avail.FAMILIES["pole"]
                             if k != first and avail.buildable(k)]
        else:
            got = [w]
        for k in got:
            if not cat.has_entity(k) or cat.kind(k) != "electric-pole":
                raise ValueError(f"{flag} {k}: not an electric pole ({POLE_WORDS}), or any")
            if k not in out:
                out.append(k)
    return tuple(out)


def kinds_text(names, order=()):
    """``12 medium-electric-pole, 2 small-electric-pole``: poles per kind, in ``order`` (the
    allowed kinds), then any other kind by name."""
    count = {}
    for n in names:
        count[n] = count.get(n, 0) + 1
    keys = [k for k in order if k in count] + sorted(k for k in count if k not in order)
    return ", ".join(f"{count[k]} {k}" for k in keys) or "0 poles"


# -- the world's grid (P1) ------------------------------------------------------------------------
def point_to_frame(x, y, plot, size=None):
    """A surface cell -> the factory frame's cell under it (the inverse of the plot's
    placement, ``compose.plot_transform``); ``size`` is ignored, kept for old callers. A
    fraction is an error (a game position comes in by ``cells.cell_of`` first)."""
    from .compose import plot_transform
    if x != int(x) or y != int(y):
        raise ValueError(f"point_to_frame: {x},{y} is not a cell (cells.cell_of takes a game "
                         "position to the cell under it)")
    x, y = int(x), int(y)
    return tuple(plot_transform(plot).inverse().cell(x, y))


def _pole_to_frame(cat, name, gx, gy, plot):
    """A pole of the world's grid at game position (gx, gy) -> its origin cell in the plot's
    factory frame: its box on the surface (the game boundary, ``cat.origin_of``) turned into the
    frame cell by cell, and the origin of that box (a pole faces north)."""
    box = cat.box(name, cat.origin_of(name, gx, gy))
    a = point_to_frame(box[0], box[1], plot)
    b = point_to_frame(box[2], box[3], plot)
    x0, y0, _x1, _y1 = cells.box(*a, *b)
    nx, ny, _nx1, _ny1 = cells.north_box(cat.size(name))
    return x0 - nx, y0 - ny


def grid_roots(g, plot, size, cat, kinds):
    """The grid's poles that matter to one plot, as :class:`Root` in its factory frame: the ones
    within wire reach (of the longest allowed kind) or supply of the frame (``size``: (W, H)
    cells from the origin, or the frame's box, its first and last cells).
    Rory 11-11: the grid is the world's power, so the cover bridges to it rather than laying a
    grid of its own; ``trimpoles.py`` found that wire path by hand (FRICTION 11-11). A pole of a
    kind the catalog does not know is left out (its reach is unknown)."""
    if not g or not isinstance(g.get("poles"), list):
        return ()
    reach = max(cat.pole_reach(k) for k in kinds)
    # 5.1: ``size`` is the frame poles are in reach of, (W, H) from the origin or an extent box;
    # a surface cell comes into the factory frame by the plot's own (``point_to_frame``). The
    # distance from the pole's centre to the frame's edge is doubled (SPEC G6)
    x0, y0, x1, y1 = tuple(size) if len(size) == 4 else (0, 0, size[0] - 1, size[1] - 1)
    out = []
    for i, row in enumerate(g["poles"]):
        if len(row) < 3:
            continue
        name = str(row[0])
        if not cat.has_entity(name) or cat.kind(name) != "electric-pole":
            continue
        cell = _pole_to_frame(cat, name, float(row[1]), float(row[2]), plot)
        fx2, fy2 = cells.centre2(cell, cat.size(name))
        lim = max(min(cat.pole_reach(name), reach), cat.pole_supply(name))
        dx = max(2 * x0 - fx2, 0, fx2 - 2 * x1 - 2)
        dy = max(2 * y0 - fy2, 0, fy2 - 2 * y1 - 2)
        if dx * dx + dy * dy <= 4 * (lim * lim + 1e-9):
            out.append(Root(f"grid#{g.get('id')}/p{i}", name, cell, g.get("id")))
    return tuple(out)


def grid_rows(g, cat):
    """The grid's poles as composed surface rows (``compose.Placed``: the origin cell on the
    surface, keyed ``grid#<id>/p<i>``), for floorplan's wire networks beside the composed
    surface's entities: never laid, never written. The read's game positions come in by the
    game boundary (``cat.origin_of``)."""
    from .compose import Placed as _Placed
    out = []
    for i, row in enumerate((g or {}).get("poles") or ()):
        if len(row) < 3 or not cat.has_entity(str(row[0])) \
                or cat.kind(str(row[0])) != "electric-pole":
            continue
        name = str(row[0])
        x, y = cat.origin_of(name, float(row[1]), float(row[2]))
        out.append(_Placed(f"grid#{g.get('id')}/p{i}", name, x, y, None, {}, None,
                           tuple(sorted(cat.cells(name, (x, y))))))
    return out


def _watts(w):
    w = float(w)
    if abs(w) >= 1e6:
        return f"{w / 1e6:.2f} MW"
    return f"{w / 1e3:.0f} kW"


def grid_text(g):
    """One phrase for the grid: its id, poles and stats (what a floorplan line names)."""
    st = g.get("stats") or {}
    parts = [f"{len(g.get('poles') or ())} poles"]
    made, used = st.get("made_w"), st.get("used_w")
    if isinstance(made, dict) and isinstance(used, dict):
        parts.append(f"made {_watts(sum(made.values()))}, used {_watts(sum(used.values()))} "
                     "over the last minute")
    cap = st.get("capacity_w")
    gens = sum((st.get("generators") or {}).values())
    if cap is not None:
        parts.append(f"capacity {_watts(cap)} from {gens} generator{'s' if gens != 1 else ''}")
    elif gens:
        parts.append(f"{gens} generators of unknown capacity")
    else:
        parts.append("no generator found on it")
    return f"the world grid #{g.get('id')} ({'; '.join(parts)}; read at tick {st.get('tick')})"


_LUA_GRID = r"""
local function g(o, k) local ok, v = pcall(function() return o[k] end) if ok then return v end end
local s, f = game.get_surface(@SURF@), game.forces[@FORCE@]
local X, Y = @X@, @Y@
local out = {at = {X, Y}, tick = game.tick}
local function done(n)
  helpers.write_file('fk5/@TAG@.json', helpers.table_to_json(out), false)
  rcon.print(n)
end
if not s or not f then out.why = 'no surface or force ' .. @FORCE@ return done(0) end
local best, bd = nil, nil
for _, p in pairs(s.find_entities_filtered{type = 'electric-pole', force = f,
    area = {{X - 1.5, Y - 1.5}, {X + 1.5, Y + 1.5}}}) do
  local dx, dy = p.position.x - X, p.position.y - Y
  local d = dx * dx + dy * dy
  if d <= 2.25 + 1e-6 and (bd == nil or d < bd) then best, bd = p, d end
end
if not best then out.why = 'no electric pole of force ' .. f.name .. ' stands within 1.5 tiles' return done(0) end
out.pole = {best.name, best.position.x, best.position.y}
local id = g(best, 'electric_network_id')
if not id then out.why = 'the pole there is on no electric network' return done(0) end
out.id = id
local poles = {}
for _, p in pairs(s.find_entities_filtered{type = 'electric-pole', force = f}) do
  if g(p, 'electric_network_id') == id then poles[#poles + 1] = {p.name, p.position.x, p.position.y} end
end
out.poles = poles
local st = {window = 'one_minute', tick = game.tick}
local es = g(best, 'electric_network_statistics')
if es then
  local P = defines.flow_precision_index.one_minute
  local function flows(counts, cat)
    local t = {}
    for n in pairs(counts or {}) do
      local ok, v = pcall(function() return es.get_flow_count{name = n, category = cat, precision_index = P, count = false} end)
      if ok and type(v) == 'number' then t[n] = v end
    end
    return t
  end
  -- a network's output is what was made, its input what its machines used (runstats)
  st.made = flows(g(es, 'output_counts'), 'output')
  st.used = flows(g(es, 'input_counts'), 'input')
end
local cap, gens, unknown, accs = 0, {}, 0, 0
for _, e in pairs(s.find_entities_filtered{type = {'generator', 'solar-panel', 'burner-generator',
    'fusion-generator', 'electric-energy-interface', 'accumulator'}, force = f}) do
  if g(e, 'electric_network_id') == id then
    if e.type == 'accumulator' then accs = accs + 1 else
      gens[e.name] = (gens[e.name] or 0) + 1
      local ok, v = pcall(function() return e.prototype.get_max_energy_production(e.quality) end)
      if not ok then ok, v = pcall(function() return e.prototype.get_max_energy_production() end) end
      if ok and type(v) == 'number' then cap = cap + v else unknown = unknown + 1 end
    end
  end
end
st.max_production, st.generators, st.unknown, st.accumulators = cap, gens, unknown, accs
out.stats = st
done(#poles)
"""


def lua_grid(surface, force, at, tag):
    """Lua writing ``fk5/<tag>.json``: the electric network of the ``force`` pole nearest ``at``
    (within 1.5 tiles: a 2x2 pole's centre is a tile corner) on ``surface``, as {at, tick, pole,
    id, poles [[name, x, y]], stats {made, used (the game's per-name flow over the last minute),
    max_production (J/tick summed over its generators), generators {name: n}, unknown,
    accumulators}}, or {at, why}. A one-shot read: nothing registered, nothing changed."""
    def q(t):
        return "'" + str(t).replace("\\", "\\\\").replace("'", "\\'") + "'"
    x, y = (float(v) for v in at)
    return (_LUA_GRID.replace("@SURF@", q(surface)).replace("@FORCE@", q(force))
            .replace("@X@", repr(x)).replace("@Y@", repr(y)).replace("@TAG@", tag))


def _table(v):
    """A Lua table as JSON: an empty one comes back as [] (``table_to_json``)."""
    return dict(v) if isinstance(v, dict) else {}


def normalise(raw, at):
    """The Lua's answer -> ``entities_read["grid"]``: {"at", "id", "pole", "poles", "stats":
    {"tick", "window", "made_w", "used_w", "capacity_w", "generators", "accumulators"}}, or
    {"at", "why"} (a read that found nothing says why rather than raising)."""
    at = [float(v) for v in at]
    if not isinstance(raw, dict):
        return {"at": at, "why": f"the read gave {type(raw).__name__}, not a grid"}
    if raw.get("why") or raw.get("id") is None:
        out = {"at": at, "why": str(raw.get("why") or "the read named no network")}
        if raw.get("pole"):
            out["pole"] = list(raw["pole"])
        return out
    st = _table(raw.get("stats"))
    gens = {str(k): int(v) for k, v in _table(st.get("generators")).items()}
    unknown = int(st.get("unknown") or 0)
    cap = st.get("max_production")
    stats = {"tick": st.get("tick", raw.get("tick")), "window": "1min",
             "made_w": {str(k): float(v) * FLOW_W for k, v in _table(st.get("made")).items()},
             "used_w": {str(k): float(v) * FLOW_W for k, v in _table(st.get("used")).items()},
             # rated output (solar at noon); None when no generator was found or one's is unknown
             "capacity_w": (float(cap) * TICK_W if gens and not unknown
                            and isinstance(cap, (int, float)) else None),
             "generators": dict(sorted(gens.items())),
             "accumulators": int(st.get("accumulators") or 0)}
    if unknown:
        stats["unknown"] = unknown
    poles = [[str(p[0]), float(p[1]), float(p[2])] for p in raw.get("poles") or () if len(p) >= 3]
    poles.sort(key=lambda p: (p[2], p[1], p[0]))
    return {"at": at, "id": raw["id"], "pole": list(raw.get("pole") or ()), "poles": poles,
            "stats": stats}


def read_grid(rcon, surface, force, at, tag="terrain-grid"):
    """The grid read (:func:`lua_grid`) -> ``entities_read["grid"]``; a failed read records why."""
    from . import link
    try:
        raw = link.read_output(rcon, lua_grid(surface, force, at, tag), tag, "power grid",
                               keep=False)
    except (link.LinkError, OSError, ValueError) as exc:
        return {"at": [float(v) for v in at], "why": f"the read failed: {exc}"[:300]}
    return normalise(raw, at)


def short(layouts, cat, g, where):
    """``power-short`` against the world grid (P1): per factory, its nominal draw at full load
    (the catalog's energy use of its non-DNP electric entities, ``domains._supply``, less what
    its own generators make) against the grid's spare (rated capacity less what it used over the
    last minute). -> (lines, checks). A check only when the draw is :data:`CLEARLY` past the
    spare; the line says what it cannot know."""
    from .domains import _supply
    st = (g or {}).get("stats") or {}
    cap = st.get("capacity_w")
    used = sum((st.get("used_w") or {}).values()) if isinstance(st.get("used_w"), dict) else None
    lines, checks, total = [], [], 0.0
    spare = None if cap is None or used is None else cap - used
    for name in sorted(layouts):
        lay = layouts[name]
        made, want, _gens = _supply(lay, cat, set(lay.entities))
        draw = max(0.0, want - (made or 0.0))
        total += draw
        own = f" less {_watts(made)} its own generators make" if made else ""
        if spare is None:
            lines.append(f"  {name}: draws {_watts(draw)} at full load{own}; the grid's "
                         "capacity is unknown, so it is not weighed")
            continue
        lines.append(f"  {name}: draws {_watts(draw)} at full load{own}, against "
                     f"{_watts(spare)} spare on the world grid #{g.get('id')}")
        if draw > CLEARLY * max(spare, 0.0) + 1e-6:
            checks.append(Check("power-short", f"{where} {name}",
                                f"at full load it draws {_watts(draw)}, and the world grid "
                                f"#{g.get('id')} has {_watts(spare)} spare ({_watts(cap)} rated "
                                f"less {_watts(used)} used over the last minute): build "
                                "generation first, or build it in parts"))
    head = ("power-short (offline, nominal): full-load draw against the world grid's spare; "
            "machines rarely run at full load, the grid's demand already holds what of the "
            "design stands, and its capacity is the generators' rated output (solar at noon)")
    if len(layouts) > 1:
        lines.append(f"  all plots: draw {_watts(total)} at full load"
                     + ("" if spare is None else f", against {_watts(spare)} spare"))
        if spare is not None and total > CLEARLY * max(spare, 0.0) + 1e-6 \
                and not any(c.code == "power-short" for c in checks):
            checks.append(Check("power-short", f"{where} all plots",
                                f"together they draw {_watts(total)} at full load, and the world "
                                f"grid #{g.get('id')} has {_watts(spare)} spare"))
    return [head] + lines, checks


# -- power as a tool (12-08) ----------------------------------------------------------------------
@dataclass
class Poles(Placed):
    """What :func:`poles` returns (``spots.Placed``): ``poles`` (its ``new``), the poles to add,
    keys ``<owner>/pole<k>``; ``unpowered`` (its ``missed``), [(entity key, reason)] for each
    electric entity no allowed kind can power; ``networks``, how many wire networks the new
    poles, the kept poles and the roots make; ``bill``, {pole item: count} of the new poles.
    ``set_aside``: the keys of the layout's poles outside ``keep``, laid without. ``cover``: the
    ``cover <owner> power`` record. ``split``: [[pole keys]] each wire network's poles (new,
    kept and roots) when they are more than one network, else [] (SPEC Q10).
    ``layout.with_(result)`` takes all of it in."""
    split: list = field(default_factory=list)

    @property
    def poles(self):
        return self.new

    @property
    def unpowered(self):
        return self.missed

    @property
    def networks(self):
        return self.counts.get("networks", 0)


@dataclass
class PowerCheck(Placed):
    """What :func:`check` returns: no poles (``new`` and ``bill`` empty); ``unpowered``, the
    built electric entities no pole powers, with the nearest pole; ``networks``; ``splits``,
    [[pole keys]] of each wire network past the first."""
    splits: list = field(default_factory=list)

    @property
    def unpowered(self):
        return self.missed

    @property
    def networks(self):
        return self.counts.get("networks", 0)


def _is_pole(cat, name):
    return cat.has_entity(name) and cat.kind(name) == "electric-pole"


def _roots(lay, cat, roots):
    """``roots`` -> (keys of the layout's poles among them, [Root] of the poles outside it). A
    root is a pole's key in ``lay``, a pole (``fkp.Entity`` of ``lay.node``: the layout's when its
    key is there, else one that stands outside it; a :class:`Root`), or a cell x,y a pole of
    ``lay`` stands on."""
    have = {k: e for k, e in lay.entities.items() if _is_pole(cat, e.name)}
    inner, outer = [], []
    for r in roots:
        if isinstance(r, Root):
            outer.append(r)
        elif isinstance(r, str):
            if r not in have:
                raise ValueError(f"root {r}: no pole of {lay.name} has that key")
            inner.append(r)
        elif isinstance(r, fkp.Entity):
            if not _is_pole(cat, r.name):
                raise ValueError(f"root {r.key}: {r.name} is not an electric pole")
            if r.key in have:
                inner.append(r.key)
            else:
                outer.append(Root(r.key, r.name, r.xy(lay.node)))
        else:
            try:
                x, y = r
                if x != int(x) or y != int(y):
                    raise ValueError
            except (TypeError, ValueError):
                raise ValueError(f"root {r!r}: a pole's key, a pole (fkp.Entity or power.Root) "
                                 "or a cell x,y (whole numbers)") from None
            t = (int(x), int(y))
            hit = sorted((k for k, e in have.items() if t in lay.cells(cat, e)),
                         key=fkp.natural_key)
            if not hit:
                raise ValueError(f"root tile {t[0]},{t[1]}: no pole of {lay.name} stands on it")
            inner.append(hit[0])
    return list(dict.fromkeys(inner)), outer


def poles(layout, cat, *, kinds=("medium-electric-pole",), roots=(), keep=None, frame=None,
          owner="power", keep_out=(), units=(), targets=None):
    """The poles ``layout`` needs, as a :class:`Poles` result; ``layout`` is not changed.

    Every electric entity (and grid source: generator, solar panel, accumulator) gets a pole
    whose supply area reaches it, and every pole, new, kept or root, is joined into one wire
    network where a chain of free spots can do it (``fkcore.cover``'s greedy cover, bridge and
    prune). ``kinds``: the pole kinds allowed, first preferred; a later kind only for what the
    first has no free spot for, or a network no chain of it joins. ``roots``: what the network
    must join (the plant): poles' keys, poles (``fkp.Entity``, ``Root``) or tiles a pole of the
    layout stands on; a pole outside the layout is a wire node there, never laid or returned.
    ``keep``: the layout's poles that stand (keys or entities; None: every one): never moved,
    re-kinded or removed. A pole outside ``keep`` (and not a root) is laid without: its key is in
    ``set_aside``. ``frame``: the box (x0, y0, x1, y1), its first and last cells, new poles
    stand in, in place of the layout's size. ``owner``: the new poles' keys,
    ``<owner>/pole<k>`` after the layout's own.
    A build does not carry ``pole<k>`` rows over from the committed layout (exp10 finding 20:
    the last build's poles were an input of the next), as it does not carry the step's ``p<k>``:
    each build lays them again from its own layout, the same poles for the same layout; a pole
    the designer adds under another key is carried and kept. ``keep_out``:
    cells (x, y) no pole may use. ``units``: the sealed modules as :func:`units` gives them:
    each powers its own frame first (``cover.cover_power_units``). ``targets``: the keys (or
    entities) of the layout to power, None for every electric entity; every other entity still
    takes its cells, and its poles are no wire nodes unless kept or roots (not with ``units``).

    Pure geometry: no game, stock, avail or settings file is read, nothing is written, nothing
    is marked DNP, and a DNP mark is not read (a kept pole powers what it reaches). The same
    input gives the same poles. Raises ValueError on a kind that is not a pole, a ``keep`` key
    that is not one of the layout's poles, or a root it cannot find."""
    from types import SimpleNamespace

    from . import cover, material
    kinds = tuple(dict.fromkeys((kinds,) if isinstance(kinds, str) else kinds))
    if not kinds:
        raise ValueError(f"poles: name a pole kind ({POLE_WORDS})")
    rec = layout.covers.get(owner)
    if owner in layout.insts or (rec is not None and rec.kind != "power"):
        raise ValueError(f"poles: owner {owner} is an instance or another cover of "
                         f"{layout.name}")
    for k in kinds:
        if not _is_pole(cat, k):
            raise ValueError(f"poles: {k} is not an electric pole ({POLE_WORDS})")
    if not owner or "/" in owner or " " in owner or owner.startswith("~"):
        raise ValueError(f"poles: owner {owner!r} is one word")
    if units and frame is not None:
        raise ValueError("poles: units power their own frames; give units or frame, not both")
    if units and targets is not None:
        raise ValueError("poles: units power their own frames; give units or targets, not both")
    if targets is not None:
        targets = {getattr(t, "key", t) for t in targets}
        bad = sorted(targets - set(layout.entities), key=fkp.natural_key)
        if bad:
            raise ValueError(f"poles: targets names {', '.join(bad[:4])}, not in {layout.name}")
    have = {k for k, e in layout.entities.items() if _is_pole(cat, e.name)}
    if keep is None:
        kept = set(have)
    else:
        kept = {getattr(k, "key", k) for k in keep}
        if kept - have:
            bad = sorted(kept - have, key=fkp.natural_key)
            raise ValueError(f"poles: keep names {', '.join(bad[:4])}, not a pole of "
                             f"{layout.name}")
    inner, outer = _roots(layout, cat, roots)
    kept |= set(inner)
    aside = sorted(have - kept, key=fkp.natural_key)
    rows = {}
    for k, e in layout.entities.items():
        if k in have and k not in kept:
            continue
        if k in kept and e.attrs.get("dnp"):
            # the old step's trim reads DNP poles as never built; the tool reads no DNP mark
            e = dataclasses.replace(e, attrs={a: v for a, v in e.attrs.items() if a != "dnp"})
        rows[k] = e
    # the cover's own poles are <owner>/p<k>, and a previous run's are laid again: an owner no
    # row of the layout has keeps every kept pole a pole that stands
    owners = {e.owner for e in layout.entities.values()}
    tmp = "fk-poles"
    while tmp in owners or tmp in layout.insts:
        tmp += "x"
    sub = SimpleNamespace(name=layout.name, size=layout.size, insts={}, covers={}, entities=rows,
                          node=layout.node)
    if units:
        laid, rep = cover.cover_power_units(sub, cat, list(units), pole=kinds[0], owner=tmp,
                                            keep_out=keep_out, more=kinds[1:], roots=outer,
                                            trim=False)
    else:
        only = None if targets is None else targets | kept
        laid, rep = cover.cover_power(sub, cat, pole=kinds[0], owner=tmp, keep_out=keep_out,
                                      frame=frame, more=kinds[1:], roots=outer, trim=False,
                                      only=only)
    used = [int(m.group(1)) for k in layout.entities
            if (m := re.fullmatch(re.escape(owner) + r"/pole(\d+)", k))]
    first = max(used, default=-1) + 1
    # north to south, then west to east, by the poles' centres
    laid = sorted(laid, key=lambda p: cells.centre2(layout.xy(p), cat.size(p.name))[::-1]
                  + (p.name,))
    new = [dataclasses.replace(p, key=f"{owner}/pole{first + i}", attrs={})
           for i, p in enumerate(laid)]
    wired = ([e for k, e in sorted(rows.items()) if k in kept] + new
             + [layout.entity(r.key, r.name, r.cell[0], r.cell[1]) for r in outer])
    nets = cover.networks(wired, cat, layout.node)
    return Poles(new=new, missed=list(rep.uncovered), bill=material.bill_of(cat, new),
                 counts={"networks": len(nets), "kept": len(kept), "loads": rep.total,
                         "powered": rep.covered, "bridges": rep.bridges},
                 set_aside=aside, cover=fkp.Cover(owner, "power", dict(
                     {"pole": kinds[0]}, **({"poles": ",".join(kinds)} if len(kinds) > 1
                                           else {}))),
                 split=[sorted(n["poles"], key=fkp.natural_key) for n in nets]
                 if len(nets) > 1 else [])


def check(layout, cat, roots=()):
    """The layout's own poles judged, no pole laid (``cover power --check``'s judgement as data):
    a :class:`PowerCheck` with ``unpowered``, ``networks`` and ``splits``. ``roots`` as for
    :func:`poles`. As that check, a DNP row is not built, so it is neither judged nor a pole."""
    from . import cover
    _inner, outer = _roots(layout, cat, roots)
    nodes, loads, dark, groups = cover.power_state(layout, cat, None, outer)
    return PowerCheck(missed=[(e.key, why) for e, why in dark],
                      counts={"networks": len(groups), "poles": len(nodes), "loads": len(loads),
                              "powered": len(loads) - len(dark)},
                      splits=[[nodes[i].key for i in g] for g in groups[1:]])


def units(flat, layout, cat):
    """The sealed modules of ``layout`` as :func:`poles` takes them (``units=``), innermost
    first: [(path, frame, twin)]; [] without any. ``flat``: the factory's netlist
    (``Build.flats[factory]``)."""
    from . import steps
    return steps._power_units(flat, layout, cat)
