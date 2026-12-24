"""Attacks the game sends itself: nests at the far end of the corridor, pollution spreading from the base behind the wall.

Every second it is written down which units are on their way (past the nests' own ground), in what size of group they come, and what falls.
``python3.12 combat/real.py [MINUTES]`` -> results/real.jsonl, one line a run.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from concurrent.futures import ProcessPoolExecutor
from bench import *
from bench import _lua, _tick
from designs import design

NESTS = """local a = helpers.json_to_table(%s)
local m = game.map_settings.pollution m.enabled = true
for id, b in pairs(storage.bench) do local n = 0
  local r = game.create_random_generator(a.seed)
  for i = 1, 400 do if n < a.nests then
    local x, y = r(-28, 28), r(-a.len + 4, -a.len + 34)
    local name = (n %% 2 == 0) and 'biter-spawner' or 'spitter-spawner'
    if b.s.can_place_entity{name = name, position = {x, y}, force = 'enemy'} then b.s.create_entity{name = name, position = {x, y}, force = 'enemy'} n = n + 1 end
  end end
  b.nests = n b.seen = {} b.log = {} b.first = {0, 0} b.stray = {} b.kills0 = 0
end rcon.print(1)"""

WATCH = FEED + """local a = helpers.json_to_table(%s) local out = {}
for id, b in pairs(storage.bench) do feed(b)
  if game.tick %% 600 < 60 then b.s.pollute({0, 24}, a.dose) for x = -24, 24, 16 do b.s.pollute({x, -a.len + 20}, a.dose / 20) end end
  local new, near, groups = {}, 0, {}
  for _, u in pairs(b.s.find_entities_filtered{type = 'unit', force = 'enemy', area = {{-40, -45}, {40, 60}}}) do near = near + 1
    if not b.seen[u.unit_number] then b.seen[u.unit_number] = true new[u.name] = (new[u.name] or 0) + 1
      local g = u.commandable and u.commandable.parent_group if g then groups[tostring(g.unique_id)] = #g.members end end end
  if next(new) then b.log[#b.log + 1] = {t = game.tick, new = new, groups = groups} end
  out[id] = near
end rcon.print(helpers.table_to_json(out))"""


def arrivals(log):
    """[{start, end, half (s in which the middle half came), mix, groups, n}]: arrivals with no more than 10 quiet seconds between them."""
    waves = []
    for e in log:
        if not waves or e["t"] - waves[-1]["end"] > 600: waves.append({"start": e["t"], "end": e["t"], "mix": {}, "groups": {}, "at": []})
        w = waves[-1]; w["end"] = e["t"]
        for k, v in e["new"].items(): w["mix"][k] = w["mix"].get(k, 0) + v
        w["at"] += [e["t"]] * sum(e["new"].values())
        w["groups"].update(dict(e["groups"]) if e["groups"] else {})
    for w in waves:
        at = w.pop("at"); w["n"] = len(at); w["half"] = (at[len(at) * 3 // 4] - at[len(at) // 4]) / 60
    return waves


def spawned(args):
    """A wave as the study sends it, watched at the same line."""
    d, stage, evo, seed, n, length, m = args
    with Oracle(name="spawned", research="none") as o:
        c = case(d, n, evo, stage, seed=seed, len=length, mix=m)
        _lua(o, NEW, [{**{k: c[k] for k in ("w", "len", "ents", "evo", "stage", "ammo", "fluid", "research")}, "id": "c0"}])
        _lua(o, SPAWN, {"c0": units(c)})
        o._send("local b = storage.bench.c0 b.seen = {} b.log = {} rcon.print(1)")
        for _ in range(180):
            _tick(o, STEP); _lua(o, WATCH, {"len": length, "dose": 0.001})
            o._send(TICK % 300)
        log = json.loads(o._send("rcon.print(helpers.table_to_json(storage.bench.c0.log))")) or []
        got = json.loads(_lua(o, READ, ["c0"]))["c0"]
    return dict(stage=stage, seed=seed, n=n, len=length, waves=arrivals(log), row=row(c, got, 0))


def nests(args):
    d, stage, evo, seed, n, dose, minutes = args
    L = 140
    with Oracle(name="nests", research="none") as o:
        c = case(d, 1, evo, stage, seed=seed, len=L)
        _lua(o, NEW, [{**{k: c[k] for k in ("w", "len", "ents", "evo", "stage", "ammo", "fluid", "research")}, "id": "c0"}])
        _lua(o, NESTS, {"seed": seed * 9973 + 11, "nests": n, "len": L})
        t0 = int(o._send("storage.fk_waves[storage.bench.c0.s.index].from = game.tick rcon.print(game.tick)"))
        for _ in range(int(minutes * 60)):
            _tick(o, STEP)
            _lua(o, WATCH, {"len": L, "dose": dose})
        log = json.loads(o._send("rcon.print(helpers.table_to_json(storage.bench.c0.log))")) or []
        got = json.loads(_lua(o, READ, ["c0"]))["c0"]
    waves = arrivals(log)
    for w, nx in zip(waves, waves[1:] + [{"start": 1e9}]):
        fell = [r[0] for r in got["lost"] if w["start"] <= t0 + r[3] < nx["start"]]
        w["lost"] = {k: fell.count(k) for k in sorted(set(fell))}
    lost = {}
    for r in got["lost"]: lost.setdefault(r[0], []).append(r[3])
    return dict(design=d[0], stage=stage, evo=evo, seed=seed, nests=n, minutes=minutes, waves=waves, end=int(log[-1]["t"]) if log else 0,
                killed=got["killed"], lost={k: len(v) for k, v in lost.items()}, hurt=got["hurt"], mags=got["mags"])



def pair(args):
    """The first real attack on a design, then the same number and mix spawned, three seeds. -> (real wave, [spawned rows])."""
    d, stage, seed = args
    real = nests((d, stage, STAGES[stage]["evo"], seed, 16, 3000, 3.7))
    w = max(real["waves"][:1], key=lambda w: w["n"], default=None)
    if not w: return d[0], stage, seed, None, []
    m = {k: v / w["n"] for k, v in w["mix"].items()}
    rows, _ = one_game(([case(d, w["n"], STAGES[stage]["evo"], stage, seed=seed * 10 + k, len=140, mix=m) for k in range(3)], 7200))
    return d[0], stage, seed, w, rows


if __name__ == "__main__":
    ds = [design(), design("solid:2", 3, (("gun", 4), ("flame", 12)))]
    jobs = [(d, st, seed) for d in ds for st in ("green", "black", "blue", "yellow") for seed in (1, 2, 3)]
    with ProcessPoolExecutor(4) as ex, open(os.path.join(HERE, "results", "real.jsonl"), "w") as f:
        for name, st, seed, w, rows in ex.map(pair, jobs):
            if not w: print(name, st, seed, "no attack in the time"); continue
            f.write(json.dumps(dict(design=name, stage=st, seed=seed, real=w, spawned=rows)) + "\n")
            tl = lambda l: (sum(v for k, v in l.items() if "turret" in k), l.get("stone-wall", 0))
            print(f"{name:36} {st:7}{w['n']:4} real: turrets, walls lost {tl(w['lost'])}  spawned {[tl(r['lost']) for r in rows]}", flush=True)
