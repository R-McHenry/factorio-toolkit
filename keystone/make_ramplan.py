"""B2: Ram built and loaded over Nauvis, and the voyage: ram.plan, from the save aquilo. Hull and floor out of the shop and the floor works; her ammunition pressed aboard; railguns and ice from Aquilo by Albatross."""
import re
from base import *
from make_fulgora import S
src = open(os.path.join(HERE, S, "out", "cargo_aquilo.lua")).read(); put = lambda name, text: open(os.path.join(OUT, name), "w").write(text)
P4 = "platform-4"; T = lambda **q: "{" + ", ".join(f'["{k.replace("_", "-")}"] = {n}' for k, n in q.items()) + "}"
# a railgun round takes a tenth of a slot: 2,900 of them 290 of her 679, and with the raw goods at their first level the hold is full before the last rounds are pressed, and a silo sends nothing without ten slots free (24 December: 2 were left).
# The flight that came of it reached the edge with no round left in the hold, her presses out of steel since the middle of the way, 2,300 cable, 750 explosives, 3,500 magazines and 1,700 ice over: so 2,900 rounds, 7,500 magazines, less ice, and steel for 200 rounds more.
# So "raw" while the presses make most of it, and "rest" from the third hour on: enough for each to finish, twenty slots free
# Fourteen spare railguns: with two she was whole to 0.68 of the last leg, had ten left at 0.95 and lost her engine room there (`raid3`, hour 165). The bench had said so: three of three with fourteen, one of three before
TRIPS = {"raw": T(steel_plate=1600, copper_cable=4000, explosives=1500, iron_plate=2500, copper_plate=800), "rest": T(steel_plate=1000, copper_cable=1000, explosives=500, iron_plate=500, copper_plate=100), "own": T(uranium_fuel_cell=40, calcite=350, iron_ore=300, carbon=300, ice=2800),
         "spares": T(repair_pack=400, space_platform_foundation=2500, gun_turret=50, rocket_turret=30, stone_wall=800, fast_transport_belt=300, inserter=50, bulk_inserter=20, cargo_bay=7, thruster=4, fast_underground_belt=20, fast_splitter=8, railgun_turret=14, medium_electric_pole=20),
         "guns": T(ice=3500), "left": T(steel_plate=9999, copper_cable=9999, explosives=9999, iron_plate=9999, copper_plate=9999)}
i, j = src.index("local TRIPS = {"), src.index("local FROM = ")
t = src[:i] + "local TRIPS = {" + ", ".join(f'["{k}"] = {v}' for k, v in TRIPS.items()) + "}\n" + src[j:]
h = t.replace('["carbon"] = "aboard"', '["carbon"] = "nauvis"', 1); assert h.count('= "nauvis"') >= 1      # Ram hangs over home: carbon comes to her from the stock there. Her railguns weigh a rocket each: brought home by Albatross they would be lifted twice, thirty launches there and thirty here, so she takes them aboard over Aquilo, which lies on her way
put("cargo_ram.lua", least(h))
# what Aquilo sends home goes by Albatross and the pad: there railguns and ice come from Aquilo, here from the stock under the silos
put("cargo_guns.lua", least(t.replace('["quantum-processor"] = "aquilo"', '["quantum-processor"] = "aquilo", ["ice"] = "aquilo"', 1)))
PAD = "space-science-pack=6000 " + PACKS + " carbon-fiber=400 calcite=3000 tungsten-plate=1200 tungsten-carbide=1500" + SPARES
W = f"{S}/lua/"
# The hull without its railguns, which would keep it unbuilt until Aquilo; they are pasted when the rest stands
X = open(os.path.join(HERE, "ship", "out", "ramx.fkp")).read().split("\n"); G = [l for l in X if l.startswith("e ") and l.split()[2] == "railgun-turret"]; ids = {l.split()[1] for l in G}; assert len(G) == 20 and not any(l.startswith("w ") and set(l.split()[3:5]) & ids for l in X)
# Her two loading hands: with the late studies a bulk hand takes twelve at once and passes every limit by up to eleven; the ring of 331 places filled up, first with ore, then with steel and cable, and stood. Four at a time, and the large limits lower
for k, l in enumerate(X):
    if l.startswith(("e hull/p/src1 ", "e hull/p/src2 ")): X[k] = l + " override_stack_size=4"
    if " constant-combinator 9,21 " in l or " constant-combinator -9,21 " in l:
        for g, a, b in (("explosives", 30, 26), ("steel-plate", 36, 28), ("iron-plate", 60, 44), ("copper-cable", 60, 44)): X[k] = X[k].replace(f'"count":{a},"index":{1 if g in ("explosives", "iron-plate") else 2},"name":"{g}"', f'"count":{b},"index":{1 if g in ("explosives", "iron-plate") else 2},"name":"{g}"')
assert sum("override_stack_size" in l for l in X) == 2 and sum('"count":44' in l for l in X) == 1
# and the seven belts between those hands and the ring are read as well: the gauge saw the ring alone, twenty-six pieces lay where nobody counted them, and every limit was passed by as much (two jams, hours 142 and 155)
k = next(i for i, l in enumerate(X) if l.startswith("e hull/p/81 ")); assert " 3,8 S" in X[k]; X[k] += " circuit_contents_read_mode=2 circuit_read_hand_contents=true"
X = [l for l in X if l] + ["w have green hull/p/81 p6/l/p", "w have green p6/l/p =have/p3", ""]
two = {"p6/l/p", "=have/p3"}; put("ram_hands.fkp", "fkp 3 ram_hands\n" + "\n".join(l for l in X if l.startswith("e ") and (l.split()[1] in two | {"hull/p/src1", "hull/p/src2", "hull/p/81"} or "constant-combinator" in l and " 21 " not in l) or l.startswith("w ") and set(l.split()[3:5]) <= two | {"hull/p/81"}) + "\n")      # the same as a patch, for a ship that flies already
put("ramx_hull.fkp", "\n".join(l for l in X if l not in G)); put("ramx_guns.fkp", "fkp 3 ramx_guns\n" + "\n".join("e g%d " % k + l.split(" ", 2)[2] for k, l in enumerate(G)) + "\n")
P = ["# B2: Ram, her load and her voyage (written by make_ramplan.py)", "from aquilo",
  "[ # her pack and her floor: four thousand tiles, eighty rockets", "  when have space-platform-starter-pack >= 1", "  game --file platform.lua create name=ram", "  when used space-platform-starter-pack >= 4", "  at +2m", f"  game --file ship/out/ramx_floor.lua surface={P4}", "  at +2h",
  f"  hull: paste out/ramx_hull.fkp @0,0 ghosts on {P4}", f"  game --file {W}meter.lua surface={P4}", "  when built hull      # nothing for her belts before: their limits hold only when the last belt of the ring lies, and in the chain the hands had laid fifty ore on a lane for eight, no steel got on, and she pressed nothing for nine hours", "  save ramhull", "  paste out/ramx_guns.fkp @0,0 ghosts on " + P4, "  game --file out/cargo_ram.lua hub=ram trip=own as=own", "  at +20m", "  when research quantum-processor      # Albatross' first round comes before: in the chain Ram's raw goods took every rocket for three hours, and the last studies waited for plates", "  game --file out/cargo_ram.lua hub=ram trip=raw as=raw      # what her presses eat, kept at a level while they press", "  at +1h      # fifty rockets of spare floor would stand before the presses' first steel", "  game --file out/cargo_ram.lua hub=ram trip=spares as=spares", "  at +2h", "  game --file out/cargo_ram.lua hub=ram trip=rest as=raw      # what the presses still need, and room for it", "]",
  "[ # Aquilo's railguns and ice, home with the packs", "  when research railgun", "  game --file out/cargo_guns.lua hub=albatross trip=guns as=guns", f"  request @38,157 cargo-landing-pad {PAD} ice=3500 carbon=300", "]",
  "[ # the presses have filled her hold: 2,900 railgun rounds, 12,500 rockets and 7,500 magazines beside what lies on the belts, and not a study missing", "  when built hull and research stellar-discovery-solar-system-edge and finished @-1,-20 >= 34      # and all her railguns made on Aquilo: she waited an hour over it for the last four, and an hour there costs a thousand rockets", "  research railgun-shooting-speed-1 railgun-damage-1      # the labs have nothing else to do while she loads", "  save ramready      # no fixed hour: her presses stop at their own counts, and the route below lets her go when what the voyage takes is aboard, by name: `loaded` would wait for the last raw steel, which has no room; what raw goods are left she presses on the way",
  f"  sail: game --file {W}route.lua name=ram nauvis:railgun-ammo>2800,rocket>12300,piercing-rounds-magazine>7300,ice>2300,space-platform-foundation>2400,rocket-turret>25,gun-turret>45,repair-pack>350,uranium-fuel-cell>30,carbon>200,calcite>200 fulgora:quiet>120,keeps aquilo:railgun-turret>13,quiet>120,keeps solar-system-edge:quiet>600", "  save sail", "]",
  "on edge repeat 1m when done sail do game --file lua/edge_tell.lua", "end +2400m", ""]
put("../ram.plan", "\n".join(P)); print(len(P), "lines")
open(os.path.join(HERE, "lua", "edge_tell.lua"), "w").write("""-- where Ram is, as a player sees it on the map: her place, her speed, what she still holds
for _, p in pairs(game.forces.player.platforms) do if p.name == "ram" and p.hub then local h = {} for _, n in pairs{"railgun-ammo", "rocket", "piercing-rounds-magazine", "ice", "space-platform-foundation"} do h[#h + 1] = n .. "=" .. p.hub.get_item_count(n) end
  rcon.print((p.space_location and p.space_location.name or (p.space_connection and p.space_connection.name or "?") .. " " .. string.format("%.2f", p.distance or 0)) .. " v " .. string.format("%.1f", p.speed * 60) .. " hub " .. math.floor(p.hub.health) .. " " .. table.concat(h, " ")) end end
""")
