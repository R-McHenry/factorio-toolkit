"""The study's bench: many cases at once in one private game, each on a surface of its own.

A wall holds when every enemy is dead within 75 seconds and nothing of the base has fallen: longer than that, and spitters
stand in a hole where no gun is left. A case is a corridor of land with the void on both sides, so that a wave cannot walk round. The defence stands at its middle
(y >= 0 is the defended side), six assembling machines stand 24 tiles behind the front as the base, and the wave comes from the
north. Turrets are fed by hand once a second, as an inserter or a pipe would; power is there for the asking and is metered.

    cases = [case(design, n=50, evo=0.4, stage="black", seed=1), ...]
    rows = run(cases)            # spread over the machine's cores, one game each
"""
import json, math, os, random, sys, time
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("FK_FACTORIO", os.path.expanduser("~/factorio-2.1.28/factorio/bin/x64/factorio"))
from fk.oracle.oracle import Oracle

HERE = os.path.dirname(os.path.abspath(__file__))
STEP = 60
KEYS = ("w", "len", "ents", "evo", "stage", "ammo", "fluid", "research", "land", "goal")
#: what each stage of a run has researched, and the ammunition it shoots
STAGES = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "stages.json")))

NEW = """local C = helpers.json_to_table(%s)
storage.fk_waves = storage.fk_waves or {} storage.bench = storage.bench or {}
local out = {}
for _, c in ipairs(C) do
  local W, L, B = (c.land and c.land[1] or c.w) / 2, c.len, 48
  local s = game.create_surface(c.id, {width = 2 * W, height = 2 * L, default_enable_all_autoplace_controls = false,
    autoplace_settings = {entity = {treat_missing_as_default = false, settings = {}}, decorative = {treat_missing_as_default = false, settings = {}}}, cliff_settings = {richness = 0}})
  s.generate_with_lab_tiles = true s.always_day = true s.peaceful_mode = false s.no_enemies_mode = false
  s.request_to_generate_chunks({0, 0}, math.ceil(math.max(L, W) / 32) + 1) s.force_generate_chunk_requests()
  local f = game.forces[c.stage]
  if not f then f = game.create_force(c.stage)
    local function get(t) for _, p in pairs(t.prerequisites) do if not p.researched then get(p) end end t.researched = true end
    for _, t in ipairs(c.research) do get(f.technologies[t]) end end
  s.create_global_electric_network()
  s.create_entity{name = 'electric-energy-interface', position = {0, B - 4}, force = f}.destroy()
  local eei = s.create_entity{name = 'electric-energy-interface', position = {W - 3, B - 3}, force = f}
  eei.power_production = 1e9 eei.electric_buffer_size = 1e10 eei.energy = 1e10 eei.destructible = false
  game.forces.enemy.set_evolution_factor(c.evo, s)
  local b = {s = s, f = f, turrets = {}, all = {}, eei = eei, used = 0, oil = 0, hp = 0, ammo = c.ammo, fluid = c.fluid, goal = c.goal or {0, 24}, units = {}, bad = 0}
  for _, e in ipairs(c.ents) do
    local x = s.create_entity{name = e[1], position = {e[2], e[3]}, direction = e[4] or 0, force = f, raise_built = false}
    if x then b.all[#b.all + 1] = x
      if x.type == 'ammo-turret' or x.type == 'fluid-turret' or x.type == 'electric-turret' then b.turrets[#b.turrets + 1] = x end
      if x.type == 'land-mine' then x.timeout = 0 end
    else b.bad = b.bad + 1 end
  end
  for i = 0, 5 do s.create_entity{name = 'assembling-machine-1', position = c.goal and {c.goal[1] + (i %% 3 - 1) * 4 + 0.5, c.goal[2] + (i < 3 and -2 or 2) + 0.5} or {(i - 2.5) * c.w / 6.5, 24.5}, force = f} end
  storage.bench[c.id] = b
  storage.fk_waves[s.index] = {killed = {}, lost = {}, from = game.tick}
  if b.bad > 0 then out[#out + 1] = {c.id, b.bad} end
end
rcon.print(helpers.table_to_json(out))"""

FEED = """
local function feed(b)
  for _, t in pairs(b.turrets) do if t.valid then
    if t.type == 'ammo-turret' then
      local inv = t.get_inventory(defines.inventory.turret_ammo)
      local name = b.ammo[t.name]
      local short = 10 - inv.get_item_count(name)
      if short > 0 then b.used = b.used + inv.insert{name = name, count = short} end
    elseif t.type == 'fluid-turret' then
      b.oil = b.oil + t.insert_fluid{name = b.fluid, amount = 200}
    end
  end end
end
local function send(b, list)
  for i = 1, #list, 200 do
    local g = b.s.create_unit_group{position = list[i].position, force = 'enemy'}
    for j = i, math.min(i + 199, #list) do g.add_member(list[j]) end
    g.set_command{type = defines.command.attack_area, destination = b.goal, radius = 16, distraction = defines.distraction.by_enemy}
    g.start_moving()
  end
end
"""
# units as they come: {name, x, y}; the group walks as a group of the game does
SPAWN = FEED + """local C = helpers.json_to_table(%s)
for id, units in pairs(C) do local b = storage.bench[id] local made = {}
  for _, u in ipairs(units) do
    local p = b.s.find_non_colliding_position(u[1], {u[2], u[3]}, 30, 0.5)
    local e = p and b.s.create_entity{name = u[1], position = p, force = 'enemy'}
    if e then made[#made + 1] = e end end
  feed(b) b.first = b.first or {b.used, b.oil} b.kwh = b.s.global_electric_network_statistics
  local w = storage.fk_waves[b.s.index] w.from = game.tick b.sent = (b.sent or 0) + #made
  send(b, made) b.stray = {}
end rcon.print(1)"""

# feed, and take in hand the units whose group has broken up: they go on to the base, as those of an attack do
TICK = FEED + """local out = {}
for id, b in pairs(storage.bench) do if not b.done then
  feed(b)
  local alive, stray = 0, {}
  for _, u in pairs(b.s.find_entities_filtered{type = 'unit', force = 'enemy'}) do
    alive = alive + 1
    if not (u.commandable and u.commandable.parent_group) and not (u.commandable and u.commandable.has_command and b.stray[u.unit_number]) then
      stray[#stray + 1] = u end
  end
  if game.tick %% %d < 60 then for _, u in pairs(stray) do b.stray[u.unit_number] = true
    u.commandable.set_command{type = defines.command.attack_area, destination = b.goal, radius = 16, distraction = defines.distraction.by_enemy} end end
  local hit = 0 for _, l in pairs(storage.fk_waves[b.s.index].lost) do if l[1] == 'assembling-machine-1' then hit = 1 end end
  local up = #b.turrets == 0 for _, t in pairs(b.turrets) do up = up or t.valid end if not up then hit = 1 end
  out[id] = {alive, hit}
end end rcon.print(helpers.table_to_json(out))"""

READ = """local out = {}
for _, id in ipairs(helpers.json_to_table(%s)) do local b = storage.bench[id] b.done = true
  local w = storage.fk_waves[b.s.index]
  local hurt, left, laser = 0, 0, 0
  for _, e in pairs(b.all) do if e.valid and e.health then hurt = hurt + e.max_health - e.health end end
  for _, t in pairs(b.turrets) do if t.valid and t.type == 'ammo-turret' then left = left + 10 - t.get_inventory(defines.inventory.turret_ammo).get_item_count(b.ammo[t.name]) end end
  local st = b.s.global_electric_network_statistics
  local j = 0 for k, v in pairs(st.input_counts) do j = j + v end
  out[id] = {killed = w.killed, lost = w.lost, sent = b.sent, last = w.last and w.last - w.from, hurt = hurt, mags = b.used - b.first[1] + left, oil = b.oil - b.first[2], J = j}
  storage.fk_waves[b.s.index] = nil storage.bench[id] = nil
  game.delete_surface(b.s)
end rcon.print(helpers.table_to_json(out))"""

TABLES = {k: v for k, v in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "facts.json")))["units"].items() if k.endswith("-spawner")}


def weights(spawner, evo):
    """{unit: chance} of one spawner at this evolution, from the game's own table (straight lines between its points)."""
    out = {}
    for u, pts in TABLES[spawner].items():
        w = pts[0][1] if evo >= pts[0][0] else 0
        for (a, wa), (b, wb) in zip(pts, pts[1:]):
            if a <= evo <= b: w = wa + (wb - wa) * (evo - a) / (b - a)
        if evo > pts[-1][0]: w = pts[-1][1]
        if evo < pts[0][0]: w = 0
        if w > 0: out[u] = w
    t = sum(out.values())
    return {u: w / t for u, w in out.items()}


def mix(evo, spitters=0.5):
    out = {}
    for s, share in (("biter-spawner", 1 - spitters), ("spitter-spawner", spitters)):
        for u, w in weights(s, evo).items(): out[u] = out.get(u, 0) + share * w
    return out


def units(c):
    """The wave of a case: drawn from the mix, spread over a blob whose middle the seed moves."""
    r = random.Random(c["seed"] * 7919 + c["n"])
    m = c["mix"] or mix(c["evo"])
    names = r.choices(sorted(m), [m[k] for k in sorted(m)], k=c["n"])
    R = 3 + 0.9 * math.sqrt(c["n"])
    cx = r.uniform(-0.25, 0.25) * c["w"]
    if c.get("start"):                                  # the middle of the blob, given; the seed moves it by 8 tiles at most
        cx, cy = c["start"][0] + r.uniform(-8, 8), c["start"][1] + r.uniform(-8, 8)
        out = []
        for u in names:
            a, q = r.uniform(0, 2 * math.pi), R * math.sqrt(r.random())
            out.append([u, round(cx + q * math.cos(a), 2), round(cy + q * math.sin(a), 2)])
        return out
    out = []
    for u in names:
        a, q = r.uniform(0, 2 * math.pi), R * math.sqrt(r.random())
        x = max(-c["w"] / 2 + 2, min(c["w"] / 2 - 2, cx + q * math.cos(a)))
        out.append([u, round(x, 2), round(-c["len"] + 4 + R + q * math.sin(a), 2)])
    return out


def case(design, n, evo, stage, seed=1, w=64, len=90, mix=None, ammo=None, fluid="crude-oil", waves=1, land=None, start=None, goal=None, **tag):
    """``design``: (name, [[entity, x, y, direction], ...])."""
    st = STAGES[stage]
    return dict(name=design[0], ents=design[1], n=n, evo=evo, stage=stage, seed=seed, w=w, len=len, mix=mix, ammo={**st["ammo"], **(ammo or {})},
                fluid=fluid, waves=waves, land=land, start=start, goal=goal, research=st["research"], tag=tag)


def _lua(o, text, data):
    s = json.dumps(data)
    return o._send(text % ("[==[" + s + "]==]"))


def one_game(args):
    cases, limit = args
    t0 = time.time()
    rows = []
    with Oracle(name="combat", research="none") as o:
        ids = {f"c{i}": c for i, c in enumerate(cases)}
        for i, c in ids.items():
            bad = _lua(o, NEW, [{**{k: c[k] for k in KEYS if c.get(k) is not None}, "id": i}])
            if json.loads(bad): raise SystemExit(f"{c['name']}: {bad} entities could not be placed")
        _tick(o, STEP)
        for i, c in ids.items(): _lua(o, SPAWN, {i: units(c)})
        live, t, wave = dict(ids), 0, {i: 1 for i in ids}
        while live:
            _tick(o, STEP); t += STEP
            now = json.loads(o._send(TICK % 300))
            alive = {i: v[0] for i, v in now.items()}
            over = []
            for i in live:
                hit = now[i][1]
                if alive[i] and t < limit * wave[i] and not hit: continue
                if wave[i] < live[i]["waves"] and not alive[i] and not hit:
                    wave[i] += 1
                    _lua(o, SPAWN, {i: units({**live[i], "seed": live[i]["seed"] + 1000 * wave[i]})})
                    continue
                over.append(i)
            if over:
                got = _lua(o, READ, over)
                for i, g in json.loads(got).items():
                    c = live.pop(i)
                    rows.append(row(c, g, alive.get(i, 0)))
    return rows, time.time() - t0


def _tick(o, n):
    now = o.tick()
    o._run(n, now)


def row(c, g, alive):
    lost, first = {}, {}
    for n, x, y, t, by in g["lost"]:
        if n == "land-mine" and not by: pass
        lost[n] = lost.get(n, 0) + 1
        first.setdefault(n, round(t / 60, 1))
    base = lost.pop("assembling-machine-1", 0)
    placed = {}
    for e in c["ents"]: placed[e[0]] = placed.get(e[0], 0) + 1
    return dict(name=c["name"], n=c["n"], evo=c["evo"], stage=c["stage"], seed=c["seed"], w=c["w"], waves=c["waves"], **c["tag"],
                sent=g["sent"], killed=sum(dict(g["killed"] or {}).values()), alive=alive, base=base, lost=lost, first=first, placed=placed,
                turrets=sum(v for k, v in lost.items() if "turret" in k), hurt=round(g["hurt"]), mags=g["mags"], oil=round(g["oil"]),
                MJ=round(g["J"] / 1e6, 1), secs=round((g["last"] or 0) / 60, 1),
                held=not alive and not base and not (g['sent'] or 0) - sum(dict(g['killed'] or {}).values()))


def run(cases, limit=75 * 60, cores=4, batch=None, say=True):
    """Every case, big waves spread evenly over the games. -> rows, in no order."""
    t0 = time.time()
    order = sorted(cases, key=lambda c: -c["n"])
    k = max(cores, math.ceil(len(cases) / (batch or 1e9)))
    parts = [(order[i::k], limit) for i in range(k) if order[i::k]]
    rows = []
    with ProcessPoolExecutor(cores) as ex:
        for got, secs in ex.map(one_game, parts):
            rows += got
            if say: print(f"  {len(got)} cases in {secs:.0f} s", flush=True)
    if say: print(f"{len(rows)} cases, {sum(r['n'] * r['waves'] for r in rows)} enemies, {time.time() - t0:.0f} s", flush=True)
    return rows


def save(rows, name):
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", name + ".jsonl")
    with open(p, "a") as f:
        for r in rows: f.write(json.dumps(r) + "\n")


def ladder(designs, stage, sizes=(25, 50, 100, 200, 400, 800), seeds=(1, 2, 3), name=None, **kw):
    """Each design against growing waves, until one that no seed survives. -> all rows; saved under ``name`` as they come."""
    live, rows = list(designs), []
    for n in sizes:
        if not live: break
        got = run([case(d, n, kw.get("evo", STAGES[stage]["evo"]), stage, seed=s, **{k: v for k, v in kw.items() if k != "evo"}) for d in live for s in seeds], say=False)
        rows += got
        if name: save(got, name)
        live = [d for d in live if any(r["held"] for r in got if r["name"] == d[0])]
    return rows


def table(rows, sizes=None):
    """A line a design: at each size, how many seeds held, and the turrets and walls lost on average."""
    sizes = sizes or sorted({r["n"] for r in rows})
    names = list(dict.fromkeys(r["name"] for r in rows))
    out = []
    for nm in names:
        cells = []
        for n in sizes:
            g = [r for r in rows if r["name"] == nm and r["n"] == n]
            if not g: cells.append("-"); continue
            h = sum(r["held"] for r in g); k = len(g)
            tl = sum(r["turrets"] for r in g) / k; wl = sum(r["lost"].get("stone-wall", 0) for r in g) / k
            cells.append(f"{h}/{k} {tl:.0f}t {wl:.0f}w" if h else "lost")
        out.append((nm, cells))
    return out


def show(rows, sizes=None):
    sizes = sizes or sorted({r["n"] for r in rows})
    print(f"{'':44}" + "".join(f"{n:>14}" for n in sizes))
    for nm, cells in table(rows, sizes): print(f"{nm:44}" + "".join(f"{c:>14}" for c in cells))
