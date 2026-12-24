"""M6: the yard's two benches (yard.fk), and m6.plan: which bench makes what, in which order, for Spine's Lantern and Swallow (read from spine/out)."""
import json
from collections import Counter
from base import *
YARD = [(286, 190), (286, 194)]
POLES = [(297, 167), (296, 175), (301, 182), (294, 184), (293, 191), (288, 192), (284, 192)]      # from M4's by the silo past the trunk's two hands to the benches
B = {"a": ((66, 37), [(69, 36), (69, 37), (69, 38)])} | {k: ((x, y), [(x + 3, y - 1), (x + 3, y), (x + 3, y + 1)]) for k, (x, y) in zip("bc", YARD)}
ent("yard", [l for x, y in YARD for l in ([f"assembling-machine-2 {x},{y}"] + [f"fast-inserter {x + 2},{y + d} E" for d in (-1, 0, 1)] + [f"steel-chest {x + 3},{y + d}" for d in (-1, 0, 1)] + [f"inserter {x - 2},{y} E", f"passive-provider-chest {x - 3},{y}"])])
R = {"space-platform-starter-pack": {"space-platform-foundation": 60, "steel-plate": 20, "processing-unit": 20}, "asteroid-collector": {"processing-unit": 5, "electric-engine-unit": 8, "low-density-structure": 20},
     "crusher": {"steel-plate": 10, "electric-engine-unit": 10, "low-density-structure": 20}, "solar-panel": {"copper-plate": 5, "steel-plate": 5, "electronic-circuit": 15}, "electric-furnace": {"steel-plate": 10, "advanced-circuit": 5, "stone-brick": 10},
     "cargo-bay": {"steel-plate": 20, "processing-unit": 5, "low-density-structure": 20}, "thruster": {"steel-plate": 10, "processing-unit": 10, "electric-engine-unit": 5}, "cargo-landing-pad": {"steel-plate": 25, "processing-unit": 10, "concrete": 200},
     "centrifuge": {"steel-plate": 50, "iron-gear-wheel": 100, "advanced-circuit": 100, "concrete": 100},
     "speed-module": {"advanced-circuit": 5, "electronic-circuit": 5},
     "substation": {"steel-plate": 10, "copper-cable": 6, "advanced-circuit": 5}}
def job(bench, item, n, total):
    """A recipe set, its goods carried in one chest each, and the wait until `total` of the item have been made in all."""
    (x, y), chests = B[bench]; out = [f"  recipe @{x},{y} assembling-machine-2 {item}"]
    for (cx, cy), (g, k) in zip(chests, [q for q in R[item].items() if q[0] != "concrete"]): out += [f"  when have {g} >= {int(k * n)}", f"  carry {g} {int(k * n)} in @{cx},{cy} --name steel-chest"]
    if item in ("iron-gear-wheel", "iron-stick", "copper-cable"): return out + [f"  when have {item} >= {n}"]      # the mall has made thousands of these for itself: only the stock tells
    return out + [f"  when made {item} >= {total}"]
def block(lines):
    """A block of the plan; a wait at its end would wait for nothing."""
    while lines[-1].startswith("  when "): lines = lines[:-1]
    return lines + ["]"]
if __name__ == "__main__":
    keep = set().union(*(cells(read_layout(os.path.join(OUT, n + ".fkp"))) for n in ("m4", "m4_silo", "m4_ports", "m4_frame", "m4_ports", "m4_water", "m4_wells", "m8_trunk", "carriers", "ring2_port")))
    keep |= {(x + i, y + j) for l in open(os.path.join(HERE, "ents", "ring2.txt")).read().split() for x, y in [map(int, l.split(","))] for i in range(4) for j in range(4)}
    open(os.path.join(OUT, "yard_frame.fkp"), "w").write("fkp 3 yard_frame\n" + "".join(f"e p{i} medium-electric-pole {x},{y}\n" for i, (x, y) in enumerate(POLES)) + "".join(f"w 0 copper p{i} p{i + 1}\n" for i in range(len(POLES) - 1)))
    open(os.path.join(OUT, "yard.fkp"), "w").write("fkp 3 yard\n" + "".join(f"e y{i} {l}\n" for i, l in enumerate(open(os.path.join(HERE, "ents", "yard.ent")).read().split("\n")[1:]) if l))
    print("steps", [round(((a - c) ** 2 + (b - d) ** 2) ** .5, 1) for (a, b), (c, d) in zip(POLES, POLES[1:])], "poles on others:", [p for p in POLES[1:] if p in keep])
    hit = {(x + i, y + j) for x, y in YARD for i in range(-3, 4) for j in range(-1, 2)} & keep; print("yard on others:", sorted(hit)[:5])
    # the landing pad west of the labs, and white packs onto the empty lane of the belt that brings the blue ones
    PAD = ["cargo-landing-pad 38,157", """fast-inserter 42,157 W use_filters=true filters='[{"index":1,"name":"space-science-pack","quality":"normal","comparator":"="}]'""", "transport-belt 43,157 E", "underground-belt 44,157 E ug=in", "underground-belt 46,157 E ug=out", "transport-belt 47,157 S", "transport-belt 47,158 S", "transport-belt 47,159 S"]
    open(os.path.join(OUT, "pad.fkp"), "w").write("fkp 3 pad\n" + "".join(f"e d{i} {l}\n" for i, l in enumerate(PAD)))
    open(os.path.join(OUT, "pad_frame.fkp"), "w").write("fkp 3 pad_frame\ne a small-electric-pole 51,157\ne b medium-electric-pole 49,157\ne c medium-electric-pole 43,158\nw 0 copper a b\nw 0 copper b c\n")
    down = ["[ # the landing pad: its concrete out of the silo works' two makers", "  carry stone-brick 60 in @59,37 --name steel-chest", "  carry stone-brick 60 in @69,33 --name steel-chest", "  at +2m", "  carry iron-ore 12 in @59,37 --name steel-chest", "  carry iron-ore 12 in @69,33 --name steel-chest"] + job("a", "cargo-landing-pad", 1, 1) + ["  paste out/pad_frame.fkp @0,0 ghosts", "  l: paste out/pad.fkp @0,0 ghosts", "  when built l", "  save m6p", "  when research physical-projectile-damage-5 and research weapon-shooting-speed-4      # the military packs use the same lane: white ones only when the last of those is eaten, or neither gets by the other", "  at +10s", "  request @38,157 cargo-landing-pad space-science-pack=400", "]"]
    S = os.path.join("..", "spine")      # paths as m6.plan sees them
    first = ["from m8", "game --file ../spine/lua/first.lua solar-energy      # the station's panels: behind studies that want white packs it waits for ever", "paste out/yard_frame.fkp @0,0 ghosts", "[ # the starter pack, the first rocket", "  game --file platform.lua create name=lantern"] + job("a", "space-platform-starter-pack", 1, 1) + ["  when used space-platform-starter-pack >= 1", "  at +2m", "  save m6b"]
    station = [f"  game --file {S}/out/lantern_floor.lua surface=platform-1      # its floor goes first", f"  o: paste {S}/out/lantern.fkp @0,0 ghosts on platform-1", f"  game --file {S}/lua/meter.lua surface=platform-1"] + job("a", "asteroid-collector", 4, 4)
    yard = ["y: paste out/yard.fkp @0,0 ghosts", "[ when built y and research solar-energy and used space-platform-starter-pack >= 1"] + job("b", "solar-panel", 10, 10)
    yard = block(yard) + block([ "[ when built y and used space-platform-starter-pack >= 1"] + job("c", "crusher", 3, 3) + job("c", "electric-furnace", 1, 1))
    end = ["[ when built y and made asteroid-collector >= 4 and made crusher >= 3 and made solar-panel >= 10", "  at +25m", "  save m6", "]", "end +180m", ""]
    open(os.path.join(HERE, "m6.plan"), "w").write("# M6: the first platform and white science (written by make_m6.py)\n" + "\n".join(first + station + down[1:-1] + ["]"] + yard + end))
    # the same on a bench, from the save m6b (a pack launched, floor lent): BENCH.plan
    open(os.path.join(HERE, "m6_bench.plan"), "w").write("# bench: M6's station from the save m6b, floor lent\n" + "\n".join(["from m6b", "paste out/m4_tap.fkp @0,0 ghosts", "paste out/spent.fkp @0,0 ghosts", "paste out/yard_frame.fkp @0,0 ghosts", "research solar-energy", ] + block(["[ at +1s"] + station) + yard + end).replace(" and used space-platform-starter-pack >= 1", ""))
    open(os.path.join(HERE, "m6pad_bench.plan"), "w").write("# bench: the pad and the white packs' way to the labs, from the save m6\n" + "\n".join(["from m6"] + down + ["on keep repeat 1m when alert no-research do research space-platform-thruster planet-discovery-vulcanus logistic-system", "end +60m", ""]))
    # the freighter: Spine's Swallow over Nauvis, its parts out of the three benches; the mall has the rest
    ship = ["[ # the freighter: its pack, its floor, its parts", "  game --file platform.lua create name=swallow"] + job("a", "space-platform-starter-pack", 1, 2) + ["  when used space-platform-starter-pack >= 2", "  at +2m", f"  game --file {S}/out/swallow_floor.lua surface=platform-2", "  at +55m      # the floor goes up first: a collector standing while floor is laid round it can jam", f"  sw: paste {S}/out/swallow.fkp @0,0 ghosts on platform-2", f"  game --file {S}/lua/meter.lua surface=platform-2"] + job("a", "cargo-bay", 5, 5) + job("a", "asteroid-collector", 3, 7)
    more = block(["[ when used space-platform-starter-pack >= 2"] + job("b", "solar-panel", 18, 28) + job("b", "electric-furnace", 2, 3)) + block(["[ when used space-platform-starter-pack >= 2"] + job("c", "crusher", 3, 6) + job("c", "substation", 1, 1) + ["  when research space-platform-thruster"] + job("c", "thruster", 2, 2) + ["  when research speed-module"] + job("c", "speed-module", 2, 2))
    open(os.path.join(HERE, "m6ship_bench.plan"), "w").write("# bench: the freighter, from the save m6p, its floor lent\n" + "\n".join(["from m6p", "game --file lua/lend.lua 109,13 space-platform-foundation=1100"] + block(ship) + more + ["on keep repeat 1m when alert no-research do research space-platform-thruster planet-discovery-vulcanus logistic-system planet-discovery-fulgora", "end +200m", ""]))
    # the same as a stage: from the save m6p, nothing lent
    done = ["[ when done sw and made speed-module >= 2 and made thruster >= 2 and made asteroid-collector >= 7", "  at +25m", "  save m6s", "]"]
    open(os.path.join(HERE, "ship.plan"), "w").write("# the freighter: Spine's Swallow over Nauvis (written by make_m6.py)\n" + "\n".join(["from m6p"] + block(ship) + more + done + ["[ at +10s      # sixty more carriers for the silo: with eighty they were what a rocket waited for", "  when have advanced-circuit >= 120", "  carry advanced-circuit 120 in @217,185 --name steel-chest", "  at +15m", "  when have logistic-robot >= 50", "  carry logistic-robot 50 in @302,172 --name roboport", "]", "[ game --file ../spine/lua/first.lua electric-energy-distribution-2 modules speed-module", "  when have space-science-pack >= 20      # what asks for white packs waits till there are some, or the labs stand before it and the bullets' studies behind", "  game --file ../spine/lua/first.lua space-platform-thruster logistic-system planet-discovery-vulcanus", "]", "on keep repeat 1m when alert no-research do research space-platform-thruster planet-discovery-vulcanus logistic-system electric-energy-accumulators planet-discovery-fulgora", "end +300m", ""]))
