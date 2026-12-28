"""Step 1 of the robot build: python3.12 keystone/bench/vulc_build_gen.py  (after vulc_works_make.py and vulc_yard_make.py)
-> keystone/bench/vulc_build_s1|s2|s3.fkp, vulc_build_give.lua, vulc_build.plan and the small luas.
s1 the machine works; s2 the yard with one silo, the silo's own maker and three taps into chests; s3 the second silo and the
third fuel segment. Freight comes from home in rockets of one tonne, 32 an hour, into the hub over Vulcanus."""
import os, sys, json, math, collections
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(H)); sys.path.insert(0, ROOT)
from fk.api import *
MOD = os.path.join(ROOT, ".game", "mod"); cat = Catalog.load()
g = read_terrain(os.path.join(ROOT, "keystone", "fields", "vulc_base.ground")); hard = set(g.blocking()) | g.cliffs
files = {n: read_layout(p) for n, p in (("start", os.path.join(MOD, "vulc_start_all.fkp")), ("line", os.path.join(H, "vulc_tung_line.fkp")),
                                        ("works", os.path.join(MOD, "vulc_works.fkp")), ("yard", os.path.join(MOD, "vulc_yard.fkp")))}
ent, wires = {}, []                       # key -> (the .fkp line, layout, entity)
for n in ("start", "line", "works", "yard"):
    path = {"start": os.path.join(MOD, "vulc_start_all.fkp"), "line": os.path.join(H, "vulc_tung_line.fkp"),
            "works": os.path.join(MOD, "vulc_works.fkp"), "yard": os.path.join(MOD, "vulc_yard.fkp")}[n]
    for l in open(path).read().split("\n"):
        f = l.split(" ")
        if f[0] == "e" and f[1] not in ent: ent[f[1]] = (l, files[n], files[n].entities[f[1]], n)
        elif f[0] == "w": wires.append(l)
# the copper wires the game strings between these poles when all is pasted at once (vulc_build_wires.plan): robots that
# revive ghosts string only what the file lists, so every one of them is listed
at = {}
for k, v in ent.items():
    if v[2].name.endswith("electric-pole"):
        c = set(v[1].cells(cat, v[2])); at[(sum(a for a, b in c) / len(c) + .5, sum(b for a, b in c) / len(c) + .5)] = k
have_w = {frozenset(w.split(" ")[3:5]) for w in wires}
lost = 0
for l in open(os.path.join(H, "vulc_build_wires.txt")).read().split():
    a, b, c, d = map(float, l.split(",")); p, q = at.get((a, b)), at.get((c, d))
    if p is None or q is None: lost += 1; continue
    if frozenset((p, q)) not in have_w: have_w.add(frozenset((p, q))); wires.append(f"w 0 copper {p} {q}")
print("wires", len(have_w), "of the game's, ends not found", lost)
wires = sorted(set(wires))
standing = {k for k, v in ent.items() if v[3] in ("start", "line")}
def cells_of(k): _, lay, e, _n = ent[k]; return set(lay.cells(cat, e))
occ = set()
for k in ent: occ |= cells_of(k)
stage = {}
for k, v in ent.items():
    if k in standing: continue
    stage[k] = 1 if v[3] == "works" else (3 if k.startswith(("y_silos/1/", "y_fuelc/")) else 2)

# -- what is made on the spot for the yard: the silos (ten tonnes each: no rocket lifts one), from concrete and steel tapped
# off the works' belts and processing units off the yard's, by hands into chests; only pipe and electric engines fly for them
extra, extra_w = [], []
def add(name, c, stage_n, attr=""):
    key = f"x_{name}_{len(extra)}"; cs = set(cat.cells(name, c, 0))
    assert not cs & (occ | hard), (name, c, sorted(cs & (occ | hard))[:3])
    occ.update(cs); extra.append((key, name, c, stage_n, f"e {key} {name} {c[0]},{c[1]}" + (f" {attr}" if attr else ""))); return key
def request_attr(items):
    return "request_filters='" + json.dumps({"sections": [{"index": 1, "filters": [{"index": i + 1, "name": n, "quality": "normal", "comparator": "=", "count": k} for i, (n, k) in enumerate(items)]}]}, separators=(",", ":")) + "'"
TAPS = {"concrete": ((31, 79), (32, 79), (33, 79), 12), "steel-plate": ((-21, 82), (-22, 82), (-23, 82), 11), "processing-unit": ((148, 184), (148, 185), (148, 186), 2)}
for item, (belt, hand, chest, bar) in TAPS.items():
    d = {(1, 0): "W", (-1, 0): "E", (0, 1): "N", (0, -1): "S"}[(hand[0] - belt[0], hand[1] - belt[1])]   # where the hand takes from
    add("fast-inserter", hand, 2, d)
    add("passive-provider-chest", chest, 2, f"bar={bar}")
def free(c, w, h): return not {(c[0] + i, c[1] + j) for i in range(-1, w + 1) for j in range(-1, h + 1)} & (occ | hard)
x, y = min(((x, y) for x in range(80, 100) for y in range(178, 214) if free((x, y), 7, 3)), key=lambda c: abs(c[0] - 92) + abs(c[1] - 190))
maker = (x, y)
add("requester-chest", (x, y + 1), 2, request_attr([("concrete", 1000), ("steel-plate", 1000), ("processing-unit", 200), ("electric-engine-unit", 200), ("pipe", 100)]))
add("fast-inserter", (x + 1, y + 1), 2, "W")
cx, cy = sorted(cat.cells("assembling-machine-2", (x + 3, y + 1), 0))[-1]
off = (x + 3 - (cx - 1), y + 1 - (cy - 1))               # the anchor that puts the assembler's cells at x+2..x+4
asm = (x + 2 + 2 + (x + 3 - cx) * 0, 0)
anchor = next((a, b) for a in range(x, x + 7) for b in range(y - 1, y + 4) if sorted(cat.cells("assembling-machine-2", (a, b), 0))[0] == (x + 2, y))
add("assembling-machine-2", anchor, 2, "recipe=rocket-silo")
add("fast-inserter", (x + 5, y + 1), 2, "W")
add("passive-provider-chest", (x + 6, y + 1), 2, "bar=1")
# poles for them where none reaches: a medium pole beside, wired to the nearest pole (a chain where far)
poles = {k: v[1].xy(v[2]) for k, v in ent.items() if v[2].name == "medium-electric-pole"}
def powered(c, cs): return any(abs(px - a) <= 3 and abs(py - b) <= 3 for px, py in poles.values() for a, b in cs)
for key, name, c, s, line in list(extra):
    if name not in ("fast-inserter", "assembling-machine-2"): continue
    cs = set(cat.cells(name, c, 0))
    if powered(c, cs): continue
    a, b = min(((a, b) for a in range(c[0] - 4, c[0] + 5) for b in range(c[1] - 4, c[1] + 5) if (a, b) not in occ | hard and any(abs(a - p) <= 3 and abs(b - q) <= 3 for p, q in cs)), key=lambda t: math.dist(t, c))
    k = add("medium-electric-pole", (a, b), 2)
    near = min(poles, key=lambda p: math.dist(poles[p], (a, b)))
    prev, pp = near, poles[near]
    while math.dist(pp, (a, b)) > 8.9:
        d = math.dist(pp, (a, b)); aim = (pp[0] + (a - pp[0]) * 8 / d, pp[1] + (b - pp[1]) * 8 / d)
        m = min(((i, j) for i in range(int(aim[0]) - 5, int(aim[0]) + 6) for j in range(int(aim[1]) - 5, int(aim[1]) + 6) if (i, j) not in occ | hard and math.dist((i, j), pp) <= 8.9 and math.dist((i, j), (a, b)) < d - 2), key=lambda t: math.dist(t, aim))
        k2 = add("medium-electric-pole", m, 2); extra_w.append(f"w 0 copper {prev} {k2}"); prev, pp = k2, m
    extra_w.append(f"w 0 copper {prev} {k}"); poles[k] = (a, b)
for key, name, c, s, line in extra:
    ent[key] = (line, None, None, "extra"); stage[key] = s
wires += extra_w

# -- each stage stands by itself: a pole of it that hangs only on a later stage's poles gets a wire of its own
def pos_of(k):
    line = ent[k][0].split(" "); c = tuple(map(int, line[3].split(",")))
    cs = set(cat.cells(line[2], c, 0)); return (sum(a for a, b in cs) / len(cs) + .5, sum(b for a, b in cs) / len(cs) + .5), line[2]
for n in (1, 2):
    have = standing | {k for k in ent if stage.get(k, 9) <= n}
    P = {k: pos_of(k) for k in have if ent[k][0].split(" ")[2].endswith("electric-pole")}
    adj = collections.defaultdict(set)
    for w in wires:
        a, b = w.split(" ")[3:5]
        if a in have and b in have: adj[a].add(b); adj[b].add(a)
    seen = {k for k in P if k in standing}
    def spread(q):
        while q:
            for y in adj[q.pop()]:
                if y not in seen: seen.add(y); q.append(y)
    spread(list(seen))
    added = 0
    while True:
        lone = [k for k in P if k not in seen]
        if not lone: break
        d, a, b = min((math.dist(P[a][0], P[b][0]), a, b) for a in lone for b in seen if b in P)
        assert d <= 9, ("a pole out of reach in stage", n, a, P[a], d)
        wires.append(f"w 0 copper {b} {a}"); adj[a].add(b); adj[b].add(a); seen.add(a); spread([a]); added += 1
    print("stage", n, "wires added so that it stands alone:", added)

# -- the stage files: a stage's pieces, the standing poles their wires end on, and every wire among the poles listed
head = ["fkp 3 NAME", "area box -512,-320,255,223"] + [f"cover {c}" for c in sorted({k.split('/')[0] for k in ent if k.startswith('+')})]
done = set(standing)
for n in (1, 2, 3):
    mine = [k for k in ent if stage.get(k) == n]
    done |= set(mine)
    ends = set()
    for w in wires:
        a, b = w.split(" ")[3:5]
        if a in done and b in done and (a in mine or b in mine): ends |= {a, b}
    have = set(mine) | ends
    wl = [w for w in wires if set(w.split(" ")[3:5]) <= have]
    el = [ent[k][0] for k in ent if k in have]
    open(os.path.join(H, f"vulc_build_s{n}.fkp"), "w").write("\n".join([head[0].replace("NAME", f"vulc_build_s{n}")] + head[1:] + el + wl) + "\n")
    lay = read_layout(os.path.join(H, f"vulc_build_s{n}.fkp"))
    print("stage", n, "new", len(mine), "of the file's", len(lay.entities))

# -- the freight, in rockets of a tonne
W = {}  # kg
for n, k in {"accumulator": 20, "advanced-circuit": 1, "assembling-machine-2": 20, "big-electric-pole": 20, "big-mining-drill": 50, "chemical-plant": 100,
             "electric-furnace": 20, "electric-engine-unit": 2.5, "electric-mining-drill": 20, "fast-inserter": 20, "fast-splitter": 20, "fast-transport-belt": 10,
             "fast-underground-belt": 20, "foundry": 200, "logistic-robot": 20, "long-handed-inserter": 20, "medium-electric-pole": 20, "oil-refinery": 100,
             "passive-provider-chest": 20, "pipe": 5, "pipe-to-ground": 20, "pumpjack": 50, "requester-chest": 20, "roboport": 100, "solar-panel": 20,
             "steam-turbine": 100, "storage-chest": 20, "storage-tank": 50}.items(): W[n] = k
def name_of(k): return ent[k][0].split(" ")[2]
need = {n: collections.Counter(name_of(k) for k in ent if stage.get(k) == n) for n in (1, 2, 3)}
made = {}
made["yard foundries and drills, by the works"] = {m: need[2].pop(m, 0) + need[3].pop(m, 0) for m in ("foundry", "big-mining-drill")}
made["silos, beside the yard"] = {"rocket-silo": need[2].pop("rocket-silo", 0) + need[3].pop("rocket-silo", 0)}
for n, stock in (("roboport", 1), ):           # what the base's storage holds already
    need[1][n] -= min(stock, need[1][n])
spares = {"fast-transport-belt": 20, "pipe": 20, "pipe-to-ground": 6, "medium-electric-pole": 6, "fast-inserter": 4, "fast-underground-belt": 2}
for n in (1, 2):
    for m, k in spares.items(): need[n][m] += k
need[1].update({"logistic-robot": 50, "advanced-circuit": 400, "electric-engine-unit": 400, "electric-mining-drill": 40})
need[2].update({"logistic-robot": 300, "advanced-circuit": 400, "electric-engine-unit": 800, "electric-mining-drill": 40, "pipe": 200})
need[3].update({"logistic-robot": 150, "pipe": need[3].get("pipe", 0) + 100})
FIRST = ["roboport", "big-electric-pole", "medium-electric-pole", "logistic-robot", "solar-panel", "accumulator", "pumpjack", "pipe", "pipe-to-ground", "steam-turbine", "offshore-pump"]
rockets, stages = [], []
for n in (1, 2, 3):
    load, room = collections.Counter(), 1000.0
    for m in sorted(need[n], key=lambda m: (FIRST.index(m) if m in FIRST else len(FIRST), m)):
        k = need[n][m]
        while k > 0:
            take = min(k, int(room // W[m]))
            if take == 0: rockets.append(dict(load)); load, room = collections.Counter(), 1000.0; continue
            load[m] += take; room -= take * W[m]; k -= take
    if load: rockets.append(dict(load))
    stages.append(len(rockets))
    print("stage", n, "rockets", stages[-1] - (stages[-2] if len(stages) > 1 else 0), "t", round(sum(W[m] * k for m, k in need[n].items()) / 1000, 1))
print("made on the spot", made)
total = collections.Counter()
for r in rockets: total.update(r)
def lt(d): return "{" + ", ".join(f'["{a}"] = {b}' for a, b in d.items()) + "}"
open(os.path.join(H, "vulc_build_give.lua"), "w").write(f"""-- written by vulc_build_gen.py. GIVEN: home's rockets, one tonne each, 32 an hour, into the hub over Vulcanus:
-- {len(rockets)} of them ({json.dumps(dict(total))})
local R = {{{", ".join(lt(r) for r in rockets)}}}
storage.t0 = storage.t0 or game.tick
storage.sent = storage.sent or 0
local hub for _, q in pairs(game.forces.player.platforms) do hub = q.hub end
local inv = hub.get_inventory(defines.inventory.hub_main)
local due = math.min(#R, math.floor((game.tick - storage.t0) / 6750) + 1)
while storage.sent < due do
  local load, short = R[storage.sent + 1], false
  for n, k in pairs(load) do local got = inv.insert{{name = n, count = k}} if got < k then short = true load[n] = k - got rcon.print("hub full at rocket " .. storage.sent + 1 .. ": " .. n) else load[n] = nil end end
  if short then break end
  storage.sent = storage.sent + 1
  rcon.print("rocket " .. storage.sent .. " of " .. #R .. " from home arrived")
end
""")
want = " ".join(f"{a}={b}" for a, b in total.items())
# rocks on a stage's cells
for n in (1, 2, 3):
    cs = set()
    for k in ent:
        if stage.get(k) == n:
            line = ent[k][0].split(" "); c = tuple(map(int, line[3].split(",")))
            cs |= set(cat.cells(line[2], c, 0)) if ent[k][1] is None else set(ent[k][1].cells(cat, ent[k][2]))
    open(os.path.join(H, f"vulc_build_rocks{n}.lua"), "w").write("""-- what a deconstruction planner filtered to rocks does, on the stage's cells
local s, F, n = game.planets.vulcanus.surface, game.forces.player, 0
for x, y in ([[""" + ";".join(f"{a},{b}" for a, b in sorted(cs)) + """]]):gmatch("(-?%d+),(-?%d+)") do x, y = tonumber(x), tonumber(y)
  for _, e in pairs(s.find_entities_filtered{area = {{x + 0.1, y + 0.1}, {x + 0.9, y + 0.9}}, type = {"simple-entity", "tree"}}) do
    if not e.to_be_deconstructed() and e.order_deconstruction(F) then n = n + 1 end end end
rcon.print("rocks ordered out: " .. n)
""")
ports = {n: [] for n in (1, 2, 3)}
for k in ent:
    if stage.get(k) and name_of(k) == "roboport": ports[stage[k]].append(ent[k][1].xy(ent[k][2]))
bases = [(-46, 96), (46, 96), (0, 56), (-90, 24)]
def carry(n, k, at): return "".join(f"  carry logistic-robot {k // len(at)} in @{x},{y} on vulcanus\n" for x, y in at)
TAP = TAPS["processing-unit"][1]
open(os.path.join(H, "vulc_build.plan"), "w").write(f"""# written by vulc_build_gen.py: the works and the half yard by robots from the tungsten line's end (vtung), in three stages,
# every good from home in rockets of one tonne at 32 an hour
from vtung
on probe repeat 1m when time >= 1s do game --file vulc_build_probe.lua
on ship repeat 112s when time >= 1s do game --file vulc_build_give.lua
[
  request @-99,22 cargo-landing-pad {want} on vulcanus
  game --file vulc_build_safe.lua
  game --file vulc_works_start_off.lua
  game --file vulc_works_limit.lua
  game --file vulc_build_rocks1.lua
  s1: paste vulc_build_s1.fkp @0,0 ghosts on vulcanus
{carry(1, 50, bases[:2])}  when built s1
  warn "WORKS BUILT"
  game --file vulc_build_rocks2.lua
  s2: paste vulc_build_s2.fkp @0,0 ghosts on vulcanus
{carry(2, 300, bases)}  when built s2
  warn "YARD WITH ONE SILO BUILT"
  game --file vulc_build_ask.lua
  game --file vulc_build_rocks3.lua
  s3: paste vulc_build_s3.fkp @0,0 ghosts on vulcanus
{carry(3, 150, ports[3][:1] + ports[2][:2] if ports[3] else ports[2][:3])}  when built s3
  warn "SECOND SILO BUILT"
]
on enough when made rocket-silo >= 2 on vulcanus do request @{maker[0]},{maker[1] + 1} requester-chest on vulcanus
on filter repeat 5m when time >= 1s do game --file vulc_build_filter.lua
on drain repeat 30m when time >= 200m do game --file vulc_yard_drain.lua
end +360m
""")
open(os.path.join(H, "vulc_build_filter.lua"), "w").write(f"""-- what a hand sets on the hand at the units tap: take only processing units off the mixed belt
local e = game.planets.vulcanus.surface.find_entities_filtered{{name = "fast-inserter", position = {{{TAP[0] + 0.5}, {TAP[1] + 0.5}}}, radius = 0.4}}[1]
if e then e.use_filters = true e.set_filter(1, "processing-unit") end
""")
open(os.path.join(H, "vulc_build_ask.lua"), "w").write("""-- what a hand sets on the platform once a silo stands (the mix of the coordinator's replay)
local hub for _, q in pairs(game.forces.player.platforms) do hub = q.hub end
local sec = hub.get_requester_point().add_section()
for i, w in ipairs{{"calcite", 500}, {"metallurgic-science-pack", 4000}, {"foundry", 20}, {"big-mining-drill", 20}} do
  sec.set_slot(i, {value = {type = "item", name = w[1], quality = "normal", comparator = "="}, min = w[2], import_from = "vulcanus"}) end
rcon.print("the ship asks")
""")
open(os.path.join(H, "vulc_build_probe.lua"), "w").write("""-- reading only
local s, F = game.planets.vulcanus.surface, game.forces.player
local st = F.get_item_production_statistics(s)
local hub for _, q in pairs(F.platforms) do hub = q.hub end
local inv = hub.get_inventory(defines.inventory.hub_main)
local g = s.count_entities_filtered{force = F, type = "entity-ghost"}
local gh = {} for _, e in pairs(s.find_entities_filtered{force = F, type = "entity-ghost"}) do gh[e.ghost_name] = (gh[e.ghost_name] or 0) + 1 end
local gl = {} for k, v in pairs(gh) do gl[#gl + 1] = k .. "=" .. v end table.sort(gl)
local silos = {} for _, e in pairs(s.find_entities_filtered{name = "rocket-silo", force = F}) do silos[#silos + 1] = tostring(e.rocket_parts) end
local net = s.find_logistic_network_by_position({-90, 24}, F)
local function have(n) return net.get_item_count(n) end
rcon.print(string.format("t=%.0f rk=%d silos=%d[%s] packs=%d foundry=%d drill=%d parts=%d hubF=%d hubD=%d hubC=%d hubP=%d concrete=%d steel=%d pu=%d madePU=%d madeLDS=%d madeRF=%d silo_items=%d bots=%d/%d/%d ghosts=%d [%s]",
  game.tick / 3600, F.rockets_launched, #silos, table.concat(silos, ","), st.get_input_count("metallurgic-science-pack"), st.get_input_count("foundry"), st.get_input_count("big-mining-drill"), st.get_input_count("rocket-part"),
  inv.get_item_count("foundry"), inv.get_item_count("big-mining-drill"), inv.get_item_count("calcite"), inv.get_item_count("metallurgic-science-pack"),
  have("concrete"), have("steel-plate"), have("processing-unit"), st.get_input_count("processing-unit"), st.get_input_count("low-density-structure"), st.get_input_count("rocket-fuel"), st.get_input_count("rocket-silo"), net.available_logistic_robots, net.all_logistic_robots, net.all_construction_robots, g, table.concat(gl, " ")))
""")
