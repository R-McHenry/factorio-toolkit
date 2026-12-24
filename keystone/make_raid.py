"""Writes raid.plan: the spider creeps up on the three nest clusters by the far copper behind stands of twelve gun turrets (guns.fk). A step: where the spider stands, where the stand goes. """
import os
STANDS = [(483, 12), (483, -8), (483, -24), (483, -40), (499, -134), (499, -154), (499, -170), (499, -186), (497, -199), (478, -215), (476, -233), (474, -248), (418, -206), (410, -219), (406, -232), (409, -243)]
STEPS = [((x - 7, y + 10), (x, y)) for x, y in STANDS]      # the spider beside and behind its stand, never on it: it wedges itself between turrets
LAST = {3, 8, 11, 15}                    # a cluster is done after these: the last stand comes down too
VIA = {4: "440,-30 440,-110 492,-124", 9: "480,-176 471,-205", 12: "467,-200 440,-180 411,-196"}
def lines(every=60):
    out, prev = [], None
    for i, ((sx, sy), (bx, by)) in enumerate(STEPS):
        out += [f"game --file spider.lua go {VIA.get(i, f'{sx},{sy}')}"] + (["at +5s", "when arrived kit-spider"] if i in (0, 4, 9, 12) else []) + [f"g{i}: paste out/guns12.fkp @{bx},{by} ghosts force", f"game --file lua/arm.lua {bx - 1},{by - 1},{bx + 7},{by + 5} firearm-magazine=10", f"when built g{i}", f"at +{every}s"]
        if prev: out += [f"decon {prev[0] - 1},{prev[1] - 1},{prev[0] + 6},{prev[1] + 4}", "at +40s"]
        prev = (bx, by)
        if i in LAST: out += [f"decon {bx - 1},{by - 1},{bx + 6},{by + 4}", "at +45s", "game --file lua/foelist.lua 400,-300,560,0", "game --file spider.lua state"]; prev = None
    return out
if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__)); w = lambda f, p: open(os.path.join(here, f), "w").write("\n".join(p + [""]))
    w("raid.plan", ["# M2's raid, rehearsed alone on the save m3 (its nests stand). Written by make_raid.py.", "from m3", "[ game --file lua/trunk.lua gun-turret=40 firearm-magazine=600 repair-pack=30", "  game --file spider.lua go 300,0 420,30 476,22"] + ["  " + l for l in lines()] + ["  save raid", "]", "end +40m"])
    w("m2.plan", ["# M2: turrets and rounds made on M1's fourth plate belt, then the raid on the three nest clusters by the far copper. Written by make_raid.py.", "from m1",
        "research gun-turret military stone-wall",
        "decon 0,15,0,15                          # three provider chests of F1's yard, whose benches are gone: nothing makes any yet", "decon 0,27,0,27", "decon -6,21,-6,21",
        "paste out/m2_frame.fkp @0,0 ghosts", "p: paste out/m2_ports.fkp @0,0 ghosts",
        "[ game --file spider.lua go 140,150", "  w: paste out/m2.fkp @0,0 ghosts", "  when built w and research gun-turret",
        "  carry copper-plate 130 in @150,178 --name passive-provider-chest", "  at +2m", "  carry copper-plate 100 in @150,178 --name passive-provider-chest", "  at +2m", "  carry copper-plate 100 in @150,178 --name passive-provider-chest", "  at +3m", "  carry copper-plate 100 in @150,178 --name passive-provider-chest      # the robots' stock holds little more than a hundred at a time", "  when made gun-turret >= 40 and made firearm-magazine >= 600", "  save m2w",
        "  game --file spider.lua requests gun-turret=40 firearm-magazine=600", "  at +3m", "  game --file spider.lua state", "  game --file spider.lua go 300,0 420,30 476,22"] + ["  " + l for l in lines()]
        + ["  game --file spider.lua go 440,-60 300,0 140,150", "  save m2", "]", "on keep repeat 1m when alert no-research and research stone-wall do research electric-engine robotics", "end +150m"])
