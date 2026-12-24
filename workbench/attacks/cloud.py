"""Where pollution goes on the map of the toolkit's kickoff: a steady source at the start, for hours, and the game's own books of who took it up.
Beside it the evolution it brings and how many biters come. One game a rate. python3.12 cloud.py HOURS RATE[@SEED] ... (pollution a minute; another map)"""
import json, os, sys, time
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
os.environ.setdefault("FK_FACTORIO", os.path.expanduser("~/factorio-2.1.28/factorio/bin/x64/factorio"))
from fk.oracle.oracle import Oracle
from fk.planner import game as planner

HERE = os.path.dirname(os.path.abspath(__file__))
SECONDS = 20                    # between two looks

START = """local gen = helpers.json_to_table(%s)
local ms = game.map_settings ms.pollution.enabled = true ms.enemy_evolution.enabled = true ms.enemy_expansion.enabled = false
local base = prototypes.space_location.nauvis.map_gen_settings 
local function over(into, from) for k, v in pairs(from) do if type(v) == 'table' and type(into[k]) == 'table' and #v == 0 then over(into[k], v) else into[k] = v end end end
over(base, gen)
local s = game.create_surface('cloud', base) s.peaceful_mode = false s.no_enemies_mode = false s.always_day = true
s.request_to_generate_chunks({0, 0}, 3) s.force_generate_chunk_requests()
for i = 0, 8 do local e = s.create_entity{name = 'assembling-machine-1', position = s.find_non_colliding_position('assembling-machine-1', {(i %% 3 - 1) * 20, (math.floor(i / 3) - 1) * 20}, 30, 1), force = 'player'} e.destructible = false end
local e = ms.enemy_evolution
rcon.print(helpers.table_to_json{nests = s.count_entities_filtered{type = 'unit-spawner'}, time = e.time_factor, pollution = e.pollution_factor, destroy = e.destroy_factor})"""
GROW = """local s = game.surfaces.cloud for _, c in ipairs(helpers.json_to_table(%s)) do s.request_to_generate_chunks({c[1] * 32 + 16, c[2] * 32 + 16}, 0) end s.force_generate_chunk_requests() rcon.print(s.count_entities_filtered{type = 'unit-spawner'})"""
CHUNKS = 20                     # the map is made this far out before the first cloud
STEP = """local s, R = game.surfaces.cloud, %g
for x = -2, 2 do for y = -2, 2 do s.pollute({x * 32 + 16, y * 32 + 16}, R / 25) end end
local came = {} for _, u in pairs(s.find_entities_filtered{type = 'unit', force = 'enemy', position = {0, 0}, radius = 110}) do came[u.name] = (came[u.name] or 0) + 1 u.destroy() end
local st = game.get_pollution_statistics(s)
rcon.print(helpers.table_to_json{came = came, taken = st.output_counts, made = st.input_counts, evo = game.forces.enemy.get_evolution_factor(s), cloud = s.get_total_pollution and s.get_total_pollution() or 0})"""


def one(a):
    rate, seed, hours = a
    gen = json.load(open(planner.KIT_MAP_GEN))
    if seed: gen['seed'] = seed
    out, t0 = [], time.time()
    with Oracle(name=f"cloud{rate:g}-{seed}", research="none") as o:
        info = json.loads(o._send(START % ("[==[" + json.dumps(gen) + "]==]")))
        ring = sorted(((x, y) for x in range(-CHUNKS, CHUNKS) for y in range(-CHUNKS, CHUNKS)), key=lambda c: max(map(abs, c)))
        for i in range(0, len(ring), 60):
            info["nests"] = int(o._send(GROW % ("[==[" + json.dumps(ring[i:i + 60]) + "]==]")))
        t1 = time.time() - t0
        came, parties, last = {}, [], 0          # a party: those that arrive without a look between them
        for i in range(int(hours * 3600 / SECONDS)):
            r = json.loads(o._send(STEP % (rate * SECONDS / 60)))
            for k, v in (r["came"] or {}).items(): came[k] = came.get(k, 0) + v
            n = sum((r["came"] or {}).values())
            if n and last: parties[-1] += n
            elif n: parties.append(n)
            last = n
            if i % 15 == 0:
                nests = sum(v for k, v in r["taken"].items() if "spawner" in k)
                out.append(dict(rate=rate, seed=seed, minutes=round(i * SECONDS / 60, 1), made=round(rate * SECONDS / 60 * (i + 1)), nests=round(nests), rest=round(sum(r["taken"].values()) - nests), evo=round(r["evo"], 4), came=dict(came), parties=parties))
                parties, last = [], 0
            o._run(SECONDS * 60, o.tick())
    return {**info, 'map': round(t1)}, out, time.time() - t0


if __name__ == "__main__":
    hours, rates = float(sys.argv[1]), [(float(x.partition('@')[0]), int(x.partition('@')[2] or 0)) for x in sys.argv[2:]]
    with ProcessPoolExecutor(4) as ex:
        for info, rows, secs in ex.map(one, [(r, s, hours) for r, s in rates]):
            print(info, f"{secs:.0f} s", rows[-1], flush=True)
            with open(os.path.join(HERE, "cloud.jsonl"), "a") as f:
                for r in rows: f.write(json.dumps(r) + "\n")
