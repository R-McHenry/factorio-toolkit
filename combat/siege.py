"""Wave after wave on one wall, with robots that mend it or without: siege.py [STAGE ...]. Waves of one size, a minute from the end of one to the start of the next.

With robots: two roboports 10 and 12 tiles behind the front, 60 construction robots, and a chest with everything the wall is made of
and repair packs. What falls leaves a ghost, as after the first construction robot research. What the robots took from the chest is the price of the siege."""
import sys
from bench import *
from bench import _lua, _tick
from designs import design

ROBOTS = """local a = helpers.json_to_table(%s) local b = storage.bench[a.id] local s, f = b.s, b.f
f.technologies['construction-robotics'].researched = true f.create_ghost_on_entity_death = true
b.chests = {}
for _, x in ipairs{-14, 14} do
  local r = s.create_entity{name = 'roboport', position = {x, a.y}, force = f} r.insert{name = 'construction-robot', count = a.each}
  local c = s.create_entity{name = 'passive-provider-chest', position = {x + 3.5, a.y + 0.5}, force = f}
  for item, n in pairs(a.stock) do c.insert{name = item, count = n} end
  b.chests[#b.chests + 1] = c end
b.stock = {} for _, c in pairs(b.chests) do for item in pairs(a.stock) do b.stock[item] = (b.stock[item] or 0) + c.get_item_count(item) end end
rcon.print(1)"""
# new turrets and mines join those that are fed and counted; what is left of the stock
JOIN = """local b = storage.bench[%s] b.turrets = {} local n = {}
for _, e in pairs(b.s.find_entities_filtered{force = b.f, type = {'ammo-turret', 'fluid-turret', 'electric-turret'}}) do b.turrets[#b.turrets + 1] = e end
for _, e in pairs(b.s.find_entities_filtered{force = b.f}) do n[e.name] = (n[e.name] or 0) + 1 end
local used = {} for item, k in pairs(b.stock or {}) do local h = 0 for _, c in pairs(b.chests) do if c.valid then h = h + c.get_item_count(item) end end used[item] = k - h end
local bots = 0 local port = b.s.find_entities_filtered{name = 'roboport', force = b.f}[1] if port and port.logistic_network then bots = port.logistic_network.all_construction_robots end
rcon.print(helpers.table_to_json{stand = n, used = used, mags = b.used, robots = bots})"""


# robots kept at home: out of the ports when a wave is sent, back when it is dead (the game's own switch for that was not looked for)
HOME = """local b = storage.bench.c0 b.home = 0 for _, e in pairs(b.s.find_entities_filtered{name = 'roboport'}) do
  b.home = b.home + e.get_inventory(defines.inventory.roboport_robot).remove{name = 'construction-robot', count = 1000} end rcon.print(b.home)"""
OUT = """local b = storage.bench.c0 for _, e in pairs(b.s.find_entities_filtered{name = 'roboport'}) do
  if b.home > 0 then b.home = b.home - e.insert{name = 'construction-robot', count = math.min(b.home, 100)} end end rcon.print(b.home)"""


def siege(args):
    d, stage, size, count, robots, seed, rest, *calm = args         # calm: no robot leaves while a wave is alive and for so many seconds after
    c = case(d, size, STAGES[stage]["evo"], stage, seed=seed)
    placed = {}
    for e in c["ents"]: placed[e[0]] = placed.get(e[0], 0) + 1
    with Oracle(name="siege", research="none") as o:
        bad = _lua(o, NEW, [{**{k: c[k] for k in KEYS if c.get(k) is not None}, "id": "c0"}])
        assert json.loads(bad) == {} or json.loads(bad) == [], bad
        if robots: _lua(o, ROBOTS, {"id": "c0", "y": 18, "each": 30 if robots is True else robots // 2, "stock": {**{k: 200 for k in placed}, **({"land-mine": 1000} if "land-mine" in placed else {}), "repair-pack": 100}})
        _tick(o, STEP)
        out = []
        for k in range(count):
            _lua(o, SPAWN, {"c0": units({**c, "seed": seed + 1000 * k})})
            if calm: o._send(HOME)
            for t in range(75):
                _tick(o, STEP); now = json.loads(o._send(TICK % 300))["c0"]
                o._send(JOIN % "'c0'") if robots else None
                if not now[0] or now[1]: break
            ok = not now[0] and not now[1]
            for _ in range(calm[0] if calm else 0): _tick(o, STEP); o._send(TICK % 300)
            if calm: o._send(OUT)
            j = json.loads(o._send(JOIN % "'c0'"))
            out.append(dict(wave=k + 1, held=ok, secs=t + 1, gone={n: v - j["stand"].get(n, 0) for n, v in placed.items() if v != j["stand"].get(n, 0)}, mags=j["mags"], used=j["used"], robots=j["robots"]))
            if not ok: break
            for _ in range(rest - (calm[0] if calm else 0)):
                _tick(o, STEP); o._send(TICK % 300); o._send(JOIN % "'c0'")
    return dict(name=d[0], stage=stage, size=size, robots=robots, seed=seed, rest=rest, calm=calm[0] if calm else None, waves=out, stood=sum(w["held"] for w in out))


if __name__ == "__main__":
    f, g, l = (lambda p: ("flame", p)), (lambda p: ("gun", p)), (lambda p: ("laser", p))
    size = {"black": 200, "blue": 200, "yellow": 100}
    jobs = []
    for st in sys.argv[1:] or ["black", "blue", "yellow"]:
        ds = [design("solid:1", 2, (g(2), g(2))), design("solid:1", 2, (f(8), g(4))), design("solid:1", 2, (g(4),), mines=4), design("none", 0, (f(8), g(4)))]
        jobs += [(d, st, size[st], 10, r, s, 45) for d in ds for r in (False, True) for s in (1, 2)]
    with ProcessPoolExecutor(4) as ex:
        for r in ex.map(siege, jobs):
            save([r], "siege")
            w = r["waves"][-1]
            print(f"{r['stage']:7}{r['name']:34}{r['size']:4} {'robots' if r['robots'] else 'alone '} seed {r['seed']}: stood {r['stood']}/10  gone at the end {w['gone']}  used {({k: v for k, v in dict(w['used'] or {}).items() if v})}", flush=True)
