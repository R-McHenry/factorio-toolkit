"""The ring round home: stands of four gun turrets every STEP cells on a line round everything that stands or will stand by M3, and the roboports it takes to build and refill them.
A turret reaches 18, so stands 24 apart leave no way through that is not under two of them. Writes out/ring_guns.fkp (all stands), out/ring_ports*.fkp, ents/ring.txt (the stands' corners)."""
from base import *
STEP = 24
LINE = [(-74, -30), (-74, 112), (-20, 150), (30, 176), (200, 190), (244, 150), (244, 40), (244, -40), (190, -66), (100, -62), (10, -62), (-14, -50), (-14, -28), (-60, -26), (-74, -30)]      # the lake covers the north-west corner
PORTS_NOW = [(-24, 54), (8, 8), (22, 90), (47, 28), (70, 100), (98, 110), (145, 80), (192, 66), (232, 18), (278, -24), (95, 0), (142, -19), (167, -47), (146, 118), (146, 164)]
occ = set(Stands("m1.json").cells) | HARD | {(x + 110, y - 52) for x, y in cells(read_layout(os.path.join(OUT, "swarm_works.fkp")))}
for n in ("l1_iron", "l1_labs", "l1_labs_frame", "r1", "r1_frame", "r1_ports", "m2", "m2_ports", "m2_frame", "m0", "m0_hop", "m0_frame", "m3_long", "m3_smelt", "m3_mine", "m3_frame", "m3_ports", "m4", "m4_frame", "m4_water", "m4_wells", "m4_silo", "m4_coal_frame", "m4_ports",
          "siloworks", "siloworks_frame", "chestbench", "chesttap", "chestouts", "chestbench_frame", "silotaps", "copper_tap", "m5a_way", "m5a_frame"): occ |= cells(read_layout(os.path.join(OUT, n + ".fkp")))
def free(x, y, w, h, m=1): return not any((x + i, y + j) in occ for i in range(-m, w + m) for j in range(-m, h + m))
def along(line, step):
    pts, left = [], 0.0
    for (a, b), (c, d) in zip(line, line[1:]):
        L = ((c - a) ** 2 + (d - b) ** 2) ** .5; t = left
        while t < L: pts.append((round(a + (c - a) * t / L), round(b + (d - b) * t / L))); t += step
        left = t - L
    return pts
def near(x, y, w, h, r=12):
    c = [(abs(i) + abs(j), x + i, y + j) for i in range(-r, r + 1) for j in range(-r, r + 1) if free(x + i, y + j, w, h)]
    return min(c)[1:] if c else None
stands = [s for s in (near(x, y, 4, 4) for x, y in along(LINE, STEP)) if s]
reach = lambda p, s: max(abs(s[0] + 2 - p[0]), abs(s[1] + 2 - p[1])) <= 51
ports, new = list(PORTS_NOW), []
while True:
    lost = [s for s in stands if not any(reach(p, s) for p in ports)]
    if not lost: break
    best = max(((sum(reach((x, y), s) for s in lost), -min(max(abs(x - a), abs(y - b)) for a, b in ports), x, y) for x in range(-70, 245, 5) for y in range(-60, 190, 5) if free(x - 2, y - 2, 4, 4) and any(max(abs(x - a), abs(y - b)) <= 49 for a, b in ports)), default=None)
    if not best or not best[0]: print("OUT OF REACH", lost); break
    ports.append(best[2:]); new.append(best[2:])
if __name__ == "__main__":
    print(len(stands), "stands,", 4 * len(stands), "turrets; new ports", new); print(stands)
    # the second line, round M4 and the seven wells: M4's own roboports reach it, and it closes on the first
    occ |= {(x + i, y + j) for x, y in stands for i in range(4) for j in range(4)} | {(x + i, y + j) for x, y in new for i in range(-2, 2) for j in range(-2, 2)}
    LINE2 = [(268, 84), (336, 86), (338, 190), (264, 200), (206, 254), (156, 254), (150, 208)]; PORTS2 = [(168, 168), (194, 224), (214, 176), (248, 140), (258, 176), (302, 172), (350, 168)]
    two = [s for s in (near(x, y, 4, 4) for x, y in along(LINE2, STEP)) if s]; far = [s for s in two if not any(reach(p, s) for p in PORTS2 + PORTS_NOW + new)]
    print(len(two), "stands round M4", two, "| out of reach", far); two = [s for s in two if s not in far]
    open(os.path.join(HERE, "ents", "ring2.txt"), "w").write("\n".join(f"{x},{y}" for x, y in two) + "\n")
    open(os.path.join(HERE, "ents", "ring.txt"), "w").write("\n".join(f"{x},{y}" for x, y in stands) + "\n")
    open(os.path.join(OUT, "ring_guns.fkp"), "w").write("fkp 3 ring_guns\n" + "".join(f"e s{i}t{k} gun-turret {x + dx},{y + dy}\n" for i, (x, y) in enumerate(stands) for k, (dx, dy) in enumerate(((1, 1), (3, 1), (1, 3), (3, 3)))))
    ent("ring_ports", [f"r{i}: roboport {x},{y}" for i, (x, y) in enumerate(new)])
    open(os.path.join(HERE, "ring_ports.fk"), "w").write('# written by make_ring.py\nbox (-100, -100) (600, 260)\nports = Literal<file="ents/ring_ports.ent"> @(0, 0)\n')
    district("ring_ports", box=(-90, -80, 260, 200), stands=Stands("m1.json"), keep=occ - Stands("m1.json").cells, research=["logistics", "construction-robotics", "electric-energy-distribution-1"], parts={"ring_ports": ["ports"]})
