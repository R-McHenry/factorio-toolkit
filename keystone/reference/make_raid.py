"""Writes raid.plan: the spider creeps up on the three nest clusters by the far copper behind stands of twelve gun turrets (guns.fk). A step: where the spider stands, where the stand goes. """
import os
# The first two stands clear four nests that had settled beside the road by hour 5.4: sixty of their biters took 1,600 pieces of a base without one turret.
GUARDS = [(312, -60), (266, -73)]      # twelve turrets at the far iron's eastern edge, twelve on its north side
RING = [tuple(map(int, l.split(','))) for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ents', 'ring.txt')).read().split()]      # the ring's stands of four (make_ring.py)
CHESTS = ["[ decon 60,93,60,94                        # chests: the bench that makes them (make_chestbench.py) starts from the gun works' first copper tap, whose work R1's belt takes over", '  paste out/chestbench_frame.fkp @0,0 ghosts', '  b: paste out/chestbench.fkp @0,0 ghosts', '  c: paste out/chesttap.fkp @0,0 ghosts', '  when built b and built c and have advanced-circuit >= 14', '  carry electronic-circuit 42 in @109,16 --name iron-chest', "  at +1m                                    # a second load for the same chest takes the first one's place while that is under way", '  carry advanced-circuit 14 in @109,16 --name iron-chest', '  when made passive-provider-chest >= 2', '  carry passive-provider-chest 2 out @112,17 --name assembling-machine-2', '  u: paste out/chestouts.fkp @0,0 ghosts', '  when built u', "  paste out/copper_tap.fkp @0,0 ghosts        # plates for the turrets off R1's copper belt, idle now that its robots are made", "  paste out/silotaps.fkp @0,0 ghosts          # brick and steel for the silo gather in the robots' stock from here on (make_siloworks.py)", ']']
# A worm reaches 25 cells and a turret 18, so no stand is put between the two: one outside 25, the next about 12 from the worms, where twelve turrets end them in seconds.
STANDS = [(361, -3), (377, -3), (483, 4), (483, -26), (483, -40), (499, -150), (499, -176), (497, -191), (478, -215), (474, -243), (470, -256), (416, -198), (411, -218), (408, -232), (381, -110), (395, -111), (253, -152), (253, -168), (254, -182)]      # the last five: what settled while the raid was on, by the far coal's road and above the far iron
STEPS = [((x - 7, y + 17), (x, y)) for x, y in STANDS]      # the spider beside its stand and as far behind as its robots reach (21), never on it: it wedges itself between turrets
LAST = {1, 4, 7, 10, 13, 15, 18}                    # a cluster is done after these: the last stand comes down too
VIA = {2: "400,40 420,40 476,21", 5: "440,-30 440,-100 492,-133", 8: "480,-170 471,-198", 11: "467,-190 440,-170 409,-181", 16: "300,-100 246,-135"}
def lines(every=60):
    out, prev = [], None
    for i, ((sx, sy), (bx, by)) in enumerate(STEPS):
        out += [f"game --file spider.lua go {VIA.get(i, f'{sx},{sy}')}"] + (["at +5s", "when arrived kit-spider"] if i in (0, 2, 5, 8, 11, 14, 16) else []) + [f"g{i}: paste out/guns12.fkp @{bx},{by} ghosts force", f"game --file lua/arm.lua {bx - 1},{by - 1},{bx + 7},{by + 5} firearm-magazine=15", "at +45s", f"game --file lua/arm.lua {bx - 1},{by - 1},{bx + 7},{by + 5} firearm-magazine=10", f"at +{every}s"]
        if i in LAST: out[-4:-4] = [f"paste out/guns4.fkp @{sx - 7},{sy + 1} ghosts force", f"game --file lua/arm.lua {sx - 7},{sy + 1},{sx - 4},{sy + 4} firearm-magazine=15"]      # the escort: it stays behind, for while the cluster's stands come down the spider stands bare (it died so once)
        if prev: out += [f"decon {prev[0] - 1},{prev[1] - 1},{prev[0] + 6},{prev[1] + 4}", "at +90s"]
        prev = (bx, by)
        if i in LAST: out += [f"decon {bx - 1},{by - 1},{bx + 6},{by + 4}", "at +90s", "game --file lua/foelist.lua 200,-300,560,20", "game --file spider.lua state"] + [f"game --file lua/arm.lua {x - 1},{y - 1},{x + 7},{y + 5} firearm-magazine=10" for x, y in GUARDS]; prev = None      # after each cluster a look at the mine's guards: rounds for those that are empty
    return out
if __name__ == "__main__":
    import re
    TOUR = "on tour repeat 10m when time > 300m do game --file lua/arm.lua -100,-220,620,300 firearm-magazine=12 below=4 better=piercing-rounds-magazine      # a round of all guards as long as the run lasts: whoever holds fewer than 4 gets more (at 12 it took four thousand magazines at once, at 6 the thousand that the first strike needed)"
    for f in ("r1.plan", "m3.plan", "m4.plan", "m8.plan", "m5a.plan", "react.plan", "m6.plan", "ship.plan", "m7.plan"):      # in each stage for its own play; make_run.py keeps the first
        q = os.path.join(os.path.dirname(os.path.abspath(__file__)), f)
        if not os.path.exists(q): continue
        t = re.sub(r"on tour .*\n", "", re.sub(r"\[ # guards.*?\n\]\n", "", open(q).read(), flags=re.S)); k = t.rindex("\nend ") + 1; open(q, "w").write(t[:k] + TOUR + "\n" + t[k:])
    # R1's plan puts the guns up as soon as its robots are free: the mine's guards first, then the ring from the east round
    order = sorted(RING, key=lambda c: (-(c[0] > 180), -(c[1] < -40), -c[0]))
    ring = ["  paste out/guns12.fkp @%d,%d ghosts force" % g for g in GUARDS] + ["  game --file lua/arm.lua %d,%d,%d,%d firearm-magazine=25" % (x - 1, y - 1, x + 7, y + 5) for x, y in GUARDS] + [l for x, y in order for l in (f"  paste out/guns4.fkp @{x},{y} ghosts force", f"  game --file lua/arm.lua {x},{y},{x + 3},{y + 3} firearm-magazine=8")] + ["  when built p      # R1's own ports first: six are in stock, and one is made a minute", "  paste out/ring_ports_frame.fkp @0,0 ghosts", "  paste out/ring_ports.fkp @0,0 ghosts"]
    open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "guns4.fkp"), "w").write("fkp 3 guns4\n" + "".join(f"e t{a}{b} gun-turret {a},{b}\n" for a in (1, 3) for b in (1, 3)))
    q = os.path.join(os.path.dirname(os.path.abspath(__file__)), "r1.plan"); t = re.sub(r"  # ring.*?  # end of the ring\n", "", open(q).read(), flags=re.S)
    t = re.sub(r"\[ # ring.*?  # end of the ring\n\]\n", "", t, flags=re.S)
    open(q, "w").write(t.replace("from l1b\n", "from l1b\n[ # ring: the guns round home, before anything else (written by make_raid.py): the first raid comes at 4.9 hours, and turrets are made from 4.5 on\n  when built t\n" + "\n".join(ring) + "\n  # end of the ring\n]\n", 1))
    d = os.path.dirname(os.path.abspath(__file__)); two = [tuple(map(int, l.split(","))) for l in open(os.path.join(d, "ents", "ring2.txt")).read().split()] + [(292, 85), (316, 85), (336, 90), (337, 114)]
    q = os.path.join(d, "m4.plan"); t = re.sub(r"  # ring.*?  # end of the ring\n", "", open(q).read(), flags=re.S)      # the second line, round M4: as soon as its ports stand
    open(q, "w").write(t.replace("  save m4r\n", "  save m4r\n  # ring round M4 (written by make_raid.py)\n  paste out/ring2_port.fkp @0,0 ghosts\n" + "".join(f"  paste out/guns4.fkp @{x},{y} ghosts force\n  game --file lua/arm.lua {x},{y},{x + 3},{y + 3} firearm-magazine=15\n" for x, y in dict.fromkeys(two)) + "  # end of the ring\n", 1))
