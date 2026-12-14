"""What a play records (K18-K23).

The record is data, one row for each interval and one for each action; every table and line a
player reads is made from it afterwards (K22). It covers every item and entity the game has: no
list of watched names is built in (K20).
"""
from __future__ import annotations

import json
from dataclasses import dataclass, fields, is_dataclass

from ..report import Result

__all__ = ["ActionRow", "IntervalRow", "ViewRow", "PlayRecord", "Comparison", "INTERVAL_TICKS",
           "ALERTS",
           "SAMPLE_LUA", "sample", "compare", "table", "load", "save", "to_rows", "from_rows"]

INTERVAL_TICKS = 3600       # K19: one row a game minute
#: the alerts a sample reads (K25): a headless game has no player to hold the game's own alerts,
#: so each is read from what stands. ``lost`` and ``kills`` are the force's kill counts (its
#: entities destroyed, and what it destroyed) since the map began; the others are counts now:
#: entities not at full health, ghosts whose item the networks do not hold, ammo turrets empty
ALERTS = ("lost", "kills", "damaged", "no-material", "no-ammo")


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
    ghosts by kind, robots busy and idle, research, what its logistic networks hold, and its
    alerts (K25)."""
    tick: int
    made: object                    # {item: count}
    used: object                    # {item: count}
    stands: object                  # {entity name: count}
    ghosts: object                  # {entity name: count}
    robots: tuple = (0, 0)          # (busy, idle)
    research: tuple = ()            # (current tech, progress, (done techs...))
    stock: object = None            # {item: count} in the force's logistic networks; an item
                                    # of another quality is ``item:quality``
    alerts: object = None           # {kind: {name: count}}: ``lost`` and ``kills`` (totals since
                                    # the map began), ``damaged``, ``no-material``, ``no-ammo``
                                    # (as the game stands now; K25)


@dataclass(frozen=True)
class ViewRow:
    """A view a plan asked for (K21): an area's reading, a walk of a net, a comparison."""
    tick: int
    line: int
    words: str
    result: object


@dataclass(frozen=True)
class PlayRecord:
    actions: tuple = ()
    intervals: tuple = ()
    views: tuple = ()
    undone: tuple = ()              # K9
    ended: int | None = None
    capital: tuple = ()             # capital reads (K19): plain dicts, fk.planner.capital.read


@dataclass(frozen=True)
class Comparison(Result):
    """Two plays compared (K23)."""
    actions: tuple = ()             # ((name, done in a, done in b), ...) for each named action
    totals: tuple = ()              # ((tick, item, made in a, made in b, used in a, used in b), ...)


#: The Lua of one sample: the force's counts of every item, every entity and every ghost the game
#: has, with no list of names (K20). The reply is JSON, written to script-output when the game
#: gives a way to read it back (``game.read_script_output``), else printed.
SAMPLE_LUA = r"""
local f = game.forces[%(force)s]
local s = game.get_surface(%(surface)s)
if not f or not s then rcon.print('no force or surface') return end
local out = {tick = game.tick}
local items = f.get_item_production_statistics(s)
out.made, out.used = items.input_counts, items.output_counts
local stock = {}
for _, n in pairs(f.logistic_networks[s.name] or {}) do
  for _, it in pairs(n.get_contents()) do
    local k = it.name
    if it.quality and it.quality ~= 'normal' then k = k .. ':' .. it.quality end
    stock[k] = (stock[k] or 0) + it.count
  end
end
out.stock = stock
local stands, ghosts, damaged, noammo, nomat, placeable = {}, {}, {}, {}, {}, {}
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
for _, e in pairs(s.find_entities_filtered{force = f}) do
  if e.type == 'entity-ghost' or e.type == 'tile-ghost' then
    ghosts[e.ghost_name] = (ghosts[e.ghost_name] or 0) + 1
    if short_of(e) then nomat[e.ghost_name] = (nomat[e.ghost_name] or 0) + 1 end
  elseif e.type ~= 'character' then
    stands[e.name] = (stands[e.name] or 0) + 1
    local r = e.get_health_ratio()
    if r and r < 1 then damaged[e.name] = (damaged[e.name] or 0) + 1 end
    if e.type == 'ammo-turret' then
      local inv = e.get_inventory(defines.inventory.turret_ammo)
      if inv and inv.is_empty() then noammo[e.name] = (noammo[e.name] or 0) + 1 end
    end
  end
end
out.stands, out.ghosts = stands, ghosts
local kills = f.get_kill_count_statistics(s)
out.alerts = {lost = kills.output_counts, kills = kills.input_counts, damaged = damaged,
              ['no-material'] = nomat, ['no-ammo'] = noammo}
local busy, idle = 0, 0
for _, n in pairs(f.logistic_networks[s.name] or {}) do
  local all = n.all_construction_robots
  local free = n.available_construction_robots
  busy, idle = busy + (all - free), idle + free
end
out.robots = {busy, idle}
local done = {}
for name, t in pairs(f.technologies) do if t.researched then done[#done + 1] = name end end
table.sort(done)
local cur = f.current_research
out.research = {cur and cur.name or '', f.research_progress or 0, done}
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


def sample(game) -> IntervalRow:
    """Read one interval row from a game: every item and entity it has (K20)."""
    reader = getattr(game, "read_script_output", None)
    tag = "fk/sample.json"
    code = SAMPLE_LUA % {"force": _q(game.force), "surface": _q(game.surface),
                         "file": _q(tag) if reader else "nil"}
    got = game.lua(code).strip()
    if got == "file":
        got = reader(tag)
    try:
        raw = json.loads(got)
    except ValueError:
        raise RuntimeError(f"the game's sample was not JSON: {got[:200]}") from None
    res = raw.get("research") or ["", 0, []]
    al = _dict(raw.get("alerts"))
    return IntervalRow(
        tick=int(raw.get("tick") or 0), made=_dict(raw.get("made")), used=_dict(raw.get("used")),
        stands=_dict(raw.get("stands")), ghosts=_dict(raw.get("ghosts")),
        robots=tuple(int(x) for x in (raw.get("robots") or (0, 0))),
        research=(res[0], float(res[1]), tuple(res[2] if isinstance(res[2], list) else ())),
        stock=_dict(raw.get("stock")), alerts={k: _dict(al.get(k)) for k in ALERTS})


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


def table(record: PlayRecord, items=None) -> tuple:
    """Lines a player reads, made from the record afterwards (K22): one row a game minute with
    what the minute made of each item (``items``, else the eight most made over the play), ghosts,
    robots and research, and a line at each action's time."""
    rows = record.intervals
    if items is None:
        total: dict = {}
        if rows:
            for k, v in rows[-1].made.items():
                total[k] = v
        items = [k for k, _ in sorted(total.items(), key=lambda kv: (-kv[1], kv[0]))[:8]]
    head = ["time"] + list(items) + ["ghosts", "robots", "research"]
    body, prev = [], None
    events = [(r.started, (f"{r.name}: {r.words}" if r.name and not r.words.startswith(r.name) else r.words)) for r in record.actions]
    events.sort(key=lambda e: e[0])
    out_rows = []
    for r in rows:
        cells = [_hm(r.tick)]
        for it in items:
            cells.append(str(int(r.made.get(it, 0) - (prev.made.get(it, 0) if prev else 0))))
        cells.append(str(int(sum(r.ghosts.values()))))
        cells.append(f"{r.robots[0]}/{r.robots[0] + r.robots[1]}")
        cells.append(f"{r.research[0]} {r.research[1]:.0%}" if r.research and r.research[0] else "-")
        out_rows.append((r.tick, cells))
        prev = r
    width = [max(len(head[i]), *(len(c[i]) for _t, c in out_rows)) if out_rows else len(head[i])
             for i in range(len(head))]

    def fmt(c):
        return "  ".join(x.ljust(width[i]) for i, x in enumerate(c)).rstrip()
    lines = [fmt(head)]
    ev = list(events)
    for t, cells in out_rows:
        while ev and ev[0][0] <= t:
            e = ev.pop(0)
            lines.append(f"  {_hm(e[0])} {e[1]}")
        lines.append(fmt(cells))
    for e in ev:
        lines.append(f"  {_hm(e[0])} {e[1]}")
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
    out += [{"row": "view", **_plain(r)} for r in record.views]
    out += [{"row": "capital", **_plain(r)} for r in record.capital]
    out += [{"row": "undone", "text": u} for u in record.undone]
    out.append({"row": "end", "tick": record.ended})
    return out


def from_rows(rows) -> PlayRecord:
    acts, ivs, views, undone, ended, capital = [], [], [], [], None, []
    for d in rows:
        kind = d.get("row")
        if kind == "action":
            acts.append(ActionRow(d["name"], d["line"], d["words"], d["started"], d["done"],
                                  d.get("changed"), d.get("built")))
        elif kind == "interval":
            res = d.get("research") or ()
            ivs.append(IntervalRow(d["tick"], d["made"], d["used"], d["stands"], d["ghosts"],
                                   tuple(d.get("robots") or (0, 0)),
                                   (res[0], res[1], tuple(res[2])) if res else (),
                                   d.get("stock"), d.get("alerts")))
        elif kind == "view":
            views.append(ViewRow(d["tick"], d["line"], d["words"], d.get("result")))
        elif kind == "capital":
            capital.append({k: v for k, v in d.items() if k != "row"})
        elif kind == "undone":
            undone.append(d["text"])
        elif kind == "end":
            ended = d.get("tick")
    return PlayRecord(tuple(acts), tuple(ivs), tuple(views), tuple(undone), ended,
                      tuple(capital))


def load(path: str) -> PlayRecord:
    """A record from its JSON lines."""
    with open(path, encoding="utf-8") as f:
        return from_rows(json.loads(line) for line in f if line.strip())


def save(record: PlayRecord, path: str):
    """A record as JSON lines: one row for each action, interval and view."""
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for row in to_rows(record):
            f.write(json.dumps(row, sort_keys=True) + "\n")


# TEST: K18 K19 the rows a play writes; K20 an item no one named is in the record
# TEST: K21 a view's result is in the record; K22 every table is made from the record alone
# TEST: K23 compare gives each named action's done times and item totals at equal times
