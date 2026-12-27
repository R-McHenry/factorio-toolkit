"""What a play records (K18-K23).

The record is data, one row for each interval and one for each action; every table and line a
player reads is made from it afterwards (K22). It holds every item and entity the game has: no
list of watched names is built in (K20).

The record of a play that has not ended is on disk as the play goes (K37): ``keep`` adds each
row to the record's file as a whole line, ``load`` reads the whole rows there are, and ``save``
replaces the file, whole, with the finished record.
"""
from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass, fields, is_dataclass

from ..report import Result

__all__ = ["throughput", "ActionRow", "IntervalRow", "ViewRow", "PlayRecord", "Comparison", "INTERVAL_TICKS",
           "ALERTS", "ALERT_TOTALS", "SHOWN",
           "SAMPLE_LUA", "sample", "sample_on", "sample_places", "probe", "compare", "table", "load", "save",
           "keep", "to_rows", "from_rows", "found_lines", "view_lines", "columns_from"]

INTERVAL_TICKS = 3600       # K19: one row a game minute
#: the alerts a sample reads (K25, K32): a headless game has no player to hold the game's own
#: alerts, so each is read from what stands. ``lost`` and ``kills`` are the force's kill counts
#: (its entities destroyed, and what it destroyed) since the map began; the others are counts
#: now, by name:
#: ``damaged``       entities not at full health
#: ``no-material``   ghosts whose item the networks do not hold
#: ``no-ammo``       ammo turrets with none
#: ``no-power``      entities that take electric power whose status is no power or low power
#: ``no-fuel``       burner entities with nothing burning and no fuel in them
#: ``no-storage``    logistic networks none of whose storage chests has an empty slot, each by
#:                   the name of one of its roboports
#: ``no-robots``     ghosts and orders (entities ordered out or marked for upgrade) inside a
#:                   construction area, with no construction robot free in any that covers them
#: ``out-of-reach``  ghosts and orders no construction area covers
#: ``no-research``   labs, while the research queue is empty
ALERTS = ("lost", "kills", "damaged", "no-material", "no-ammo", "no-power", "no-fuel",
          "no-storage", "no-robots", "out-of-reach", "no-research")
#: the alerts that are totals since the map began, not counts of what stands now
ALERT_TOTALS = ("lost", "kills")
#: the columns a table shows when asked (K33), beside the items
SHOWN = ("power", "pollution", "evolution")


@dataclass(frozen=True)
class ActionRow:
    """One action (K18): when it started, when it was done and what it changed (X16); for a
    paste also when the last of it was built."""
    name: str | None
    line: int
    words: str
    started: int
    done: int | None
    changed: object = None          # fk.game.write.Changed
    built: int | None = None


@dataclass(frozen=True)
class IntervalRow:
    """The game at one interval (K19): what the force made and used of each item, what stands,
    ghosts by kind, robots busy and idle, research, what its logistic networks hold and what of
    that is owed, its alerts (K25, K32), and its electric networks, the surface's pollution and
    the enemy's evolution (K33)."""
    tick: int
    made: object                    # {item: count}
    used: object                    # {item: count}
    stands: object                  # {entity name: count}
    ghosts: object                  # {entity name: count}
    robots: tuple = (0, 0)          # construction robots: (busy, idle)
    research: tuple = ()            # (current tech, progress, (done techs...))
    stock: object = None            # {item: count} in the force's logistic networks; an item
                                    # of another quality is ``item:quality``
    alerts: object = None           # {kind: {name: count}} for each kind of ``ALERTS``: ``lost``
                                    # and ``kills`` totals since the map began, the others as
                                    # the game stands now (K25, K32)
    logistic: tuple = (0, 0)        # logistic robots: (busy, idle)
    owed: object = None             # {item: count} of ``stock`` that is claimed: the item each
                                    # ghost is built from, what ghosts and item requests ask
                                    # for, the item of each upgrade ordered (K34)
    power: object = None            # {network: {"made": J, "used": J, "met": 0..1}} for each
                                    # electric network that holds a pole of the force: the
                                    # energy it made and used since it began, and the fraction
                                    # of demand met at this tick (K33)
    pollution: float = 0.0          # the surface's pollution, all of it (K33)
    evolution: float = 0.0          # the enemy's evolution on the surface, 0 to 1 (K33)


@dataclass(frozen=True)
class ViewRow:
    """A view a plan asked for (K21): an area's reading, a walk of a net, a comparison."""
    tick: int
    line: int
    words: str
    result: object
    lines: tuple = ()               # the result as the lines a player reads (K27); a record
                                    # read from its file has them, a play's own makes them from
                                    # ``result`` (``view_lines``)


@dataclass(frozen=True)
class PlayRecord:
    actions: tuple = ()
    intervals: tuple = ()
    views: tuple = ()
    undone: tuple = ()              # K9
    ended: int | None = None
    capital: tuple = ()             # capital reads (K19): plain dicts, fk.planner.capital.read
    stopped: str = ""               # the reason, where the play stopped on a failure (K27)


@dataclass(frozen=True)
class Comparison(Result):
    """Two plays compared (K23)."""
    actions: tuple = ()             # ((name, done in a, done in b), ...) for each named action
    totals: tuple = ()              # ((tick, item, made in a, made in b, used in a, used in b), ...)


#: The Lua of one sample: the force's counts of every item, every entity and every ghost the game
#: has, with no list of names (K20), its alerts read from what stands (K25, K32), what its
#: electric networks made and used, the surface's pollution and the enemy's evolution (K33). The
#: reply is JSON, written to script-output when the game gives a way to read it back, else
#: printed. ``where`` above 0 also lists, for each alert kind and name, the game positions of
#: that many of what it counted.
SAMPLE_LUA = r"""
local f = game.forces[%(force)s]
local s = game.get_surface(%(surface)s)
if not f or not s then rcon.print('no force or surface') return end
local WHERE = %(where)s
local out = {tick = game.tick}
local items = f.get_item_production_statistics(s)
out.made, out.used = items.input_counts, items.output_counts
local function qn(name, quality)
  if quality and quality ~= 'normal' then return name .. ':' .. quality end
  return name
end
local nets = f.logistic_networks[s.name] or {}
local stock = {}
for _, n in pairs(nets) do
  for _, it in pairs(n.get_contents()) do
    local k = qn(it.name, it.quality)
    stock[k] = (stock[k] or 0) + it.count
  end
end
out.stock = stock
local alerts, where = {}, {}
for _, k in pairs({'damaged', 'no-material', 'no-ammo', 'no-power', 'no-fuel', 'no-storage',
    'no-robots', 'out-of-reach'}) do
  alerts[k] = {}
end
local function note(kind, name, e)
  local t = alerts[kind]
  t[name] = (t[name] or 0) + 1
  if WHERE > 0 then
    local w = where[kind]
    if not w then w = {} where[kind] = w end
    local l = w[name]
    if not l then l = {} w[name] = l end
    if #l < WHERE then l[#l + 1] = {e.position.x, e.position.y, e.direction} end
  end
end
local stands, ghosts, placeable, placing, takes, burns = {}, {}, {}, {}, {}, {}
local labs, owed, power, subs = {}, {}, {}, {}
local INPUT = {['primary-input'] = true, ['secondary-input'] = true, lamp = true}
local ST = defines.entity_status
local function owe(name, quality, count)
  local k = qn(name, quality)
  owed[k] = (owed[k] or 0) + (count or 1)
end
local function short_of(e)
  local n = e.ghost_name
  if placeable[n] == nil then
    local ok = false
    for _, it in pairs(e.ghost_prototype.items_to_place_this or {}) do
      if (stock[it.name] or 0) >= (it.count or 1) then ok = true end
    end
    placeable[n] = ok
  end
  return not placeable[n]
end
local function built_from(key, proto)
  local p = placing[key]
  if p == nil then
    local it = (proto.items_to_place_this or {})[1]
    p = it and {it.name, it.count or 1} or false
    placing[key] = p
  end
  return p
end
local function waits(e, name)
  local found = s.find_logistic_networks_by_construction_area(e.position, f)
  if #found == 0 then note('out-of-reach', name, e) return end
  for _, n in pairs(found) do
    if n.available_construction_robots > 0 then return end
  end
  note('no-robots', name, e)
end
for _, e in pairs(s.find_entities_filtered{force = f}) do
  local t = e.type
  if t == 'entity-ghost' or t == 'tile-ghost' then
    local n = e.ghost_name
    ghosts[n] = (ghosts[n] or 0) + 1
    if short_of(e) then note('no-material', n, e) end
    waits(e, n)
    local p = built_from((t == 'tile-ghost' and 'tile/' or '') .. n, e.ghost_prototype)
    if p then owe(p[1], e.quality.name, p[2]) end
    if t == 'entity-ghost' then
      for _, it in pairs(e.item_requests) do owe(it.name, it.quality, it.count) end
    end
  elseif t ~= 'character' then
    local n = e.name
    stands[n] = (stands[n] or 0) + 1
    local r = e.get_health_ratio()
    if r and r < 1 then note('damaged', n, e) end
    if t == 'ammo-turret' then
      local inv = e.get_inventory(defines.inventory.turret_ammo)
      if inv and inv.is_empty() then note('no-ammo', n, e) end
    elseif t == 'lab' then
      labs[n] = (labs[n] or 0) + 1
    elseif t == 'item-request-proxy' then
      for _, it in pairs(e.item_requests) do owe(it.name, it.quality, it.count) end
    elseif t == 'electric-pole' then
      local sub = e.electric_network
      if sub and not subs[sub.id] then
        local net = sub.parent_network
        local id = sub.id
        for _, x in pairs(net.sub_networks) do
          subs[x.id] = true
          if x.id < id then id = x.id end
        end
        local made, used = 0, 0
        local st = net.statistics
        for _, v in pairs(st.output_counts) do made = made + v end
        for _, v in pairs(st.input_counts) do used = used + v end
        local fl = net.flow_last_tick
        power[tostring(id)] = {made = made, used = used,
          met = fl.maximum_consumption > 0 and fl.consumption_satisfaction or 1}
      end
    end
    if takes[n] == nil then
      local ep = e.prototype.electric_energy_source_prototype
      takes[n] = ep ~= nil and INPUT[ep.usage_priority] == true
      burns[n] = e.prototype.burner_prototype ~= nil
    end
    if takes[n] then
      local st = e.status
      if st == ST.no_power or st == ST.low_power then note('no-power', n, e) end
    end
    if burns[n] then
      local b = e.burner
      if b and not b.currently_burning and b.inventory.is_empty() then note('no-fuel', n, e) end
    end
  end
end
for _, e in pairs(s.find_entities_filtered{force = f, to_be_deconstructed = true}) do
  if e.type ~= 'entity-ghost' and e.type ~= 'tile-ghost' then waits(e, e.name) end
end
for _, e in pairs(s.find_entities_filtered{force = f, to_be_upgraded = true}) do
  waits(e, e.name)
  local p, q = e.get_upgrade_target()
  local it = p and built_from(p.name, p)
  if it then owe(it[1], q and q.name, it[2]) end
end
out.stands, out.ghosts, out.owed, out.power = stands, ghosts, owed, power
local cb, ci, lb, li = 0, 0, 0, 0
for _, n in pairs(nets) do
  local all, free = n.all_construction_robots, n.available_construction_robots
  cb, ci = cb + (all - free), ci + free
  all, free = n.all_logistic_robots, n.available_logistic_robots
  lb, li = lb + (all - free), li + free
  local port = nil
  for _, c in pairs(n.cells) do
    if not c.mobile then port = c.owner break end
  end
  if port then
    local room = false
    for _, c in pairs(n.storages) do
      local inv = c.get_inventory(defines.inventory.chest)
      if inv and inv.count_empty_stacks() > 0 then room = true break end
    end
    if not room then note('no-storage', port.name, port) end
  end
end
out.robots, out.logistic = {cb, ci}, {lb, li}
local done = {}
for name, t in pairs(f.technologies) do if t.researched then done[#done + 1] = name end end
table.sort(done)
local cur = f.current_research
out.research = {cur and cur.name or '', f.research_progress or 0, done}
alerts['no-research'] = (cur or #f.research_queue > 0) and {} or labs
local kills = f.get_kill_count_statistics(s)
alerts.lost, alerts.kills = kills.output_counts, kills.input_counts
out.alerts = alerts
if WHERE > 0 then out.where = where end
out.pollution = s.get_total_pollution()
local enemy = game.forces.enemy
out.evolution = enemy and enemy.get_evolution_factor(s) or 0
local text = helpers.table_to_json(out)
if %(file)s then
  helpers.write_file(%(file)s, text, false)
  rcon.print('file')
else
  rcon.print(text)
end
"""


def _q(s) -> str:
    return json.dumps(str(s))


def _dict(x):
    """Lua's empty table comes back as a JSON list."""
    return dict(x) if isinstance(x, dict) else {}


def _pair(x) -> tuple:
    x = x if isinstance(x, (list, tuple)) and len(x) == 2 else (0, 0)
    return tuple(int(v) for v in x)


def _answer(game, tag: str):
    """How a long answer comes back from ``game``: ``(the file tag to write or None, a function
    of the reply that gives the answer's text)``. The planner reads its own script-output; a
    live game whose script-output folder is known is read there; any other prints its answer."""
    reader = getattr(game, "read_script_output", None)
    if reader is not None:
        return tag, lambda: reader(tag)
    base = getattr(game, "script_output", None)
    if base:
        from ..game import link
        return tag, lambda: json.dumps(link.read_file(base, tag, keep=False))
    return None, None


def _sample(game, where: int = 0) -> tuple:
    """(the interval row, ``{kind: {name: [(gx, gy, direction), ...]}}`` of up to ``where``
    game positions for each alert kind and name)."""
    import os
    tag, read = _answer(game, f"fk/sample-{os.getpid()}.json")
    code = SAMPLE_LUA % {"force": _q(game.force), "surface": _q(game.surface),
                         "file": _q(tag) if tag else "nil", "where": int(where)}
    got = game.lua(code).strip()
    if got == "file":
        got = read()
    try:
        raw = json.loads(got)
    except ValueError:
        raise RuntimeError(f"the game's sample was not JSON: {got[:200]}") from None
    res = raw.get("research") or ["", 0, []]
    al = _dict(raw.get("alerts"))
    row = IntervalRow(
        tick=int(raw.get("tick") or 0), made=_dict(raw.get("made")), used=_dict(raw.get("used")),
        stands=_dict(raw.get("stands")), ghosts=_dict(raw.get("ghosts")),
        robots=_pair(raw.get("robots")),
        research=(res[0], float(res[1]), tuple(res[2] if isinstance(res[2], list) else ())),
        stock=_dict(raw.get("stock")), alerts={k: _dict(al.get(k)) for k in ALERTS},
        logistic=_pair(raw.get("logistic")), owed=_dict(raw.get("owed")),
        power={str(k): _dict(v) for k, v in _dict(raw.get("power")).items()},
        pollution=float(raw.get("pollution") or 0), evolution=float(raw.get("evolution") or 0))
    places = {kind: {name: [tuple(p) for p in ps] for name, ps in _dict(names).items()}
              for kind, names in _dict(raw.get("where")).items()}
    return row, places


def sample(game) -> IntervalRow:
    """Read one interval row from a game: every item and entity it has (K20)."""
    return _sample(game)[0]


def sample_on(game) -> IntervalRow | None:
    """``sample``, or None where the game has not made ``game``'s surface yet."""
    try:
        return sample(game)
    except RuntimeError as exc:
        if "no force or surface" in str(exc):
            return None
        raise


def sample_places(game, most: int) -> tuple:
    """One sample with, for each alert kind and name, the game positions ``(gx, gy, direction)``
    of up to ``most`` of what it counted: ``(IntervalRow, {kind: {name: [position, ...]}})``.
    ``fk.game.alerts`` turns the positions into cells."""
    return _sample(game, max(0, int(most)))


def probe(game, cells=(), spiders=()) -> tuple:
    """What a look reads beside its sample for the conditions that name a cell or a spidertron
    (K34), in one call: ``({(x, y): the crafts finished by the crafting machine standing on
    that cell, 0 where none stands}, {name: whether the spidertron of that name stands with no
    destination left})``. A name no spidertron has is in neither."""
    from ..game import link
    cells = sorted({(int(x), int(y)) for x, y in cells})
    spiders = sorted({str(n) for n in spiders})
    if not cells and not spiders:
        return {}, {}
    ask = {"cells": [[x, y] for x, y in cells], "spiders": spiders}
    code = link.lua_text("probe", SURFACE=link.q(game.surface), FORCE=link.q(game.force),
                         ASK=link.q(json.dumps(ask)))
    got = game.lua(code).strip()
    try:
        raw = json.loads(got)
    except ValueError:
        raise RuntimeError(f"the game's probe was not JSON: {got[:200]}") from None
    finished = {(x, y): 0 for x, y in cells}
    for key, n in _dict(raw.get("finished")).items():
        x, _, y = key.partition(",")
        finished[(int(x), int(y))] = int(n or 0)
    return finished, {str(k): bool(v) for k, v in _dict(raw.get("arrived")).items()}


def throughput(start: IntervalRow, end: IntervalRow, item: str):
    """Measured force totals per game second over two samples from the same history."""
    ticks = end.tick - start.tick
    if ticks <= 0:
        raise ValueError("sample ticks must increase")

    def delta(field):
        a, b = getattr(start, field), getattr(end, field)
        if a is None or b is None:
            return None
        return b.get(item, 0) - a.get(item, 0)

    made, used = delta("made"), delta("used")
    if min(made, used) < 0:
        raise ValueError("production counters decreased")
    return dict(item=item, seconds=ticks / 60, made=made, used=used,
                made_per_second=made * 60 / ticks, used_per_second=used * 60 / ticks,
                stock_change=delta("stock"))


def _at(intervals, tick):
    """The last interval row at or before ``tick``."""
    best = None
    for r in intervals:
        if r.tick <= tick:
            best = r
    return best


def compare(a: PlayRecord, b: PlayRecord) -> Comparison:
    """Two plays compared (K23): for each named action, when it was done in each; each item's
    totals at the same game times (a time both plays have reached)."""
    names = []
    for r in (*a.actions, *b.actions):
        if r.name and r.name not in names:
            names.append(r.name)
    da = {r.name: r.done for r in a.actions if r.name}
    db = {r.name: r.done for r in b.actions if r.name}
    acts = tuple((n, da.get(n), db.get(n)) for n in names)
    ticks = sorted({r.tick for r in a.intervals} | {r.tick for r in b.intervals})
    top = min(max((r.tick for r in a.intervals), default=0),
              max((r.tick for r in b.intervals), default=0))
    rows = []
    for t in ticks:
        if t > top:
            break
        ra, rb = _at(a.intervals, t), _at(b.intervals, t)
        if ra is None or rb is None:
            continue
        for item in sorted(set(ra.made) | set(rb.made) | set(ra.used) | set(rb.used)):
            rows.append((t, item, ra.made.get(item, 0), rb.made.get(item, 0),
                         ra.used.get(item, 0), rb.used.get(item, 0)))
    lines = tuple(f"{n}: done at {_hm(x) if x is not None else '-'} in a, "
                  f"{_hm(y) if y is not None else '-'} in b" for n, x, y in acts)
    if rows:
        last = max(r[0] for r in rows)
        times = sorted({r[0] for r in rows})
        odd = [r for r in rows if r[2] != r[3] or r[4] != r[5]]
        lines += (f"totals at {len(times)} game times up to {_hm(last)}: "
                  + ("the same in both plays" if not odd else
                     f"{len(odd)} of {len(rows)} item totals differ, first at {_hm(odd[0][0])}"),)
        lines += tuple(f"{_hm(t)} {item}: made {ma} / {mb}" for t, item, ma, mb, _ua, _ub in rows
                       if t == last and ma != mb)
    else:
        lines += ("no game time both plays reached: no totals to compare",)
    return Comparison(actions=acts, totals=tuple(rows), lines=lines)


def _hm(tick) -> str:
    s = int(tick) // 60
    return f"{s // 3600}h{s // 60 % 60:02d}m"


def _hms(tick) -> str:
    """Game time to the second, every part written: rows a second apart line up (K27)."""
    s = int(tick) // 60
    return f"{s // 3600}h{s // 60 % 60:02d}m{s % 60:02d}s"


def _get(v, name, default=None):
    """A field of a value that is a dataclass in a play's own record and a dict in one read
    from its file."""
    if isinstance(v, dict):
        return v.get(name, default)
    return getattr(v, name, default)


def _finding_text(f) -> str:
    if hasattr(f, "text"):
        return f.text()
    if not isinstance(f, dict):
        return str(f)
    head = f"{f.get('file')}:{f.get('line')}: " if f.get("line") else ""
    tail = f" ({f.get('advice')})" if f.get("advice") else ""
    return f"{head}{f.get('code')} {f.get('where')}: {f.get('msg')}{tail}"


def found_lines(changed) -> tuple:
    """Everything an action found (X16), as lines: its report, then each finding (what a paste
    did not paste and why, what a call was refused), warnings among them. ``changed`` is what the
    action returned, as the play holds it or as a record's file does."""
    if changed is None or isinstance(changed, str):
        return ()
    lines = [str(x) for x in (_get(changed, "lines") or ())]
    lines += [_finding_text(f) for f in (_get(changed, "findings") or ())]
    return tuple(lines)


def view_lines(view) -> tuple:
    """A view's result in full, as lines (K27): a walk's and a comparison's own lines, a
    reading as its inspect lines, one for each entity. ``view`` is a ``ViewRow``."""
    if view.lines:
        return tuple(view.lines)
    res = view.result
    if res is None:
        return ()
    if hasattr(res, "layout") and hasattr(res, "seen"):         # a reading (X1)
        from ..game import views
        return tuple(views.inspect(res).lines)
    lines = _get(res, "lines")
    if lines:
        return tuple(str(x) for x in lines)
    found = [_finding_text(f) for f in (_get(res, "findings") or ())]
    if found:
        return tuple(found)
    return () if isinstance(res, dict) else (str(res),)


def columns_from(path: str, record: "PlayRecord") -> tuple:
    """The columns a script adds to a record's table (K27, K28): the file's
    ``columns(record)``, each ``(heading, cells)`` with a cell for each interval row."""
    import importlib.util
    import os
    from ..report import Misuse
    if not os.path.exists(path):
        raise Misuse(f"no columns file {path}")
    folder = os.path.dirname(os.path.abspath(path))
    import sys
    added = folder not in sys.path
    if added:                       # as when the file is run: its neighbours import by name
        sys.path.insert(0, folder)
    try:
        spec = importlib.util.spec_from_file_location(
            "fk_columns_" + os.path.splitext(os.path.basename(path))[0], path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = mod    # a dataclass in the file looks its module up by name
        spec.loader.exec_module(mod)
    finally:
        if added and folder in sys.path:
            sys.path.remove(folder)
    fn = getattr(mod, "columns", None)
    if not callable(fn):
        raise Misuse(f"{path} has no columns(record) function")
    return tuple(fn(record))


#: the headings of the columns a table shows when asked (K33)
_SHOWN_HEADS = {"power": ("power made", "power used", "met"), "pollution": ("pollution",),
                "evolution": ("evolution",)}


def _watts(w: float) -> str:
    for unit, size in (("GW", 1e9), ("MW", 1e6), ("kW", 1e3)):
        if w >= size:
            return f"{w / size:.3g}{unit}"
    return f"{w:.3g}W"


def _shown_cells(word, row, prev) -> list:
    """The cells of one row for a column asked by its word (K33). ``prev`` is the row above."""
    if word == "pollution":
        return [f"{row.pollution:.0f}"]
    if word == "evolution":
        return [f"{row.evolution:.1%}"]
    nets = row.power or {}
    if not nets:
        return ["-", "-", "-"]
    met = f"{min(float(n.get('met', 1)) for n in nets.values()):.0%}"
    secs = (row.tick - prev.tick) / 60.0 if prev is not None else 0
    if secs <= 0:
        return ["-", "-", met]
    before = prev.power or {}
    out = []
    for side in ("made", "used"):
        joules = sum(max(0.0, float(n.get(side, 0)) - float((before.get(k) or {}).get(side, 0)))
                     for k, n in nets.items())
        out.append(_watts(joules / secs))
    return out + [met]


def _extra_cells(extra, rows) -> list:
    """Each added column as ``(heading, [cell text for each interval row])``."""
    from ..report import Misuse
    out = []
    for col in extra or ():
        try:
            head, cells = col
        except (TypeError, ValueError):
            raise Misuse("a table column is (heading, cells), with a cell for each interval "
                         f"row, got {col!r}") from None
        if callable(cells):
            cells = [cells(r) for r in rows]
        cells = ["" if c is None else str(c) for c in cells]
        if len(cells) != len(rows):
            raise Misuse(f"the column {head!r} has {len(cells)} cells for {len(rows)} interval "
                         "rows: a column gives a cell for each row of the record")
        out.append((str(head), cells))
    return out


def table(record: PlayRecord, items=None, *, columns=None, step: int = 1,
          extra=()) -> tuple:
    """The lines a player reads of one record, made from it alone (K22, K27):

    - a row for each interval (for every ``step``-th, and the last, where ``step`` is above 1):
      its game time to the second, what was made of each chosen item since the row above, ghosts,
      robots busy of all, research; the first row has no row above, so its items read ``-``;
      two rows in one game second show as one, the later;
    - the chosen items are ``items``, else every item the play made, the most made first
      (``columns``, where given, keeps that many of them; nothing is left out without it);
    - ``power``, ``pollution`` and ``evolution`` among ``items`` are no items: each adds its
      columns after research (K33), and the item choice is the other names, else every item.
      ``power``: the mean power the force's electric networks made and used since the row
      above, and the least fraction of demand met among them at the row's tick;
      ``pollution``: all of the surface's; ``evolution``: the enemy's, in percent;
    - ``extra`` adds columns after those: ``(heading, cells)`` each, ``cells`` one for each
      interval row of the record in order, or a function of the row (``columns_from`` reads
      them from a script);
    - a line at each action's time with its words and, under it, everything it found
      (``found_lines``); a line at each view's time with its result in full (``view_lines``);
    - where the play stopped on a failure, a line saying so with the reason;
    - each never-done line (K9)."""
    # TEST: K27 tests/test_runner_pass_table.py the time to the second, the chosen items, the
    #       step, an action's findings and a view's result under their lines, the stop reason
    from ..report import Misuse
    try:
        step, columns = int(step), (None if columns is None else int(columns))
    except (TypeError, ValueError):
        raise Misuse(f"a table's step and columns are whole numbers, got {step!r} and "
                     f"{columns!r}") from None
    if step < 1 or (columns is not None and columns < 0):
        raise Misuse(f"a table's step is 1 at least and its columns 0 at least, got step {step} "
                     f"and columns {columns}")
    rows = list(record.intervals)
    shown = [w for w in SHOWN if items is not None and w in items]
    if shown:                       # the words that are no items (K33)
        items = [w for w in items if w not in SHOWN] or None
    if items is None:
        total: dict = {}
        if rows:
            first = rows[0].made
            for k, v in rows[-1].made.items():
                if v - first.get(k, 0) > 0:
                    total[k] = v - first.get(k, 0)
        items = [k for k, _ in sorted(total.items(), key=lambda kv: (-kv[1], kv[0]))[:columns]]
    items = list(items)
    more = _extra_cells(extra, rows)
    head = ["time"] + items + ["ghosts", "robots", "research"] \
        + [h for w in shown for h in _SHOWN_HEADS[w]] + [h for h, _c in more]
    picked = [k for k in range(len(rows)) if k % step == 0 or k == len(rows) - 1]
    # two rows in one game second read as one, the later: a play's last row, taken as it ends,
    # can fall a few ticks after the interval row before it
    picked = [k for n, k in enumerate(picked)
              if n == len(picked) - 1 or _hms(rows[picked[n + 1]].tick) != _hms(rows[k].tick)]
    out_rows, prev = [], None
    for k in picked:
        r = rows[k]
        cells = [_hms(r.tick)]
        for it in items:
            cells.append("-" if prev is None else
                         str(int(r.made.get(it, 0) - prev.made.get(it, 0))))
        cells.append(str(int(sum(r.ghosts.values()))))
        cells.append(f"{r.robots[0]}/{r.robots[0] + r.robots[1]}")
        cells.append(f"{r.research[0]} {r.research[1]:.0%}" if r.research and r.research[0] else "-")
        for w in shown:
            cells += _shown_cells(w, r, prev)
        cells += [c[k] for _h, c in more]
        out_rows.append((r.tick, cells))
        prev = r
    width = [max(len(head[i]), *(len(c[i]) for _t, c in out_rows)) if out_rows else len(head[i])
             for i in range(len(head))]

    def fmt(c):
        return "  ".join(x.ljust(width[i]) for i, x in enumerate(c)).rstrip()

    # what happened between the rows, in time order: (tick, order, [lines])
    events = []
    for n, r in enumerate(record.actions):
        words = f"{r.name}: {r.words}" if r.name and not r.words.startswith(r.name) else r.words
        t = r.done if r.done is not None else r.started
        events.append((t, n, [f"  {_hms(t)} {words}"]
                       + [f"      {x}" for x in found_lines(r.changed)]))
    for n, v in enumerate(record.views):
        events.append((v.tick, len(record.actions) + n,
                       [f"  {_hms(v.tick)} {v.words}"] + [f"      {x}" for x in view_lines(v)]))
    events.sort(key=lambda e: (e[0], e[1]))
    lines = [fmt(head)]
    for t, cells in out_rows:
        while events and events[0][0] <= t:
            lines += events.pop(0)[2]
        lines.append(fmt(cells))
    for e in events:
        lines += e[2]
    if record.stopped:
        at = record.ended if record.ended is not None else (rows[-1].tick if rows else 0)
        lines.append(f"  {_hms(at)} the play stopped: {record.stopped}")
    lines += [f"  never done: {u}" for u in record.undone]
    return tuple(lines)


# -- as data ----------------------------------------------------------------------------------------
def _plain(v):
    if is_dataclass(v) and not isinstance(v, type):
        return {f.name: _plain(getattr(v, f.name)) for f in fields(v)}
    if isinstance(v, dict):
        return {str(k): _plain(x) for k, x in v.items()}
    if isinstance(v, (list, tuple, set, frozenset)):
        return [_plain(x) for x in v]
    if v is None or isinstance(v, (bool, int, float, str)):
        return v
    return repr(v)


def to_rows(record: PlayRecord) -> list:
    """The record as plain rows (one per action, interval, view and capital read), each
    ``{"row": kind, ...}``."""
    out = [{"row": "action", **_plain(r)} for r in record.actions]
    out += [{"row": "interval", **_plain(r)} for r in record.intervals]
    out += [{"row": "view", **_plain(r), "lines": list(view_lines(r))} for r in record.views]
    out += [{"row": "capital", **_plain(r)} for r in record.capital]
    out += [{"row": "undone", "text": u} for u in record.undone]
    out.append({"row": "end", "tick": record.ended,
                **({"stopped": record.stopped} if record.stopped else {})})
    return out


def kept_row(path: str, size: int) -> dict:
    """The row that stands for the first ``size`` bytes of rows in the file ``path`` (K8)."""
    return {"row": "kept", "file": os.path.abspath(path).replace("\\", "/"), "bytes": size}


def kept_files(row: dict, beside: str = "") -> list:
    """The files a ``kept_row`` stands for, ``(path, bytes)``, the newest first: a file's own
    first row may be such a row, for what it goes on from. Each is looked for in the folder
    ``beside`` first, as a folder may have been moved."""
    out = []
    while row:
        path = os.path.join(beside, row["file"].rpartition("/")[2])
        if not os.path.isfile(path):
            path = row["file"]
        if os.path.getsize(path) < row["bytes"]:
            raise ValueError(f"{path} does not hold the {row['bytes']} bytes it should")
        out.append((path, row["bytes"]))
        with open(path, "rb") as f:
            line = f.readline(4096)
        row = json.loads(line) if line.startswith(_KEPT) else None
    return out


_KEPT = b'{"row": "kept"'


def _all_rows(rows, beside):
    """``rows``, and in place of a ``kept_row`` the rows it stands for."""
    for d in rows:
        if d.get("row") != "kept":
            yield d
            continue
        for path, size in reversed(kept_files(d, beside)):
            with open(path, "rb") as f:
                lines = f.read(size).split(b"\n")
            yield from (json.loads(x) for x in lines if x and not x.startswith(_KEPT))


def from_rows(rows, beside: str = "") -> PlayRecord:
    acts, ivs, views, undone, ended, capital, stopped = [], [], [], [], None, [], ""
    for d in _all_rows(rows, beside):
        kind = d.get("row")
        if kind == "action":
            row = ActionRow(d["name"], d["line"], d["words"], d["started"], d["done"],
                            d.get("changed"), d.get("built"))
            n = d.get("n")          # a play that goes on writes an action again once it is
            if n is not None and 0 <= n < len(acts):    # built, under the same n (K37)
                acts[n] = row
            else:
                acts.append(row)
        elif kind == "interval":
            res = d.get("research") or ()
            ivs.append(IntervalRow(d["tick"], d["made"], d["used"], d["stands"], d["ghosts"],
                                   tuple(d.get("robots") or (0, 0)),
                                   (res[0], res[1], tuple(res[2])) if res else (),
                                   d.get("stock"), d.get("alerts"),
                                   logistic=tuple(d.get("logistic") or (0, 0)),
                                   owed=d.get("owed"), power=d.get("power"),
                                   pollution=float(d.get("pollution") or 0),
                                   evolution=float(d.get("evolution") or 0)))
        elif kind == "view":
            views.append(ViewRow(d["tick"], d["line"], d["words"], d.get("result"),
                                 tuple(d.get("lines") or ())))
        elif kind == "capital":
            capital.append({k: v for k, v in d.items() if k != "row"})
        elif kind == "undone":
            undone.append(d["text"])
        elif kind == "end":
            ended = d.get("tick")
            stopped = d.get("stopped") or ""
    return PlayRecord(tuple(acts), tuple(ivs), tuple(views), tuple(undone), ended,
                      tuple(capital), stopped)


def load(path: str) -> PlayRecord:
    """A record from its JSON lines. The file of a play that has not ended (K37) gives its rows
    so far, with ``ended`` None: a last line that is not whole yet is left out."""
    with open(path, encoding="utf-8") as f:
        lines = f.read().split("\n")
    rows = [json.loads(line) for line in lines[:-1] if line.strip()]
    if lines[-1].strip():               # no newline after it: a row being written, or a whole
        try:                            # row of a file that ends without one
            rows.append(json.loads(lines[-1]))
        except ValueError:
            pass
    return from_rows(rows)


def save(record: PlayRecord, path: str):
    """A record as JSON lines: one row for each action, interval and view. The file is replaced
    whole, so a reader gets the record as it was or as it is, never half of it (K37)."""
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        for row in to_rows(record):
            f.write(json.dumps(row, sort_keys=True) + "\n")
    for _try in range(40):              # a reader may hold the file for a moment (Windows)
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            time.sleep(0.05)
    with open(tmp, encoding="utf-8") as f, open(path, "w", encoding="utf-8", newline="\n") as g:
        g.write(f.read())               # held too long to replace: written where it is
    os.remove(tmp)


def keep(record: PlayRecord, path: str, kept: dict | None = None) -> dict:
    """The rows of a play that has not ended, on disk as it goes (K37). The first call (``kept``
    None) starts the file with the rows ``record`` has; a later call, given what the call before
    returned, adds the rows made since, and an action's row again where it changed (a paste
    since built) under the same ``n``. A row is one whole line, and the file has no ``end`` row
    until ``save`` replaces it with the finished record. Returns what the file now holds, for
    the next call."""
    first = kept is None
    kept = kept or held(PlayRecord())
    was = kept["actions"]
    rows = [{"row": "action", "n": n, **_plain(r)} for n, r in enumerate(record.actions)
            if n >= len(was) or was[n] is not r]
    rows += [{"row": "interval", **_plain(r)} for r in record.intervals[kept["intervals"]:]]
    rows += [{"row": "view", **_plain(r), "lines": list(view_lines(r))}
             for r in record.views[kept["views"]:]]
    rows += [{"row": "capital", **_plain(r)} for r in record.capital[kept["capital"]:]]
    if rows or first:
        with open(path, "w" if first else "a", encoding="utf-8", newline="\n") as f:
            f.write("".join(json.dumps(row, sort_keys=True) + "\n" for row in rows))
    return held(record)


def held(record: PlayRecord) -> dict:
    """What a file with the rows of ``record`` holds, for ``keep``."""
    return {"actions": tuple(record.actions), "intervals": len(record.intervals),
            "views": len(record.views), "capital": len(record.capital)}


# TEST: K18 K19 the rows a play writes; K20 an item no one named is in the record
# TEST: K32 K33 a sample reads each alert kind, the electric networks, pollution and evolution;
#       the table shows power, pollution and evolution when asked
# TEST: K21 a view's result is in the record; K22 every table is made from the record alone
# TEST: K23 compare gives each named action's done times and item totals at equal times
# TEST: K37 a record read while rows are still being added gives the rows so far: a last line
#       not whole yet is left out, an action written again once built replaces its row
