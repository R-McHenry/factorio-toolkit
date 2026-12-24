"""M11: plastic from coal, purple and yellow science: m11.plan, from the save m10. Drawn by make_m11a/b/c.py, benched together (lab/m11bench.py): purple 25 a minute, yellow till the processing units ran out, structures 37 a minute."""
from base import *
from make_m10 import GUARD, goods
MORE = [(316, -242), (262, -234), (206, -222), (174, -196), (418, -174), (148, -118), (100, -130), (60, -130), (22, -120), (22, -78)]
if __name__ == "__main__":
    F = [read_layout(os.path.join(OUT, n + ".fkp")) for n in "m11a m11a_gp m11a_mine m11a_frame m11a_ports m11a_water m11b m11b_frame m11b_ports m11c m11c_frame m10a m10a_frame m10a_ports m10b m10b_frame".split()]; busy = set().union(*(cells(l) for l in F)) | Stands("h17.json").cells | HARD
    def free(x, y):      # the nearest ground with room for twelve and an aisle round them
        for d in sorted(((a, b) for a in range(-24, 25) for b in range(-24, 25)), key=lambda d: d[0] ** 2 + d[1] ** 2):
            c = rect(x + d[0] - 1, y + d[1] - 1, x + d[0] + 8, y + d[1] + 6)
            if not c & busy: busy.update(c); return x + d[0], y + d[1]
    MORE[:] = [free(x, y) for x, y in MORE]; print("guards", MORE)
    paste = lambda n, f, force="": f"  {n}: paste out/{f}.fkp @0,0 ghosts{force}"
    back = lambda port, reach: f"  game --file lua/creep.lua back port={port} reach={reach} keep=" + ";".join(f"{x - 1},{y - 1},{x + 8},{y + 6}" for x, y in GUARD + MORE)
    P = ["# M11: plastic, purple, yellow (written by make_m11.py)", "from m10",
      "[ # red belts for the coal, refineries, turrets for the new ground"]
    red = goods("b", "fast-transport-belt", 687, [("iron-gear-wheel", 900)], [("transport-belt", 180)])      # 347 more than Fulgora's 340
    P += red[:-1] + ["  at +2m"] + red[1:]
    P += goods("b", "fast-underground-belt", 8, [("iron-gear-wheel", 160)], [("underground-belt", 8)]) + goods("b", "fast-splitter", 4, [("iron-gear-wheel", 30)], [("electronic-circuit", 30)], [("splitter", 3)])
    P += goods("b", "oil-refinery", 12, [("steel-plate", 90)], [("iron-gear-wheel", 60), ("electronic-circuit", 60)], [("pipe", 60), ("stone-brick", 60)]) + goods("b", "storage-tank", 4, [("iron-plate", 40)], [("steel-plate", 10)])
    P += ["  decon 338,-121,338,-121      # the yard's own unbarrelling asks no more: the next heavy oil is the plastic works'", "  when have barrel >= 10", "  carry barrel 10 in @278,117 --name steel-chest"]
    P = [l for i, l in enumerate(P)] + ["  recipe @286,190 assembling-machine-2 gun-turret"] + [q for _ in range(2) for q in ("  when have iron-plate >= 1000 and have iron-gear-wheel >= 500 and have copper-plate >= 500", "  carry iron-plate 1000 in @289,189 --name steel-chest", "  carry iron-gear-wheel 500 in @289,190 --name steel-chest", "  carry copper-plate 500 in @289,191 --name steel-chest", "  at +12m")][:-1] + ["]"]
    P += ["[ # nine foundries more from Vulcanus", "  game --file out/cargo_yard.lua hub=swallow trip=more as=yardv", "  request @38,157 cargo-landing-pad space-science-pack=400 metallurgic-science-pack=400 electromagnetic-science-pack=400 agricultural-science-pack=400 calcite=1000 foundry=9 electromagnetic-plant=8", "]"]
    P += ["[ # the nests round the new ground, then its guards", "  game --file lua/creep.lua go port=204,-134 reach=50 blocks=4 rounds=16", "  at +12m", "  game --file lua/creep.lua go port=204,-134 reach=50 blocks=4 rounds=16", "  at +12m", back("204,-134", 70), "  at +3m", paste("p", "m11a_ports"), paste("f", "m11a_frame"), paste("q", "m11b_ports"), paste("r", "m11b_frame"), "  when built p and built f and built q and built r", "  save m11p"]
    for x, y in MORE: P += ["  when have gun-turret >= 12", f"  paste out/guns12.fkp @{x},{y} ghosts force", f"  game --file lua/arm.lua {x - 1},{y - 1},{x + 7},{y + 5} firearm-magazine=15", "  at +1m"]
    P = P[:-1] + ["]"]
    P += ["[ # plastic", "  when built f and built p and made fast-transport-belt >= 687 and made oil-refinery >= 12", paste("w", "m11a_water"), paste("g", "m11a_gp"), paste("l", "m11a"), paste("m", "m11a_mine"), "  when built w and built g and built l and built m", "  save m11a", "]"]
    P += ["[ # yellow: robots feed it", paste("y", "m11c_frame"), paste("z", "m11c"), "  when built z", "  save m11c", "]"]
    P += ["[ # purple", "  when built q and built r and have foundry >= 9 and have electromagnetic-plant >= 8", paste("b", "m11b"), "  when built b", paste("o", "m11b_ore", " force"), "  save m11b", "]"]
    P += ["on keep repeat 1m when alert no-research do research production-science-pack utility-science-pack mining-productivity-2", "end +900m", ""]
    open(os.path.join(HERE, "m11.plan"), "w").write("\n".join(P)); print(len(P), "lines")
