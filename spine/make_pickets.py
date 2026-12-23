"""The pickets: gun turrets inside the fence, round every port that stands when their file is pasted. One biter that slips through eats two hundred pieces
in half an hour, and mines only hold a line. A turret stands on the nearest free ground to a corner some twenty cells from its port, on no cell that any
layout wants, and none within twenty of another. lua/arm.lua orders their magazines."""
from base import *
from make_lantern import ent
from make_all import ORDER
# A stage is one part of the country: a paste is refused whole when any chunk in its box has never been seen, and one from the ribs to the far copper took in twenty-one such.
# the first go up with the starter, out of its own armoury: round the plant, whose reactor takes everything near with it, and round the first patches
STAGES = {"pickets0": ["chain"], "pickets1": ["bank", "mall", "ports", "guard", "iron2", "military"], "pickets2": ["robots", "blues", "wells", "corner"], "pickets5": ["copper2", "iron3"],
          "pickets3": ["purple", "yellow", "mall2", "stores", "silo", "mall3"], "pickets4": ["road", "uranium", "nuclear"]}
REACH, APART, NEAR = 20, 20, 13

stand = Stands([n for n in ORDER if n not in ("lantern", "swallow", "pickets")])
FAR = read_terrain(os.path.join(HERE, "ground-copper.txt"))
bad = stand.cells | HARD | SOFT | frozenset(FAR.blocking()) | frozenset(FAR.cliffs)
for f in ("beacons",):
    bad |= cells(read_layout(os.path.join(OUT, f + ".fkp")))
ports = {}
for stage, names in STAGES.items():
    for f in {f for n in names for f in files(n)}:
        lay = read_layout(f)
        for e in lay.entities.values():
            if e.name == "roboport":
                ports.setdefault(tuple(lay.xy(e)), stage)
PLANT = [(-22, -26), (-22, -12), (-20, 6), (0, -14), (-2, -32), (-22, -37), (-12, -37)]      # the last two over its pump and pipe
PIPES = [(x, -19) for x in range(24, 150, 28)]        # over the long pipes from the west wells: no port stands along them, and a few biters a visit kept the oil off for good
if __name__ == "__main__":
    turrets, by = [], {}
    spots = [("pickets0", x, y, 10) for x, y in PLANT]
    for stage in STAGES:
        spots += [(stage, px + sx * REACH, py + sy * REACH, APART) for px, py in sorted(p for p, s in ports.items() if s == stage) for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1))]
        spots += [("pickets1", x, y, 14) for x, y in PIPES if stage == "pickets0"]
    for stage, cx, cy, apart in spots:
        if any(max(abs(cx - x), abs(cy - y)) < apart for x, y in turrets):
            continue
        free = [(max(abs(x - cx), abs(y - cy)), x, y) for x in range(cx - NEAR, cx + NEAR + 1) for y in range(cy - NEAR, cy + NEAR + 1)
                if not rect(x - 2, y - 2, x + 1, y + 1) & bad]                # its four cells and one round them, so that nothing is walled in
        if free:
            _, x, y = min(free)
            turrets.append((x, y))
            by[x, y] = stage
        else:
            print("  no ground for one at", (cx, cy))
    early = [p for p, s in ports.items() if s in ("pickets0", "pickets1")]
    print("  out of builders' reach:", *(t for t in turrets if by[t] == "pickets1" and not any(max(abs(t[0] - x), abs(t[1] - y)) < 53 for x, y in early)))
    ent("pickets", [f"{by[t]}_{i}: gun-turret {t[0]},{t[1]}" for i, t in enumerate(turrets)])
    print({s: sum(v == s for v in by.values()) for s in STAGES}, "turrets round", len(ports), "ports")
    d, lay = district("pickets", box=(-110, -200, 600, 350), pole=None)
    for stage in STAGES:
        lay = split(lay, [f"turrets/{stage}_"], os.path.join(OUT, stage + ".fkp"))
