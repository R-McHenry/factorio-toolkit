"""Trains on a layout, in the oracle (O9): do they get everywhere, how often, and does any come to stand for good.

The layout is pasted in a bare world. A train stands at each of some of its stops, and is sent from stop to stop, each time to
one that has room for it, for as long as is asked. Arrivals and the time spent in each state are counted by the scenario at the
tick they happen (``storage.fk_trains``), never sampled. Cargo is not part of it: a train stays at a stop for a set time.
"""
from __future__ import annotations

# TEST: O9 tests/test_oracle_trains.py where a train is put, what a run says; live: the example network

import json
from dataclasses import dataclass

from ..facts.quality import base
from ..rail import track as T
from ..rail.ports import centre
from ..report import Finding, Misuse, Result
from . import standin as S
from .oracle import Oracle

#: the letters of a train, front to back
CARS = {"L": "locomotive", "C": "cargo-wagon", "F": "fluid-wagon"}
STEP = 7            # tiles from the middle of one carriage to the middle of the next
NOSE = 4            # from the front of a stopped train to the middle of its first carriage
STILL = 120         # seconds at one signal, with no train arriving anywhere, that say a train stands for good

DRIVING, HELD, AT_STOP, NO_STOP = "driving", "held at a signal", "at a stop", "no free stop"
STATES = {"on_the_path": DRIVING, "arrive_signal": DRIVING, "arrive_station": DRIVING, "wait_signal": HELD,
          "wait_station": AT_STOP}


@dataclass(frozen=True)
class TrainRun(Result):
    """What trains did on a layout (O9)."""
    trains: int = 0
    ticks: int = 0                  # that were counted
    arrivals: int = 0
    stops: tuple = ()               # ((stop's name, arrivals), ...)
    rate: float = 0.0               # arrivals a minute, all trains together
    shares: tuple = ()              # ((driving | held at a signal | at a stop | no free stop, share of the time), ...)
    stuck: tuple = ()               # ((train, state, seconds, (x, y)), ...): those that stand for good
    game_version: str = ""


def stops_of(layout, catalog) -> dict:
    """{name: [(joint a stopped train's front stands at, key)]} of a layout's train stops."""
    out = {}
    for key, e in sorted(layout.entities.items()):
        if catalog.entity(base(e.name)).get("type") == "train-stop":
            x, y, d = centre(e, layout.node, catalog)
            out.setdefault(dict(e.attrs).get("station") or key, []).append((T.stop_joint(int(x), int(y), d), key))
    return out


def carriages(joint, train) -> list:
    """[(name, x, y, direction)] of a train whose front stands at ``joint``. The last locomotive of several faces back."""
    back = T.turn(0, 1, joint.h // 4)
    out = []
    for i, c in enumerate(train):
        o = NOSE + STEP * i
        turned = c == "L" and i == len(train) - 1 and i > 0
        out.append((CARS[c], joint.x + o * back[0], joint.y + o * back[1], (joint.h + 8 * turned) % 16))
    return out


def _lua_put(rows, fuel, wait, seed) -> str:
    """Trains on the track, each at a stop, all to be sent at once by the scenario."""
    cars = lambda cs: "{" + ",".join("{'%s',%g,%g,%d}" % c for c in cs) + "}"                          # noqa: E731
    jobs = ",".join("{cars=%s,at=%s}" % (cars(cs), S.lua_q(at)) for cs, at in rows)
    return f"""local s = game.get_surface('oracle') local out = {{}}
local d = {{arrivals = {{}}, trains = {{}}, no_way = {{}}, wait = {wait}, from = game.tick,
  dice = game.create_random_generator({seed * 9973 + 11}), stops = s.find_entities_filtered{{type = 'train-stop'}}}}
table.sort(d.stops, function(a, b) return a.unit_number < b.unit_number end)
for i, job in ipairs({{{jobs}}}) do
  local made = {{}}
  for k, c in ipairs(job.cars) do
    local e = s.create_entity{{name = c[1], position = {{c[2], c[3]}}, direction = c[4], force = 'oracle'}}
    if e then made[#made + 1] = e
      if c[1] == 'locomotive' and e.insert{{name = {S.lua_q(fuel)}, count = 50}} == 0 then out[#out + 1] = {{i, 'fuel'}} end end
  end
  if #made ~= #job.cars or #made[1].train.carriages ~= #job.cars then out[#out + 1] = {{i, 'room'}}
  else local t = made[1].train
    d.trains[t.id] = {{train = t, i = i, at = job.at, to = job.at, stood = made[1].position, state = t.state, since = game.tick, spent = {{}}, idle = 0, due = game.tick + 1}}
  end
end storage.fk_trains = d rcon.print(helpers.table_to_json(out))"""


_LUA_ZERO = """local d = storage.fk_trains d.arrivals = {} d.from = game.tick
for _, r in pairs(d.trains) do r.spent = {} r.idle = 0 end rcon.print(game.tick)"""

_LUA_READ = """local d, names, rows, no_way = storage.fk_trains, {}, {}, {}
for k, v in pairs(defines.train_state) do names[v] = k end
for k in pairs(d.no_way) do no_way[#no_way + 1] = k end
for _, r in pairs(d.trains) do if r.train.valid then
  local spent = {} for v, n in pairs(r.spent) do spent[names[v]] = n end
  local k = names[r.state] spent[k] = (spent[k] or 0) + game.tick - math.max(r.since, d.from)
  local p = r.train.carriages[1].position
  local idle = r.idle + (r.none and game.tick - math.max(r.none, d.from) or 0)
  rows[#rows + 1] = {i = r.i, state = k, since = game.tick - r.since, spent = spent, idle = idle, none = r.none ~= nil,
                     at = r.at, x = p.x, y = p.y} end end
rcon.print(helpers.table_to_json{trains = rows, arrivals = d.arrivals, tick = game.tick, no_way = no_way})"""


def run_trains(design, layout, *, trains=None, train="LCL", minutes=5, warmup=1, fuel="coal", wait=5, seed=1,
               factorio=None, research="all", catalog=None) -> TrainRun:
    """Put trains on a layout in the oracle and count what they do (O9).

    ``trains``: how many; left out, three for every five trains there is room for at the stops, so that some are free. ``train``: one
    train front to back, L a locomotive, C a cargo wagon, F a fluid wagon; the last L of several faces back. Train ``i``
    starts at stop ``i`` by name, and ``seed`` picks where the trains are sent. ``wait``: the seconds it stays at a stop. ``minutes`` of the game are counted after
    ``warmup``."""
    if catalog is None:
        from ..facts.catalog import Catalog
        catalog = Catalog.load()
    if not train or set(train) - set(CARS) or "L" not in train:
        raise Misuse(f"train={train!r}: a train is written front to back, L a locomotive, C a cargo wagon, F a fluid wagon",
                     advice='train="LCL"')
    stops = stops_of(layout, catalog)
    if len(stops) < 2:
        raise Misuse(f"trains drive between stops, and the layout has {len(stops) or 'none'} with a name of its own",
                     advice="set STOP: station = NAME, two names or more")
    names = sorted(stops)
    room = sum(int(dict(layout.entities[k].attrs).get("manual_trains_limit") or 1) for at in stops.values() for _j, k in at)
    places = [(n, j) for r in range(max(len(v) for v in stops.values())) for n in names for j, _k in stops[n][r:r + 1]]
    n = min(max(1, room * 3 // 5), len(places)) if trains is None else int(trains)
    if not 1 <= n <= len(places):
        raise Misuse(f"trains={trains}: each starts at a stop of its own, and there are {len(places)}")
    found = []
    with Oracle(factorio=factorio, name="trains", research=research, catalog=catalog) as o:
        o.paste(layout, design=design)
        rows = [(carriages(j, train), name) for name, j in places[:n]]
        for i, why in json.loads(o._send(_lua_put(rows, fuel, int(wait * 60), seed)) or "[]") or []:
            if why == "fuel":
                raise Misuse(f"fuel={fuel!r} is no fuel a locomotive takes", advice="fuel=\"coal\"")
            raise Misuse(f"a train {train} of {STEP * len(train)} tiles does not fit behind the stop {places[i - 1][0]}: it "
                         "stands on straight track there", advice="a longer station, or a shorter train=")
        o.advance(int(warmup * 3600), warmup=True)
        o._send(_LUA_ZERO)
        ticks = int(minutes * 3600)
        o.advance(ticks)
        got = json.loads(o._send(_LUA_READ))
        version = o.version
    seen = {name: 0 for name in names}
    last = 0
    for a in got["arrivals"] or ():
        seen[a["stop"]] = seen.get(a["stop"], 0) + 1
        last = max(last, a["tick"])
    total = sum(seen.values())
    spent = {NO_STOP: sum(r["idle"] for r in got["trains"])}
    for r in got["trains"]:
        for k, v in r["spent"].items():
            spent[STATES.get(k, k)] = spent.get(STATES.get(k, k), 0) + v
    spent[AT_STOP] = max(0, spent.get(AT_STOP, 0) - spent[NO_STOP])
    whole = sum(spent.values()) or 1
    quiet = (got["tick"] - last) / 60 if last else minutes * 60
    stuck = []
    for r in sorted(got["trains"], key=lambda r: r["i"]):
        state = STATES.get(r["state"], r["state"])
        if r["since"] >= STILL * 60 and state not in (AT_STOP, DRIVING) and (quiet >= STILL or state != HELD):
            stuck.append((r["i"], state, round(r["since"] / 60), (round(r["x"]), round(r["y"]))))
    for i, state, secs, at in stuck:
        word = state if state == HELD else f"in the state {state}"
        found.append(Finding("train-stuck", f"train {i}", f"{word} at {at[0]},{at[1]} for {secs} s, and no train has arrived "
                             f"anywhere for {quiet:.0f} s", step="trains",
                             advice="fewer trains, or a place to wait: a road as long as a train with `wait`"))
    for pair in sorted(got["no_way"] or ()):
        a, b = pair.split("\n")
        found.append(Finding("no-way", f"{a}, {b}", f"a train {train} finds no way from {a} to {b}", step="trains",
                             advice="a train with one locomotive cannot leave a dead end: train=\"LCL\"" if train.count("L") < 2 else
                             "the judge says which line is not met"))
    for name, c in seen.items():
        if not c:
            found.append(Finding("stop-unserved", name, f"no train arrived at {name} in {minutes:g} minutes", step="trains",
                                 warning=bool(total)))
    shares = tuple((k, spent.get(k, 0) / whole) for k in (DRIVING, HELD, AT_STOP, NO_STOP))
    lines = [f"trains: {n} of {train} between {len(names)} stops, {minutes:g} min after {warmup:g} of warm-up, game {version}",
             f"  {total} arrivals, {total / minutes:.1f} a minute; of their time "
             + ", ".join(f"{s:.0%} {k}" for k, s in shares if s >= 0.005),
             "  " + ", ".join(f"{k} {v}" for k, v in seen.items()), *(f.text() for f in found)]
    return TrainRun(trains=n, ticks=ticks, arrivals=total, stops=tuple(seen.items()), rate=total / minutes, shares=shares,
                    stuck=tuple(stuck), game_version=version, findings=tuple(found), lines=tuple(lines))
