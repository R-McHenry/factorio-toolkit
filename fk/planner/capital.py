"""Capital reads in a play's record (K19, pass 51).

A capital read is the raw count of what the play's force owns, over its whole surface: its
production entities by name and recipe (how many, crafts finished since the read before, the
machine-seconds they ran, their status, the modules in them), drills, labs and beacons by status,
every other entity standing (infrastructure) by name, every item by where it is, robots in the air
and in roboports, and research. Nothing is priced and nothing is scored: that is a build script's
work, made from the record afterwards (K22).

The read is one Lua call (``fk/game/lua/capital.lua``) that only reads and registers nothing
(X15). The crafts since the last read are diffed per entity here, by unit number, from each
crafter's ``products_finished``; the record keeps only the sums per (name, recipe). The shape of a
row is written down in SPEC K19 and in the docstring of ``read``.
"""
from __future__ import annotations

import json
import time

from ..game import link

__all__ = ["CAPITAL_TICKS", "PLACES", "lua", "read", "reads"]

#: a capital read every 60 game seconds unless the play names another interval (0: none)
CAPITAL_TICKS = 3600
#: where an item is, in a read's ``items``
PLACES = ("chests", "belts", "inputs", "outputs", "hands", "cargo", "ground", "other")
_TAG = "fk/capital.json"


def lua(force: str, surface: str, file: str | None = None) -> str:
    """The Lua of one capital read: JSON of raw counts, printed or written to ``file``."""
    return link.lua_text("capital", FORCE=link.q(force), SURFACE=link.q(surface),
                         FILE=link.q(file) if file else "nil")


def _dict(x) -> dict:
    """Lua's empty table comes back as a JSON list."""
    return dict(x) if isinstance(x, dict) else {}


def _counts(x) -> dict:
    return {str(k): int(v) for k, v in _dict(x).items()}


def read(game, prev: dict | None = None):
    """One capital read of ``game``'s force and surface. ``prev`` is the state the read before
    returned (None for the first). Returns ``(row, state)``. The row:

    ``{tick, since, seconds, machines, units, infra, items, robots, research}`` with
    ``machines`` a list of ``{name, recipe, energy, count, speed, crafts, run_s, status,
    modules}`` (one per crafting-machine name and recipe; ``crafts`` and ``run_s`` are None on a
    first read), ``units`` a list of ``{name, type, count, status, modules}`` (drills, labs,
    beacons), ``infra`` ``{entity: count}``, ``items`` ``{place: {item: count}}`` for each of
    ``PLACES`` (``chests`` one level deeper: ``{chest name: {item: count}}``), ``robots``
    ``{"air": {name: count}, "ports": {name: count}}``, ``research`` ``{researched, current,
    progress}``. The state holds the tick, each crafter's ``products_finished`` by unit number
    and ``cost_ms``, the wall milliseconds the game call took."""
    reader = getattr(game, "read_script_output", None)
    t0 = time.perf_counter()
    got = game.lua(lua(game.force, game.surface, _TAG if reader else None)).strip()
    if got == "file":
        got = reader(_TAG)
    cost_ms = int(round((time.perf_counter() - t0) * 1000))
    try:
        raw = json.loads(got)
    except ValueError:
        raise RuntimeError(f"the game's capital read was not JSON: {got[:200]}") from None
    tick = int(raw.get("tick") or 0)
    since = prev["tick"] if prev else None
    seconds = (tick - since) / 60.0 if since is not None else None
    old = prev["pf"] if prev else {}
    groups = [g for g in (raw.get("groups") or []) if isinstance(g, dict)]
    machines = []
    for g in groups:
        machines.append({"name": g.get("name"), "recipe": g.get("recipe") or None,
                         "energy": g.get("energy"), "count": int(g.get("count") or 0),
                         "speed": 0.0, "crafts": None if prev is None else 0,
                         "run_s": None if prev is None or not g.get("energy") else 0.0,
                         "status": _counts(g.get("status")), "modules": _counts(g.get("modules"))})
    pf = {}
    for c in raw.get("crafters") or []:
        gi, unit, done, speed = int(c[0]), c[1], int(c[2] or 0), float(c[3] or 0)
        m = machines[gi - 1]
        m["speed"] += speed
        pf[str(unit)] = done
        if prev is None:
            continue
        before = old.get(str(unit))
        crafts = done - before if before is not None and done >= before else done
        m["crafts"] += crafts
        if m["run_s"] is not None and speed > 0:
            m["run_s"] += min(seconds or 0.0, crafts * float(m["energy"]) / speed)
    for m in machines:
        m["speed"] = round(m["speed"] / m["count"], 6) if m["count"] else 0.0
        if m["run_s"] is not None:
            m["run_s"] = round(m["run_s"], 3)
    items_raw = _dict(raw.get("items"))
    items = {p: _counts(items_raw.get(p)) for p in PLACES if p != "chests"}
    items["chests"] = {str(k): _counts(v) for k, v in _dict(items_raw.get("chests")).items()
                       if _counts(v)}
    items = {p: items[p] for p in PLACES}
    res = _dict(raw.get("research"))
    done = res.get("researched")
    row = {"tick": tick, "since": since, "seconds": seconds, "machines": machines,
           "units": [{"name": u.get("name"), "type": u.get("type"),
                      "count": int(u.get("count") or 0), "status": _counts(u.get("status")),
                      "modules": _counts(u.get("modules"))}
                     for u in (raw.get("units") or []) if isinstance(u, dict)],
           "infra": _counts(raw.get("infra")), "items": items,
           "robots": {"air": _counts(raw.get("air")), "ports": _counts(raw.get("ports"))},
           "research": {"researched": sorted(done) if isinstance(done, list) else [],
                        "current": res.get("current") or None,
                        "progress": float(res.get("progress") or 0)}}
    # the call's wall time stays out of the record: the same save and actions give the same
    # record (K11)
    return row, {"tick": tick, "pf": pf, "cost_ms": cost_ms}


def reads(record) -> list:
    """The capital reads of a record (a ``PlayRecord`` or the path of its file), oldest first,
    as plain dicts of the shape ``read`` gives."""
    if isinstance(record, str):
        from .record import load
        record = load(record)
    return sorted((dict(r) for r in getattr(record, "capital", ()) or ()),
                  key=lambda r: r.get("tick", 0))


# TEST: K19 a capital read diffs products_finished per entity: a new entity counts all its own
# TEST: K19 run_s is capped per entity at the seconds between reads
# TEST: K20 the capital Lua names no item or entity of the game's own
