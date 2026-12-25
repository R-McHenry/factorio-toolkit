"""M11: plastic from coal, purple and yellow science: m11.plan, from the save m10. Drawn by make_m11a/b/c.py, benched together (lab/m11bench.py): purple 25 a minute, yellow till the processing units ran out, structures 37 a minute."""
from base import *
import make_glabs, make_northcopper, make_reds, make_stone
from make_m10 import GUARD, goods
from make_gasfuel import GAS
MORE = [(316, -242), (262, -234), (206, -222), (174, -196), (418, -174), (148, -118), (100, -130), (60, -130), (22, -120), (22, -78)]
if __name__ == "__main__":
    F = [read_layout(os.path.join(OUT, n + ".fkp")) for n in "m11a m11a_gp m11a_mine m11a_frame m11a_ports m11a_water m11b m11b_frame m11b_ports m11c m11c_frame m11d m11d_frame m11e m11e_frame shop shop_frame m10a m10a_frame m10a_ports m10b m10b_frame".split()]; busy = set().union(*(cells(l) for l in F)) | Stands("h17.json").cells | HARD
    def free(x, y):      # the nearest ground with room for twelve and an aisle round them
        for d in sorted(((a, b) for a in range(-24, 25) for b in range(-24, 25)), key=lambda d: d[0] ** 2 + d[1] ** 2):
            c = rect(x + d[0] - 1, y + d[1] - 1, x + d[0] + 8, y + d[1] + 6)
            if not c & busy: busy.update(c); return x + d[0], y + d[1]
    MORE[:] = [free(x, y) for x, y in MORE]; print("guards", MORE)
    paste = lambda n, f, force="": f"  {n}: paste out/{f}.fkp @0,0 ghosts{force}"
    open(os.path.join(OUT, "bench_hands.fkp"), "w").write("fkp 3 bench_hands\n" + "".join(f"e h{y} fast-inserter 288,{y} E\n" for y in (189, 190, 191)))
    P = ["# M11: plastic, purple, yellow, floor (written by make_m11.py)", "from m10",
      "[ # the parts shop: forty chests that ask, then it makes what the rest is built of", "  decon 288,189,288,191      # new hands for the bench: one that still holds a gear of the last recipe never lets go of it", "  at +1m", "  hb: paste out/bench_hands.fkp @0,0 ghosts", "  when built hb"] + (lambda g: g[:-1] + ["  at +4m"] + g[1:])(goods("b", "requester-chest", 122, [("steel-chest", 24)], [("electronic-circuit", 72)], [("advanced-circuit", 24)]))      # twice twenty-four: the mall holds forty steel chests at most, and a wait for more never ends
    P += [paste("s0", "shop_frame"), paste("s1", "shop"), "  when built s0 and built s1", "  when finished @203,-126 >= 2      # the yard makes its fuel: the first barrels were its own", "  decon 338,-121,338,-121      # the yard's own unbarrelling asks no more: the next heavy oil is the plastic works'", "  when have barrel >= 10", "  carry barrel 10 in @278,117 --name steel-chest", "  decon 59,37,59,37", "  decon 62,39,62,39", "  recipe @62,37 assembling-machine-2 concrete", "  at +1m", "  paste out/concrete_auto.fkp @0,0 ghosts", "  decon 65,36,67,38", "  decon 69,33,69,33", "  decon 66,35,66,35", "  recipe @66,33 assembling-machine-2 refined-concrete", "  at +1m", "  paste out/refined_auto.fkp @0,0 ghosts", "  decon 39,120,39,121", "  decon 39,123,39,125", "  decon 39,127,39,128", "  at +1m", "  paste out/arms_auto.fkp @0,0 ghosts      # and the arms bench feeds itself", "  paste out/arms_cap.fkp @0,0 ghosts force      # up to three thousand packs", "  save shop", "]"]
    P += ["[ # eighteen foundries more from Vulcanus", "  game --file out/cargo_yard.lua hub=swallow trip=more as=yardv", "  request @38,157 cargo-landing-pad space-science-pack=6000 metallurgic-science-pack=400 electromagnetic-science-pack=400 agricultural-science-pack=400 carbon-fiber=200 calcite=1500 foundry=18 electromagnetic-plant=8" + SPIDER, "]"]
    open(os.path.join(OUT, "pad_bays.fkp"), "w").write("fkp 3 pad_bays\n" + "".join(f"e b{k} cargo-bay {x},{y}\n" for k, (x, y) in enumerate([(32, 155), (32, 159), (28, 155), (28, 159), (36, 151), (40, 151), (36, 163), (40, 163)])))
    P += ["[ # eight cargo bays to the landing pad: its eighty slots hold six thousand white packs and little else, and calcite alone wants sixty, Ram's ice seventy", "  when done s1 and have cargo-bay >= 8", "  pb: paste out/pad_bays.fkp @0,0 ghosts force", "  when built pb", "  request @38,157 cargo-landing-pad space-science-pack=6000 " + PACKS + " carbon-fiber=200 calcite=3000 tungsten-plate=1200 foundry=18 electromagnetic-plant=8" + SPIDER, "]"]
    P += ["[ # the new ground and its guards, taken in M7 (make_front.py): what is missing", paste("p", "m11a_ports"), paste("f", "m11a_frame"), paste("q", "m11b_ports"), paste("r", "m11b_frame"), "  when built p and built f and built q and built r", "  save m11p"]
    for x, y in MORE: P += ["  when have gun-turret >= 12", f"  paste out/guns12.fkp @{x},{y} ghosts force", f"  game --file lua/arm.lua {x - 1},{y - 1},{x + 7},{y + 5} firearm-magazine=15", "  at +1m"]
    P = P[:-1] + ["]"]
    P += ["[ # plastic", "  when built f and built p and done s1 and have fast-transport-belt >= 200 and have oil-refinery >= 6", paste("w", "m11a_water"), paste("g", "m11a_gp"), paste("l", "m11a"), paste("m", "m11a_mine"), "  when built w and built g and built l and built m", *GAS, "  save m11a", "]"]
    P += ["[ # yellow: robots feed it", paste("y", "m11c_frame"), paste("z", "m11c"), "  when built z", "  save m11c", "]"]
    P += ["[ # six hundred carriers more: with eighty every one was in the air, and what the shop, the yard and yellow asked for waited", "  when done s1"] + [q for x, y in 2 * ((224, -16), (230, -45), (167, -47), (254, -98), (195, -28), (278, -24)) for q in ("  when have logistic-robot >= 50", f"  carry logistic-robot 50 in @{x},{y} --name roboport", "  at +2m")][:-1] + ["]"]
    P += ["[ # purple", "  when built q and built r and have foundry >= 9 and have electromagnetic-plant >= 8 and have bulk-inserter >= 10", paste("b", "m11b_q"), "  paste out/quarry_big.fkp @0,0 ghosts force      # purple's stone (make_stone.py)", "  when built b", paste("o", "m11b_ore", " force"), "  save m11b", "  when have foundry >= 9", paste("t", "m11d_frame"), paste("u", "m11d"), "  when built t and built u", paste("v", "m11d_ore", " force"), "  paste out/loops.fkp @0,0 ghosts      # and the new ground's poles into a mesh",
          "  when have chemical-plant >= 6", paste("x", "m11e_frame", " force"), paste("i", "m11e", " force"), "  when built x and built i", paste("j", "m11e_coal", " force"), "  save m11", "]"]
    from make_artillery import ART
    P += ART
    P += make_glabs.plan() + make_stone.PLAN + make_reds.FIRST + make_reds.MALL + make_glabs.swap() + make_glabs.spares() + make_glabs.copper() + make_northcopper.PLAN
    P += ["on keep repeat 1m when alert no-research do research production-science-pack utility-science-pack worker-robots-storage-2 worker-robots-speed-3 worker-robots-storage-3 mining-productivity-2", "end +900m", ""]
    open(os.path.join(HERE, "m11.plan"), "w").write("\n".join(P)); print(len(P), "lines")
