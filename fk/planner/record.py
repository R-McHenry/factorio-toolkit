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

__all__ = ["ActionRow", "IntervalRow", "ViewRow", "PlayRecord", "Comparison", "INTERVAL_TICKS",
           "ALERTS",
           "SAMPLE_LUA", "sample", "compare", "table", "load", "save", "keep", "to_rows",
           "from_rows",
           "found_lines", "view_lines", "columns_from"]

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
    head = ["time"] + items + ["ghosts", "robots", "research"] + [h for h, _c in more]
    shown = [k for k in range(len(rows)) if k % step == 0 or k == len(rows) - 1]
    # two rows in one game second read as one, the later: a play's last row, taken as it ends,
    # can fall a few ticks after the interval row before it
    shown = [k for n, k in enumerate(shown)
             if n == len(shown) - 1 or _hms(rows[shown[n + 1]].tick) != _hms(rows[k].tick)]
    out_rows, prev = [], None
    for k in shown:
        r = rows[k]
        cells = [_hms(r.tick)]
        for it in items:
            cells.append("-" if prev is None else
                         str(int(r.made.get(it, 0) - prev.made.get(it, 0))))
        cells.append(str(int(sum(r.ghosts.values()))))
        cells.append(f"{r.robots[0]}/{r.robots[0] + r.robots[1]}")
        cells.append(f"{r.research[0]} {r.research[1]:.0%}" if r.research and r.research[0] else "-")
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


def from_rows(rows) -> PlayRecord:
    acts, ivs, views, undone, ended, capital, stopped = [], [], [], [], None, [], ""
    for d in rows:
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
                                   d.get("stock"), d.get("alerts")))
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
    kept = kept or {"actions": (), "intervals": 0, "views": 0, "capital": 0}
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
    return {"actions": tuple(record.actions), "intervals": len(record.intervals),
            "views": len(record.views), "capital": len(record.capital)}


# TEST: K18 K19 the rows a play writes; K20 an item no one named is in the record
# TEST: K21 a view's result is in the record; K22 every table is made from the record alone
# TEST: K23 compare gives each named action's done times and item totals at equal times
# TEST: K37 a record read while rows are still being added gives the rows so far: a last line
#       not whole yet is left out, an action written again once built replaces its row
