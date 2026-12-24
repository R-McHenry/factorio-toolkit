"""What notices an attack: a tank on the wall's own oil, an accumulator (one solar panel) behind a laser turret of its own, a gun turret's magazines, all in the same fights.

Every 10 ticks each is read as a circuit would read it, in whole numbers, beside what the enemy does. -> results/detect.jsonl"""
import sys
from bench import *
from bench import _lua, _tick
from designs import design
from distance import spread

RIG = """local a = helpers.json_to_table(%s) local b = storage.bench.c0 local s, f = b.s, b.f
local keep = {} b.flames = {} for _, t in pairs(b.turrets) do if t.type == 'fluid-turret' then b.flames[#b.flames + 1] = t else keep[#keep + 1] = t end end b.turrets = keep
-- the pipe through the flamethrowers, a tank at its end, the oil let into the tank
for x = -31.5, 31.5 do local p = {x, 2.5} if s.can_place_entity{name = 'pipe', position = p, force = f} then s.create_entity{name = 'pipe', position = p, force = f} end end
for y = 3, 6 do s.create_entity{name = 'pipe', position = {-31.5, y + 0.5}, force = f} end
b.tank = s.create_entity{name = 'storage-tank', position = {-30.5, 8.5}, force = f}
for _ = 1, 60 do b.tank.insert_fluid{name = 'crude-oil', amount = 25000} end
-- a laser turret in the middle on a network of its own: a pole, an accumulator, a solar panel (it is always day)
s.destroy_global_electric_network()
b.dl = s.create_entity{name = 'laser-turret', position = {0, a.ly}, force = f}
s.create_entity{name = 'medium-electric-pole', position = {1.5, a.ly + 0.5}, force = f}
b.acc = s.create_entity{name = 'accumulator', position = {3, a.ly}, force = f} b.acc.energy = 5e6
s.create_entity{name = 'solar-panel', position = {1.5, a.ly + 2.5}, force = f}
b.log = {} b.last = b.tank.get_fluid_count()
rcon.print(helpers.table_to_json{tank = b.tank.get_fluid_count(), fl = b.flames[1].get_fluid_count(), fls = b.flames[#b.flames].get_fluid_count()})"""

# before the guns are fed again: what a wire would say, and what is so
LOG = """local b = storage.bench.c0 local low, sum = 99, 0
for _, t in pairs(b.turrets) do if t.valid then local n = t.get_inventory(defines.inventory.turret_ammo).get_item_count(b.ammo[t.name]) low = math.min(low, n) sum = sum + n end end
local k = 0 for _, v in pairs(storage.fk_waves[b.s.index].killed) do k = k + v end
b.log[#b.log + 1] = {game.tick, b.tank.valid and math.floor(b.tank.get_fluid_count()) or -1, b.acc.valid and math.floor(b.acc.energy / 5e4) or -1, low, sum, k, b.s.count_entities_filtered{type = 'unit', force = 'enemy'}}
local oil = %g if b.tank.valid and oil > 0 then b.tank.insert_fluid{name = 'crude-oil', amount = oil} end rcon.print(1)"""


def watch(a):
    """One wave. ``oil``: units a second let in. -> what each said, and when the enemy first fell and last."""
    d, stage, n, oil, seed, ly, tag = a
    c = case(d, n, STAGES[stage]["evo"], stage, seed=seed, len=130)
    with Oracle(name="detect", research="none") as o:
        _lua(o, NEW, [{**{k: c[k] for k in KEYS if c.get(k) is not None}, "id": "c0"}])
        full = json.loads(_lua(o, RIG, {"ly": ly}))
        for _ in range(20): o._send("local b = storage.bench.c0 b.tank.insert_fluid{name = 'crude-oil', amount = 25000} b.acc.energy = 5e6 rcon.print(1)"); _tick(o, 10)
        o._send(TICK % 300)
        for _ in range(30): o._send(LOG % (oil / 6)); _tick(o, 10)
        _lua(o, SPAWN, {"c0": units(c)}); t0 = o.tick()
        for i in range(60 * 6):
            _tick(o, 10); o._send(LOG % (oil / 6))
            if i % 6 == 5: o._send(TICK % 300)
        log = json.loads(o._send("rcon.print(helpers.table_to_json(storage.bench.c0.log))"))
    before = [r for r in log if r[0] <= t0]; base = [min(r[j] for r in before) for j in range(7)]
    T = lambda r: round((r[0] - t0) / 60, 1)                                                       # noqa: E731
    after = [r for r in log if r[0] > t0]
    out = dict(tag=tag, name=d[0], stage=stage, n=n, oil=oil, seed=seed, full=full, left=after[-1][6], first=next((T(r) for r in after if r[5]), None),
               last=max((T(b) for a_, b in zip(after, after[1:]) if b[5] > a_[5]), default=None))
    for j, nm in ((1, "tank"), (2, "charge"), (3, "gun")):
        falls = [T(y) for x, y in zip(after, after[1:]) if y[j] < x[j]]
        out[nm] = dict(first=next((T(r) for r in after if r[j] < base[j]), None), deepest=base[j] - min(r[j] for r in after), lastfall=falls[-1] if falls else None,
                       back=next((T(r) for r in after if falls and T(r) >= falls[-1] and r[j] >= base[j]), None))
    return out


if __name__ == "__main__":
    F = (("flame", 8, 0), ("gun", 4, 0))
    W = {"stone at 6": spread(6, F), "stone at 15": spread(15, F, "solid:2"), "mined": spread(6, F, mines=4)}
    J = [(W[k], st, n, oil, 1, ly, k + (" laser ahead" if ly < 0 else "")) for k in W for st in ("black", "yellow") for n in (5, 200) for oil, ly in ((0, 8), (20, -3))]
    with ProcessPoolExecutor(4) as ex:
        for r in ex.map(watch, J):
            save([r], "detect")
            p = lambda q: f"{str(q['first']):>5} -{q['deepest']:<4} last {str(q['lastfall']):>5} back {str(q['back']):>5}"   # noqa: E731
            print(f"{r['tag']:12}{r['stage']:7}{r['n']:4} oil {r['oil']:3} | killed {r['first']}..{r['last']} left {r['left']} | tank {p(r['tank'])} | charge {p(r['charge'])} | gun {p(r['gun'])}", flush=True)
