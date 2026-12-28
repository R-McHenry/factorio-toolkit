"""The tungsten line by robots, going on from the end of the worm's plan (save vkill):
python3.12 keystone/bench/vulc_tung_gen.py   (after vulc_site_make.py tungsten)
-> vulc_tung_line.fkp (the compiled line plus one roboport and pole that join it to the base's net), vulc_tung_give.lua,
   vulc_tung_rocks.lua, vulc_tung_probe.lua, vulc_tung.plan"""
import os, sys
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(H)); sys.path.insert(0, ROOT)
from fk.api import *
cat = Catalog.load()
g = read_terrain(os.path.join(ROOT, "keystone", "fields", "vulc_base.ground"))
hard = set(g.blocking()) | g.cliffs
line = read_layout(os.path.join(ROOT, ".game", "mod", "vulc_tungsten.fkp"))
base = read_layout(os.path.join(ROOT, ".game", "mod", "vulc_start_all.fkp"))
used = {c for L in (line, base) for e in L.entities.values() for c in L.cells(cat, e)} | hard
def spot(name, near, ok=lambda c: True):
    for x, y in sorted(((near[0] + i, near[1] + j) for i in range(-10, 11) for j in range(-10, 11)), key=lambda c: (c[0] - near[0]) ** 2 + (c[1] - near[1]) ** 2):
        c = set(cat.cells(name, (x, y), 0))
        if not c & used and ok((x, y)): return (x, y), c
    raise SystemExit("no place for " + name)
rp, rc = spot("roboport", (-134, -2)); used |= rc
bp, bc = spot("big-electric-pole", (rp[0] - 3, rp[1] + 1), lambda p: bool({(x + i, y + j) for x, y in cat.cells("big-electric-pole", p, 0) for i in (-1, 0, 1) for j in (-1, 0, 1)} & rc))
text = open(os.path.join(ROOT, ".game", "mod", "vulc_tungsten.fkp")).read().rstrip("\n").split("\n")
text += [f"e +power/join_rp roboport {rp[0]},{rp[1]}", f"e +power/join_bp big-electric-pole {bp[0]},{bp[1]}", "w 0 copper +power/b2 +power/join_bp",
         "w 0 copper +power/seam +power/join_bp"]      # and to the pole that stands: by b2 alone the port had no power until b2 stood, which only that port reaches
# the line's covers number their keys as the start's do (+power/p0 ...): renamed, so that the two files can be laid into one.
# +power/seam is the one pole both name, and keeps its name
def own(k):
    if k == "+power/seam" or not k.startswith("+"): return k
    cover, rest = k.split("/", 1); return f"{cover}/tung_{rest}"
for i, l in enumerate(text):
    f = l.split(" ")
    if f[0] == "e": f[1] = own(f[1])
    elif f[0] == "w": f[3], f[4] = own(f[3]), own(f[4])
    text[i] = " ".join(f)
open(os.path.join(H, "vulc_tung_line.fkp"), "w").write("\n".join(text) + "\n")
lay = read_layout(os.path.join(H, "vulc_tung_line.fkp"))
cells = sorted({c for e in lay.entities.values() for c in lay.cells(cat, e)})
print("join roboport", rp, "pole", bp, "pieces", len(lay.entities))
open(os.path.join(H, "vulc_tung_rocks.lua"), "w").write("""-- written by vulc_tung_gen.py: what a decon planner filtered to rocks and chimneys does, on the cells the line will stand on
local s, F = game.planets.vulcanus.surface, game.forces.player
local n = 0
for x, y in ([[""" + ";".join(f"{x},{y}" for x, y in cells) + """]]):gmatch("(-?%d+),(-?%d+)") do
  x, y = tonumber(x), tonumber(y)
  for _, e in pairs(s.find_entities_filtered{area = {{x + 0.1, y + 0.1}, {x + 0.9, y + 0.9}}, type = {"simple-entity", "tree"}}) do
    if not e.to_be_deconstructed() and e.order_deconstruction(F) then n = n + 1 end end
end
local c = 0
for _, e in pairs(s.find_entities_filtered{name = "small-demolisher-corpse"}) do if not e.to_be_deconstructed() and e.order_deconstruction(F) then c = c + 1 end end
rcon.print("rocks on the line ordered out: " .. n .. ", pieces of the worm's corpse (10.5 tungsten ore each): " .. c)
""")
NEED = {"fast-transport-belt": 647, "fast-underground-belt": 6, "advanced-circuit": 140, "electric-engine-unit": 140, "electric-mining-drill": 14}
open(os.path.join(H, "vulc_tung_give.lua"), "w").write("""-- written by vulc_tung_gen.py. GIVEN (third shipment, flown to the ship over Vulcanus): """ + str(NEED) + """
local hub for _, p in pairs(game.forces.player.platforms) do hub = p.hub end
local main = hub.get_inventory(defines.inventory.hub_main)
for n, k in pairs({""" + ", ".join(f'["{a}"] = {b}' for a, b in NEED.items()) + """}) do local got = main.insert{name = n, count = k} if got < k then rcon.print("HUB SHORT " .. n .. " " .. (k - got)) end end
rcon.print("third shipment in the hub")
""")
want = " ".join(f"{a}={b}" for a, b in NEED.items())
open(os.path.join(H, "vulc_tung.plan"), "w").write(f"""# written by vulc_tung_gen.py: from the worm's plan's end save, the tungsten line by robots
from vkill
on probe repeat 10s when time >= 1s do game --file vulc_tung_probe.lua
[
  game --file vulc_tung_give.lua
  request @-99,22 cargo-landing-pad {want} on vulcanus
  decon -149,-58,-117,-1 on vulcanus
  game --file vulc_tung_rocks.lua
  request @-4,24 requester-chest tungsten-ore=200 carbon=60 on vulcanus
  request @2,24 requester-chest tungsten-ore=200 carbon=60 on vulcanus
  request @15,35 requester-chest advanced-circuit=140 electric-engine-unit=140 tungsten-carbide=280 electric-mining-drill=14 on vulcanus
  game --file spider.lua go -200,20 -300,10 -400,0 unit=vspider
  when arrived vspider
  line: paste vulc_tung_line.fkp @0,0 ghosts on vulcanus
  when built line
  warn "LINE BUILT"
  when research metallurgic-science-pack
  warn "PACK STUDY"
  at 120m
  save vtung
]
end +51m
""")
open(os.path.join(H, "vulc_tung_probe.lua"), "w").write("""-- reading only
local s, F = game.planets.vulcanus.surface, game.forces.player
local st, fl = F.get_item_production_statistics(s), F.get_fluid_production_statistics(s)
local function made(n) return st.get_input_count(n) end
local g = s.count_entities_filtered{name = "entity-ghost", force = F}
local gh = {} for _, e in pairs(s.find_entities_filtered{name = "entity-ghost", force = F}) do gh[e.ghost_name] = (gh[e.ghost_name] or 0) + 1 end
local gl = {} for k, v in pairs(gh) do gl[#gl + 1] = k .. "=" .. v end
local net = s.find_logistic_network_by_position({-90, 24}, F)
local nets = {} for _, r in pairs(s.find_entities_filtered{name = "roboport", force = F}) do if r.logistic_network then nets[r.logistic_network.network_id] = (nets[r.logistic_network.network_id] or 0) + 1 end end
local nl = {} for k, v in pairs(nets) do nl[#nl + 1] = v end
local pole = s.find_entities_filtered{name = "steam-turbine"}[1]
local en = pole and pole.electric_network_id
local mw = 0 local cap = 0
local ps = s.find_entities_filtered{name = "big-electric-pole", position = {-118, 9}, radius = 1.5}[1]
if ps then local st2 = ps.electric_network_statistics for n, _ in pairs(st2.input_counts) do mw = mw + st2.get_flow_count{name = n, category = "input", precision_index = defines.flow_precision_index.one_minute, count = false} end end
local dr, drw = 0, 0 for _, e in pairs(s.find_entities_filtered{name = "big-mining-drill", force = F, area = {{-500, -60}, {-400, 40}}}) do dr = dr + 1 if e.status == defines.entity_status.working then drw = drw + 1 end end
local lost = s.count_entities_filtered{force = F} 
local ore = st.get_input_count("tungsten-ore")
rcon.print(string.format("t=%.2f ghosts %d [%s] nets %s drills %d/%d ore %d plate %d carbide %d pack %d bigdrill %d main_used %.1fMW entities %d robots %d/%d",
 game.tick / 3600, g, table.concat(gl, " "), table.concat(nl, "+"), drw, dr, ore, made("tungsten-plate"), made("tungsten-carbide"), made("metallurgic-science-pack"), made("big-mining-drill"), mw * 60 / 1e6, lost,
 net and net.all_construction_robots or -1, net and net.all_logistic_robots or -1))
""")
