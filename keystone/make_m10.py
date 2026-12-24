"""M10: the launch yard's plan: m10.plan, from the save fulgora, beside Gleba. Its parts, its three silos, the nests north of the coal, then the works one after the other: fuel first, structures, and the two Processors in M4's place last."""
import re
from base import *
from make_m6 import B, block
from make_fulgora import concrete
import make_m7 as m7
fkp = m7.fkp
put = lambda name, text: open(os.path.join(OUT, name), "w").write(text)
# what comes home: lists of our own in the freighter's hub, written with Spine's cargo script
src = open(os.path.join(HERE, "..", "spine", "out", "cargo_nauvis.lua")).read(); i, j = src.index("local TRIPS = {"), src.index("local FROM = ")
src = src[:i] + 'local TRIPS = {["foundries"] = {["foundry"] = 5, ["calcite"] = 1000}, ["plants"] = {["electromagnetic-plant"] = 26}, ["more"] = {["foundry"] = 18, ["calcite"] = 1000}, ["calcite"] = {["calcite"] = 1000}}\n' + src[j:].replace('["foundry"] = "vulcanus"', '["calcite"] = "vulcanus", ["foundry"] = "vulcanus"', 1)
assert '["calcite"] = "vulcanus"' in src; put("cargo_yard.lua", least(src))
fkp("calcite_tap", [f"h inserter 7,-76 W {m7.LIM('calcite', 1500)}", "c passive-provider-chest 8,-76"])
fkp("heavybarrel", ["m assembling-machine-2 279,114 recipe=heavy-oil-barrel", "h inserter 278,116 S", "c steel-chest 278,117", "o inserter 280,116 N", "oc passive-provider-chest 280,117"])
GUARD = [(300, -158), (262, -156), (214, -142), (198, -104), (316, -167), (360, -196), (370, -214)]
def put_in(c, *goods): return [q for g, n in goods for q in (f"  when have {g} >= {min(n, 1000)}", f"  carry {g} {n} in @{c} --name steel-chest")]
def goods(bench, item, total, *rows):
    (x, y), chests = B[bench]; return [f"  recipe @{x},{y} assembling-machine-2 {item}"] + [q for (cx, cy), row in zip(chests, rows) for q in put_in(f"{cx},{cy}", *row)] + [f"  when made {item} >= {total}"]
def silo(k): return ["  recipe @66,37 assembling-machine-2 rocket-silo", "  recipe @62,37 assembling-machine-2 concrete"] + put_in("59,37", ("stone-brick", 250), ("iron-ore", 50)) + put_in("69,33", ("stone-brick", 250), ("iron-ore", 50)) + put_in("69,36", ("steel-plate", 500)) + ["  at +2m"] + put_in("69,37", ("steel-plate", 500), ("processing-unit", 200)) + put_in("69,38", ("pipe", 100), ("electric-engine-unit", 200)) + [f"  when made rocket-silo >= {k}"]
if __name__ == "__main__":
    F = [(read_layout(os.path.join(OUT, n + ".fkp"))) for n in ("m10a", "m10a_fuel", "m10a_water", "m10a_frame", "m10a_ports", "m11a", "m11a_gp", "m11a_mine", "m11a_frame", "m11a_ports", "m11b", "m11b_frame", "m11b_ports") if os.path.exists(os.path.join(OUT, n + ".fkp"))]; busy = set().union(*(cells(l) for l in F)) | Stands("h15.json").cells | HARD
    for x, y in GUARD:
        hit = {(x + a, y + b) for a in range(-1, 9) for b in range(-1, 7)} & busy
        if hit: print("guard", (x, y), "on something:", sorted(hit)[:4])
    open(os.path.join(OUT, "m10_tap.fkp"), "w").write('fkp 3 m10_tap\ne h fast-inserter 212,131 S connect_to_logistic_network=true logistic_condition=\'{"comparator":"<","constant":1000,"first_signal":{"name":"advanced-circuit","type":"item"}}\'\ne c passive-provider-chest 212,130\n')      # M10c's own red circuits stand backed up: a hand on their belt below 1000
    ROBOTS = ["[ # carriers: eighty were all in the air once the yard asked too. The robot works by M6 makes six a minute when its hand may go on", "  game --file ../spine/lua/limit.lua 218,188 100"] + [q for x, y in ((302, 172), (240, 115), (195, -28), (232, 18), (278, -24)) for q in ("  when have logistic-robot >= 50", f"  carry logistic-robot 50 in @{x},{y} --name roboport")] + ["]"]
    P = ["# M10: the launch yard (written by make_m10.py)", "from fulgora", *ROBOTS,
      "[ # a hundred and twenty provider chests more: the shop, the purple and yellow works and Aquilo take them", *["  " + l for k in (1, 2) for l in ("when have advanced-circuit >= 100 and have electronic-circuit >= 200", "carry advanced-circuit 60 in @109,16 --name iron-chest", "at +3m", "carry electronic-circuit 180 in @109,16 --name iron-chest", "at +20m")][:-1], "]",
      "[ # refineries, tanks and what else nobody makes yet, on the yard's second bench"] + goods("b", "oil-refinery", 6, [("steel-plate", 90)], [("iron-gear-wheel", 60), ("electronic-circuit", 60)], [("pipe", 60), ("stone-brick", 60)]) + goods("b", "storage-tank", 2, [("iron-plate", 40)], [("steel-plate", 10)]) + goods("b", "offshore-pump", 5, [("iron-gear-wheel", 2)], [("pipe", 3)]) + goods("b", "boiler", 12, [("pipe", 8)], [("stone-furnace", 2)]) + goods("b", "barrel", 24, [("steel-plate", 14)]) + [
      "  hb: paste out/heavybarrel.fkp @0,0 ghosts      # the first heavy oil goes to the coal in barrels", "  when built hb", "  carry barrel 10 in @278,117 --name steel-chest", "]",
      "[ # three silos, one after the other, where the first was made"] + [q for k in (2, 3, 4) for q in silo(k)] + ["  recipe @66,37 assembling-machine-2 asteroid-collector", "]",
      "[ # the ground: two ports, a strike on the nests by the lake, the others and their guards", "  p1: paste out/m10a_frame.fkp @0,0 ghosts", "  p2: paste out/m10a_ports.fkp @0,0 ghosts", "  at +12m", "  game --file lua/creep.lua go port=296,-160 reach=50 blocks=5 rounds=16", "  at +12m", "  game --file lua/creep.lua go port=344,-178 reach=50 blocks=5 rounds=16", "  at +12m",
      "  game --file lua/creep.lua back port=320,-170 reach=90 keep=" + ";".join(f"{x - 1},{y - 1},{x + 8},{y + 6}" for x, y in GUARD) + "      # home again", *[q for x, y in GUARD for q in (f"  paste out/guns12.fkp @{x},{y} ghosts force", f"  game --file lua/arm.lua {x - 1},{y - 1},{x + 7},{y + 5} firearm-magazine=15")],
      "  when research coal-liquefaction and made oil-refinery >= 6 and built p1 and built p2", "  w: paste out/m10a_water.fkp @0,0 ghosts", "  l: paste out/m10a.fkp @0,0 ghosts", "  f: paste out/m10a_fuel.fkp @0,0 ghosts", "  when built w and built l and built f", "  paste out/m10a_coal.fkp @0,0 ghosts force      # the coal last, off a running trunk", "  save m10a", "]",
      "[ when done l and have foundry >= 5 and have calcite >= 200", "  b1: paste out/m10b_frame.fkp @0,0 ghosts", "  b2: paste out/m10b.fkp @0,0 ghosts", "  when built b1 and built b2", "  paste out/m10b_ore.fkp @0,0 ghosts force", "  save m10b", "]",
      "[ when made rocket-silo >= 4", "  d1: paste out/m10d_frame.fkp @0,0 ghosts", "  d2: paste out/m10d.fkp @0,0 ghosts", "]",
      "[ when built d2 and have electromagnetic-plant >= 18 and have processing-unit >= 200      # M4's circuits go only when everything for the new ones lies there", "  ways: paste out/m10c_ways.fkp @0,0 ghosts      # the grid's way round first: the poles that go with them held M4 and the silo", "  when built ways"] + ["  " + l for l in open(os.path.join(HERE, "ents", "m10c_goes.txt")).read().split("\n") if l] + ["  at +10m", "  c1: paste out/m10c_frame.fkp @0,0 ghosts force", "  c2: paste out/m10c.fkp @0,0 ghosts force", "  when built c1 and built c2", "  paste out/m10_tap.fkp @0,0 ghosts      # the robots' red circuits: their old store went with M4's works", "  game --file out/cargo_yard.lua hub=swallow trip=0 as=yardf", "  game --file out/cargo_yard.lua hub=swallow trip=calcite as=yardv", "  request @38,157 cargo-landing-pad space-science-pack=400 metallurgic-science-pack=400 electromagnetic-science-pack=400 agricultural-science-pack=400 carbon-fiber=200 calcite=1000", "  save m10", "]",
      "on keep repeat 1m when alert no-research do research coal-liquefaction", "end +900m", ""]
    open(os.path.join(HERE, "m10.plan"), "w").write("\n".join(P)); print(len(P), "lines")
