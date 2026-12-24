"""Writes raid.plan: the spider creeps up on the three nest clusters by the far copper behind stands of twelve gun turrets (guns.fk). A step: where the spider stands, where the stand goes. """
import os
# A worm reaches 25 cells and a turret 18, so no stand is put between the two: one outside 25, the next about 12 from the worms, where twelve turrets end them in seconds.
STANDS = [(483, 4), (483, -26), (483, -40), (499, -150), (499, -176), (497, -191), (478, -215), (474, -243), (470, -256), (416, -198), (411, -218), (408, -232)]
STEPS = [((x - 7, y + 17), (x, y)) for x, y in STANDS]      # the spider beside its stand and as far behind as its robots reach (21), never on it: it wedges itself between turrets
LAST = {2, 5, 8, 11}                    # a cluster is done after these: the last stand comes down too
VIA = {3: "440,-30 440,-100 492,-133", 6: "480,-170 471,-198", 9: "467,-190 440,-170 409,-181"}
def lines(every=60):
    out, prev = [], None
    for i, ((sx, sy), (bx, by)) in enumerate(STEPS):
        out += [f"game --file spider.lua go {VIA.get(i, f'{sx},{sy}')}"] + (["at +5s", "when arrived kit-spider"] if i in (0, 3, 6, 9) else []) + [f"g{i}: paste out/guns12.fkp @{bx},{by} ghosts force", f"game --file lua/arm.lua {bx - 1},{by - 1},{bx + 7},{by + 5} firearm-magazine=15", f"when built g{i}", f"at +{every}s"]
        if prev: out += [f"decon {prev[0] - 1},{prev[1] - 1},{prev[0] + 6},{prev[1] + 4}", "at +90s"]
        prev = (bx, by)
        if i in LAST: out += [f"decon {bx - 1},{by - 1},{bx + 6},{by + 4}", "at +90s", "game --file lua/foelist.lua 400,-300,560,0", "game --file spider.lua state"]; prev = None
    return out
if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__)); w = lambda f, p: open(os.path.join(here, f), "w").write("\n".join(p + [""]))
    w("raid.plan", ["# M2's raid, rehearsed alone on the save m3 (its nests stand). Written by make_raid.py.", "from m3", "[ game --file lua/trunk.lua gun-turret=44 firearm-magazine=800 repair-pack=30 construction-robot=14", "  game --file spider.lua go 300,0 420,40 476,21"] + ["  " + l for l in lines()] + ["  save raid", "]", "end +40m"])
    w("m2.plan", ["# M2: turrets and rounds made on M1's fourth plate belt, then the raid on the three nest clusters by the far copper. Written by make_raid.py.", "from m1",
        "research gun-turret military stone-wall",
        "decon 0,15,0,15                          # three provider chests of F1's yard, whose benches are gone: nothing makes any yet", "decon 0,27,0,27", "decon -6,21,-6,21",
        "paste out/m2_frame.fkp @0,0 ghosts", "p: paste out/m2_ports.fkp @0,0 ghosts",
        "[ game --file spider.lua go 140,150", "  w: paste out/m2.fkp @0,0 ghosts", "  when built w and research gun-turret",
        "  carry copper-plate 130 in @150,178 --name passive-provider-chest", "  at +2m", "  carry copper-plate 100 in @150,178 --name passive-provider-chest", "  at +2m", "  carry copper-plate 100 in @150,178 --name passive-provider-chest", "  at +3m", "  carry copper-plate 120 in @150,178 --name passive-provider-chest      # the robots' stock holds little more than a hundred at a time", "  when made gun-turret >= 44 and made firearm-magazine >= 800", "  save m2w",
        "  game --file spider.lua requests gun-turret=44 firearm-magazine=800 construction-robot=24", "  at +3m", "  game --file spider.lua state", "  game --file spider.lua go 300,0 420,40 476,21"] + ["  " + l for l in lines()]
        + ["  game --file spider.lua go 440,-60 300,0 140,150", "  save m2", "]", "on keep repeat 1m when alert no-research and research stone-wall do research electric-engine robotics", "end +150m"])
